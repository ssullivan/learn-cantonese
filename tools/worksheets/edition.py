"""Prepare an edition locally or publish the checked site from GitHub Actions."""
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PDF = ROOT / 'summer-worksheets'
MANIFEST = HERE / 'edition.json'
RELEASES = 'https://github.com/ssullivan/learn-cantonese/releases/download/'
SITE = 'https://ssullivan.github.io/learn-cantonese/'
FONT = 'https://raw.githubusercontent.com/google/fonts/2ac7e8ea215d57ea37fa3c7073642d0f2f22b525/ofl/notosanshk/NotoSansHK%5Bwght%5D.ttf'
FONT_SHA = '76098ee78ec234cd4f8c950742b3f766fea2f8b43d5180d901048f4fc86c6849'
PYTHON = '3.14.6'
ASSETS = ('all-student-worksheets.pdf', 'student-worksheets.zip')


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def fetch(url):
    with urllib.request.urlopen(url, timeout=45) as response:
        return response.read()


def inputs():
    data = json.loads(run('node', HERE / 'source.mjs'))
    files = ['build.py', 'build.py.lock', 'source.mjs', 'activities.txt', 'choices.txt']
    versions = [FONT_SHA, PYTHON, *[digest((HERE / name).read_bytes()) for name in files]]
    return digest(json.dumps([data, versions], sort_keys=True).encode())


def answer(name):
    return 'answer-keys/' + Path(name).stem + '-answer-key.pdf'


def key_hashes(folder):
    return {str(p.relative_to(folder)): digest(p.read_bytes())
            for p in sorted((folder / 'answer-keys').glob('unit-*-answer-key.pdf'))}


def prepare(force):
    fingerprint = inputs()
    previous = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    current = {p.name: digest(p.read_bytes()) for p in PDF.glob('unit-*.pdf')}
    keys = key_hashes(PDF)
    if (not force and previous.get('inputs') == fingerprint and previous['units'] == current
            and previous.get('keys') == keys and set(keys) == {answer(f) for f in current}):
        print('Worksheet inputs and PDFs unchanged. Reusing', previous['tag'])
        update_links(previous)
        return

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        font = folder / 'NotoSansHK.ttf'
        font.write_bytes(fetch(FONT))
        if digest(font.read_bytes()) != FONT_SHA:
            raise ValueError('Noto Sans HK checksum mismatch')
        subprocess.run(['uv', 'run', '--locked', '--python', PYTHON, HERE / 'build.py', font],
                       cwd=ROOT, env={**os.environ, 'WORKSHEET_OUTPUT': tmp}, check=True)
        pages = json.loads((folder / 'pages.json').read_text())
        record = {
            'inputs': fingerprint,
            'tag': 'worksheets-' + fingerprint[:16],
            'pages': pages,
            'units': {f: digest((folder / f).read_bytes()) for f in pages},
            'keys': key_hashes(folder),
            'assets': {f: digest((folder / f).read_bytes()) for f in ASSETS},
        }
        if set(record['keys']) != {answer(f) for f in pages}:
            raise ValueError('Expected exactly one answer key per worksheet')
        if (previous.get('inputs') == fingerprint
                and {'keys': record['keys'], **previous} != record):
            raise ValueError('Non-reproducible rebuild. Inspect the toolchain before publishing.')
        PDF.mkdir(exist_ok=True)
        (PDF / 'answer-keys').mkdir(exist_ok=True)
        for name in [*pages, *record['keys'], *ASSETS]:
            shutil.copyfile(folder / name, PDF / name)
        for name in (current.keys() - pages.keys()) | (keys.keys() - record['keys'].keys()):
            (PDF / name).unlink()
        update_links(record)
        MANIFEST.write_text(json.dumps(record, indent=2) + '\n')


def replace_one(pattern, replacement, text):
    updated, count = re.subn(pattern, lambda _: replacement, text, flags=re.S)
    if count != 1:
        raise ValueError(f'Expected one match for {pattern}, found {count}')
    return updated


def update_links(record):
    pages = record['pages']
    home = ROOT / 'index.html'
    text = home.read_text()
    text = re.sub(r'\d+ units\b', f'{len(pages)} units', text)
    bundles = []
    for name, label in zip(ASSETS, [f'PDF ({sum(pages.values())} pages)', f'ZIP ({len(pages)} PDFs)']):
        url = RELEASES + record['tag'] + '/' + name
        bundles.append(f'    <a class="btn" href="{url}">Download {label}</a>')
        text = replace_one(re.escape(RELEASES) + r'[^/"]+/' + re.escape(name) + r'">Download [^<]+',
                           url + '">Download ' + label, text)
    home.write_text(text)
    rows = []
    units = json.loads(run('node', HERE / 'source.mjs'))
    for i, ((name, count), unit) in enumerate(zip(pages.items(), units, strict=True), 1):
        if not name.startswith(f'unit-{i:02}-') or answer(name) not in record['keys']:
            raise ValueError(f'Incorrect worksheet or missing answer key for unit {i}')
        rows.append(f'''      <tr>
        <td>{i}</td>
        <th scope="row"><a href="../unit{i}/"><span class="hanzi" lang="zh-HK">{escape(unit['zh'])}</span> {escape(unit['title'])}</a></th>
        <td><a class="btn primary" href="../summer-worksheets/{name}" download aria-label="Download PDF for Unit {i} worksheet"><span class="detail">Download</span> PDF</a></td>
        <td><a class="btn" href="../summer-worksheets/{answer(name)}" download aria-label="Download PDF for Unit {i} answer key"><span class="detail">Download</span> PDF</a></td>
      </tr>''')
        path = ROOT / f'unit{i}/index.html'
        html = path.read_text()
        amount = 'four' if count == 4 else str(count)
        card = f'''    <a class="card" href="../summer-worksheets/{name}" download>
      <img src="../words/img/paper.svg" alt="">
      <span class="pill">PDF</span>
      <h2>Worksheet</h2>
      <p>Download {amount} pages of practice for Unit {i}.</p>
    </a>'''
        if '../summer-worksheets/' in html:
            html = replace_one(r'    <a class="card" href="\.\./summer-worksheets/[^"]+"[^>]*>.*?</a>', card, html)
        else:
            anchor = re.search(r'<a [^>]*href="sheet.html"[^>]*>.*?</a>', html, re.S)
            at = anchor.end() if anchor else html.index('<div class="card-grid">') + len('<div class="card-grid">')
            html = html[:at] + '\n' + card + html[at:]
        path.write_text(html)

    directory = ROOT / 'worksheets/index.html'
    html = replace_one(r'<div class="bundles">.*?</div>',
                       '<div class="bundles">\n' + '\n'.join(bundles) + '\n  </div>', directory.read_text())
    directory.write_text(replace_one(r'<tbody>.*?</tbody>',
                                     '<tbody>\n' + '\n'.join(rows) + '\n    </tbody>', html))


def check_url(url, expected):
    if digest(fetch(url)) != expected:
        raise ValueError('Wrong download at ' + url)


def retry(operation):
    for attempt in range(6):
        try:
            return operation()
        except (OSError, ValueError) as error:
            if attempt == 5:
                raise
            print('Retrying:', error, flush=True)
            time.sleep(5 * (attempt+1))


def verify_assets(record):
    for name, sha in record['assets'].items():
        check_url(RELEASES + record['tag'] + '/' + name, sha)


def verify_live(record):
    cache = {}
    def linked(page, link):
        if page not in cache:
            cache[page] = fetch(SITE + page + '?edition=' + record['tag']).decode()
        html = cache[page]
        if f'href="{link}"' not in html:
            raise ValueError(f'Missing {link} on {page or "homepage"}')
    linked('', 'worksheets/')
    for name in ASSETS:
        linked('worksheets/', RELEASES + record['tag'] + '/' + name)
        linked('', RELEASES + record['tag'] + '/' + name)
    verify_assets(record)
    for i, (name, sha) in enumerate(record['units'].items(), 1):
        linked(f'unit{i}/', '../summer-worksheets/' + name)
        linked('worksheets/', f'../unit{i}/')
        for file, checksum in [(name, sha), (answer(name), record['keys'][answer(name)])]:
            linked('worksheets/', '../summer-worksheets/' + file)
            check_url(SITE + 'summer-worksheets/' + file + '?edition=' + record['tag'], checksum)
    print('Verified both live bundles and', len(record['units']), 'worksheets and their answer keys.')


def publish_release(record, sha):
    tag = record['tag']
    count = len(record['units'])
    view = ['gh', 'release', 'view', tag, '--json', 'isDraft,assets']
    try:
        release = json.loads(run(*view))
    except subprocess.CalledProcessError:
        notes = [f'Course commit: {sha}', 'Inputs: ' + record['inputs'],
                 f"{count} units, {sum(record['pages'].values())} pages.", '', 'SHA-256']
        notes.extend(f'- {key}: {value}' for key, value in record['assets'].items())
        run('gh', 'release', 'create', tag, '--draft', '--target', sha,
            '--title', f'Worksheets · Units 1–{count} · {tag[-8:]}', '--notes', '\n'.join(notes))
        release = json.loads(run(*view))
    if release['isDraft']:
        for name in ASSETS:
            if digest((PDF / name).read_bytes()) != record['assets'][name]:
                raise ValueError('Missing or incorrect build output: '+name)
        run('gh', 'release', 'upload', tag, '--clobber', *[PDF / name for name in ASSETS])
        with tempfile.TemporaryDirectory() as tmp:
            run('gh', 'release', 'download', tag, '--dir', tmp)
            if {p.name:digest(p.read_bytes()) for p in Path(tmp).iterdir()} != record['assets']:
                raise ValueError('Draft assets failed verification')
        run('gh', 'release', 'edit', tag, '--draft=false')
    elif sorted(a['name'] for a in release['assets']) != sorted(ASSETS):
        raise ValueError('Unexpected assets on the published release')
    retry(lambda: verify_assets(record))


def publish(record):
    sha = os.environ['GITHUB_SHA']
    if os.environ['GITHUB_REF'] != 'refs/heads/main' or run('git','rev-parse','HEAD') != sha:
        raise ValueError('Only publish the checked main commit')

    def current():
        return run('git', 'ls-remote', 'origin', 'refs/heads/main').split()[0] == sha

    if not current():
        print('Superseded by a newer main commit')
        return
    publish_release(record, sha)
    if not current():
        return
    run('git', 'add', 'index.html', 'unit*/index.html', 'worksheets/index.html',
        'summer-worksheets/unit-*.pdf', 'summer-worksheets/answer-keys/unit-*-answer-key.pdf', MANIFEST)
    if run('git', 'diff', '--cached', '--name-only'):
        run('git', '-c', 'user.name=github-actions[bot]', '-c',
            'user.email=41898282+github-actions[bot]@users.noreply.github.com',
            'commit', '-m', 'Refresh '+record['tag'])
        run('git', 'push', 'origin', 'HEAD:main')
    with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
        print('ready=true', file=out)
        print('revision='+run('git','rev-parse','HEAD'), file=out)


if __name__ == '__main__':
    if sys.argv[1] == 'prepare':
        prepare('--force' in sys.argv)
    elif sys.argv[1] == 'publish':
        publish(json.loads(MANIFEST.read_text()))
    elif sys.argv[1] == 'verify':
        record = json.loads(MANIFEST.read_text())
        retry(lambda: verify_live(record))
    else:
        sys.exit('Use prepare [--force], publish or verify')
