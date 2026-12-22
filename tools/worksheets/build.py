# /// script
# requires-python = ">=3.14,<3.15"
# dependencies = ["reportlab>=4.2", "fonttools>=4.50", "pymupdf>=1.24"]
# ///
"""Run with uv run tools/worksheets/build.py /path/to/NotoSansHK.ttf."""
import csv
import json
import os
import random
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pymupdf
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as PdfFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(os.environ.get('WORKSHEET_OUTPUT', ROOT / 'summer-worksheets'))
OUT.mkdir(exist_ok=True)
data = json.loads(subprocess.check_output(['node', HERE / 'source.mjs']))
titles = [(u['zh'], u['title']) for u in data]


def by_unit(records):
    result = {}
    for record in records:
        number = int(record.split()[0])
        assert number not in result and 1 <= number <= len(data), record.splitlines()[0]
        result[number] = record
    return result


blocks = by_unit((HERE / 'activities.txt').read_text().split('\n', 1)[1].strip().split('\n\n'))
choices = by_unit(re.split(r'\n(?=\d+(?:\n| Jyutping))', (HERE / 'choices.txt').read_text().strip()))
assert blocks.keys() == choices.keys(), 'Provide both activities and choices for each curated unit'
font = TTFont(sys.argv[1], recalcTimestamp=False)
glyphs = font.getBestCmap()
if 'fvar' in font:
    from io import BytesIO
    buffer = BytesIO()
    instantiateVariableFont(font, {'wght': 450}, inplace=True).save(buffer)
    buffer.seek(0)
else:
    buffer = sys.argv[1]
pdfmetrics.registerFont(PdfFont('HK', buffer))
coverage = []
files = []
W, H = 612, 792


def canvas(path, title):
    c = Canvas(str(path), pagesize=(W, H), invariant=True)
    c.setTitle(title)
    c.setAuthor('Learn Cantonese')
    return c


def put(x, y, value, size=13, width=None, align='left', bold=False, grey=0):
    value = str(value)
    assert all(ord(ch) in glyphs for ch in value), (n, value, set(value)-set(map(chr, glyphs)))
    size = min(size, (width or 568-x) / pdfmetrics.stringWidth(value, 'HK', 1))
    assert size >= 9, (n, value, size)
    length = pdfmetrics.stringWidth(value, 'HK', size)
    x -= length * {'left': 0, 'center': .5, 'right': 1}[align]
    assert 40 <= x and x + length <= 572 and 25 <= y <= 762, (x, y, value)
    c.saveState()
    c.setFillGray(grey)
    c.setStrokeGray(grey)
    ob = c.beginText(x, H-y)
    ob.setFont('HK', size)
    if bold:
        c.setLineWidth(size * .026)
        ob.setTextRenderMode(2)
    ob.textOut(value)
    c.drawText(ob)
    c.restoreState()


def line(x, y, end, bottom=None, weight=.55, grey=.2):
    c.setStrokeGray(grey)
    c.setLineWidth(weight)
    c.line(x, H-y, end, H-(bottom if bottom is not None else y))


def heading(y, label, desc):
    put(46, y, label, 15, bold=True)
    put(62+pdfmetrics.stringWidth(label, 'HK', 15), y, desc, 11)


def page(k):
    put(46, 44, f'練習紙    WORKSHEET     /     {n:02}', 11, bold=True)
    put(566, 44, f'{zh}    {title}', 12, 273, 'right', True)
    line(46, 55, 566, weight=1.2)
    line(46, 735, 566)
    put(46, 753, 'LEARN CANTONESE     /     廣東話', 9.5)
    put(566, 753, f'Unit {n:02}      •      {k} / {page_count}', 10, 120, 'right')


def shuffled(items):
    result = list(items)
    for _ in range(100):
        rng.shuffle(result)
        if all(a != b for a, b in zip(result, items)):
            return result
    raise ValueError(f"Unit {n}: cannot shuffle {items}")


def bank(y, options):
    ordered = sorted(set(options))
    rng.shuffle(ordered)
    line(127, y-21, 485)
    put(306, y, '     '.join(ordered), 15, 350, 'center')
    line(127, y+10, 485)


def match(group, start, y, step):
    order = shuffled(list(range(len(group))))
    for j, item in enumerate(group):
        idx = start+j+1
        yy = y+j*step
        put(49, yy, f'{idx}.', 11)
        word = item['hanzi']
        if sum(w['hanzi'] == word for w in words) > 1:
            word += '   '+item['jyutping']
        put(83, yy, word, 15, 134)
        line(224, yy+2, 266)
        choice = group[order[j]]
        meaning = choice['english'].replace('係唔係', 'the longer form')
        put(278, yy, meaning, 12.3, 286)
        answers.append((idx, start+1+order[j], choice))
        coverage.append((n, item['id'], item['hanzi'], item['jyutping'], 1 if start < split else 2, idx,
                         'target' if item in unit['words'] else 'example'))


def student():
    page(1)
    put(46, 89, '姓名  Name', 12)
    line(119, 92, 321)
    put(351, 89, '日期  Date', 12)
    line(419, 92, 566)
    heading(130, '一、配對', 'Write the matching number on each line. Work within each group.')
    half = (split+1)//2
    for j, group in enumerate([words[:half], words[half:split]]):
        y = 157+j*285
        put(48, y, 'GROUP  '+('A' if j == 0 else 'B'), 10, bold=True)
        line(111, y-4, 566, grey=.65)
        match(group, j*half, y+32, 222/(len(group)-1))
    c.showPage()
    page(2)
    more = words[split:]
    y = 97
    if more:
        heading(83, '一、配對', 'Group C   /   Continue matching within this group.')
        spacing = min(31, 224/(len(more)-1))
        match(more, split, 111, spacing)
        y = 111 + spacing*(len(more)-1) + 38
    desc = {1:'Match each character to its reading.', 4:'Match the numbers.',
            18:'Connect each word to its opposite.'}.get(n, 'Draw lines to complete the words or phrases.')
    heading(y, '二、連線', desc)
    right = shuffled([r for l, r in pairs])
    step = (708-y-90)/11
    for i, ((left, _), other) in enumerate(zip(pairs, right)):
        yy = y+step*(i+1)
        put(55, yy, f'{i+1}.', 11)
        put(95, yy, left, 16)
        put(412, yy, other, 16)
        for x in (190, 385):
            c.circle(x, H-yy+5, 1.7, stroke=0, fill=1)
    y += step*6+50
    heading(y, '三、圈出正確的字詞', 'Circle the word that matches the Jyutping.' if n == 1
            else 'Circle the correct choice in each line.')
    for i, (left, target, alt, right, hint) in enumerate(readings):
        yy = y+step*(i+1)
        put(55, yy, f'{i+1}.', 11)
        options = [target, alt]
        rng.shuffle(options)
        put(82, yy, left+'（'+' / '.join(options)+'）'+right, 14, 252)
        put(343, yy, hint, 12 if n == 1 else 11, 223)
    c.showPage()
    page(3)
    heading(86, '四、填充', 'Fill each gap from the bank. You may use an answer more than once.')
    bank(125, [g[1] for g in gaps])
    for i, (left, answer, right, hint) in enumerate(gaps):
        yy = 171+i*34
        put(49, yy, f'{i+1}.', 11)
        if left:
            put(81, yy, left, 15)
        x = 83+pdfmetrics.stringWidth(left, 'HK', 15)
        line(x, yy+2, x+40)
        if right:
            put(x+43, yy, right, 15)
        put(300, yy, hint, 11.8, 266)
    heading(389, '五、找部首', 'Choose the dictionary radical for each character.')
    bank(429, [r for w, r in radicals])
    for i, (w, r) in enumerate(radicals):
        yy = 478+i//2*42
        x = 64+i%2*265
        put(x, yy, f'{i+1}.', 11)
        put(x+40, yy, w, 21)
        line(x+85, yy+2, x+182)
    heading(568, '寫字練習', 'Trace the grey character, then write it on your own.')
    for i, ch in enumerate(tracing):
        y = 588+i*46
        for j in range(10):
            x = 76+j*46
            c.setStrokeGray(.48)
            c.setLineWidth(.5)
            c.rect(x, H-y-40, 40, 40, fill=0)
            c.setDash(2, 2)
            line(x, y+20, x+40, grey=.8)
            line(x+20, y, x+20, y+40, grey=.8)
            c.setDash()
            if j < 2:
                put(x+20, y+31, ch, 30, 38, 'center', grey=.73*j)
    c.showPage()
    page(4)
    heading(84, '六、重新排列', 'Put the tones in ascending number order.' if n == 1 else
            'Put the pieces in order. Write the result on the line.')
    for i, (parts, hint) in enumerate(order):
        y = 116+i*60
        put(49, y, f'{i+1}.', 11)
        put(80, y, '   /   '.join(shuffled(parts)), 14, 245)
        put(566, y, hint, 11, 230, 'right')
        line(80, y+29, 562)
    heading(373, '七、分類', 'Circle the three items in each column that fit its heading.')
    for j, (label, items) in enumerate(groups):
        x = 46+j*173
        put(x+86, 410, label, 12, 165, 'center', True)
        choices = items + [rng.choice(other) for name, other in groups if name != label]
        rng.shuffle(choices)
        for i, word in enumerate(choices):
            put(x+86, 437+26*i, word, 14, 164, 'center')
    for j in range(4):
        line(46+j*173, 391, 46+j*173, 547)
    for j in range(7):
        line(46, 391+j*26, 565)
    heading(574, '八、會話', 'Practice in Cantonese')
    for i, (prompt, syllables, english, _) in enumerate(talk):
        y = 602+i*50
        put(49, y, f'{i+1}.', 11)
        # Reserve a column for each character and its full tone-numbered reading.
        widths = [max(26, pdfmetrics.stringWidth(jp, 'HK', 10)+5) for jp in syllables]
        assert sum(widths) <= 298, (n, prompt)
        x = 70
        for ch, jp, width in zip(prompt, syllables, widths):
            put(x+width/2, y, ch, 16, width, 'center')
            put(x+width/2, y+15, jp, 10, width, 'center', grey=.24)
            x += width
        if prompt.endswith('？'):
            put(x-3, y, '？', 15)
        put(386, y+6, english, 11, 180)
    c.showPage()


def teacher():
    key.bookmarkPage(unit['unit'])
    key.addOutlineEntry(title, unit['unit'])
    put(46, 47, f'{n:02}    {zh}    {title}', 17, 365, bold=True)
    put(566, 47, 'WORKSHEET KEY', 12, 135, 'right', True)
    line(46, 60, 566)
    heading(88, '一、配對', 'English lines in order   /   Write the number shown before each word.')
    half = (len(answers)+1)//2
    for j, (idx, answer, entry) in enumerate(answers):
        x = 47+265*(j//half)
        y = 113+(j%half)*16
        put(x, y, f'{idx:02}   →   {answer:02}', 10, 56, bold=True)
        put(x+60, y, entry['hanzi']+'   '+entry['jyutping'], 10.5, 192)
    for y, label, vals in [
        (383, '二、連線', [' → '.join(pair) for pair in pairs]),
        (450, '三、選擇', [w[1] for w in readings]),
        (516, '四、填充', [a for _, a, _, _ in gaps]),
        (553, '五、部首', [w+' → '+r for w, r in radicals]),
        (591, '六、排列', [''.join(p) for p, _ in order]),
        (655, '七、分類', ['、'.join(items) for _, items in groups]),
        (696, '八、會話', [row[-1] for row in talk])]:
        line(46, y-17, 566, grey=.65)
        put(46, y, label, 11, bold=True)
        cols = min(len(vals), 3) if y != 591 and y != 553 else (2 if y == 591 else 4)
        if y == 516:
            cols = 6
        for i, val in enumerate(vals):
            put(116+450/cols*(i%cols), y+23*(i//cols), f'{i+1}.  {val}', 11.5, 450/cols-5)
    put(46, 724, 'Writing practice    '+ '    '.join(tracing), 11)
    put(46, 748, 'Practice in Cantonese   /   Read the phrases aloud. Accept other natural replies to questions.', 10)
    c.showPage()


# Questions composed for these worksheets that have no whole-phrase entry.
QUESTIONS = {
    '你要幾多個橙呀？': ('nei5 jiu3 gei2 do1 go3 caang2 aa3', 'How many oranges would you like?'),
    '你要乜嘢呀？': ('nei5 jiu3 mat1 je5 aa3', 'What would you like?'),
    '你同邊個住呀？': ('nei5 tung4 bin1 go3 zyu6 aa3', 'Who do you live with?'),
    '你點去呀？': ('nei5 dim2 heoi3 aa3', 'How will you get there?'),
    '你戴唔戴眼鏡呀？': ('nei5 daai3 m4 daai3 ngaan5 geng2 aa3', 'Do you wear glasses?'),
    '你同佢一樣高嗎？': ('nei5 tung4 keoi5 jat1 joeng6 gou1 maa3', 'Are you both the same height?'),
    '你要幾多斤香蕉呀？': ('nei5 jiu3 gei2 do1 gan1 hoeng1 ziu1 aa3', 'How many catties of bananas?'),
}
TRANSLATIONS = {
    '十四': 'Fourteen', '四十': 'Forty', '幾多個？': 'How many? (2)',
    '呢個係乜嘢呀？': 'What is this? (an apple)',
    '邊個快啲呀？': 'Which is faster, a plane or a bus?',
    '佢係邊個呀？': 'Who is that?',
    '你有幾多個兄弟姊妹呀？': 'How many siblings do you have?',
    '你覺得點呀？': 'How do you feel?',
    '唔該加水': 'More water, please.', '唔該埋單': 'The bill, please.',
    '對唔住': 'I’m sorry.',
}


def practice_row(pair, examples):
    prompt, reply = pair.split('/')
    if prompt in QUESTIONS:
        reading, english = QUESTIONS[prompt]
    else:
        entry = examples[prompt]
        reading = entry['jyutping']
        english = TRANSLATIONS.get(prompt, entry['english'])
    syllables = reading.split()
    assert len(syllables) == len(prompt.removesuffix('？')), prompt
    assert all(re.fullmatch('[a-z]+[1-6]', jp) for jp in syllables), reading
    return prompt, syllables, english[0].upper()+english[1:], reply


def prepare():
    global pairs, gaps, radicals, order, groups, talk, words, split, answers, readings
    header, p, g, r, o, cats, a = blocks[n].splitlines()
    if header != f'{n} {title}':
        print(f'Unit {n} renamed from {header} to {title}. Review the activity heading.')
    pairs = [x.split('/') for x in p.split()]
    assert all(len(set(col)) == 6 for col in zip(*pairs)), pairs
    gaps = [re.fullmatch(r'(.*?)\[(.)\](.*?) (.+)', x).groups() for x in g.split('|')]
    radicals = r.split()
    ex = {x['hanzi']:x for x in unit['examples']}
    order = []
    for x in o.split():
        parts = x.split('/')
        hint = ex[''.join(parts)]['english'] if n != 1 else ('1 → 3' if i_tone(parts[0]) == '1' else '4 → 6')
        order.append((parts, hint))
    groups = [(s.rsplit(' ', 3)[0], s.rsplit(' ', 3)[1:]) for s in cats.split('|')]
    global tracing
    tracing = '菜心果' if n == 20 else unit['write'][:3]
    examples = {x['hanzi']: x for lesson in data[:n] for x in lesson['examples']}
    talk = [practice_row(x, examples) for x in a.split('|')]
    assert [len(x) for x in (pairs, gaps, radicals, order, groups, talk)] == [6, 6, 4, 4, 3, 3]
    words = list(unit['words'][:32])
    extra = {4:'零 八 十 十二 十四 四十 一百零一 第三 兩個 一千零一', 18:'好多 唔啱 一歲 飛機最快 我比你高'}
    words.extend(ex[x] for x in extra.get(n, '').split())
    words = words[:32]
    split = 16 if 20 < len(words) < 26 else min(len(words), 20)
    answers = []
    if n == 1:
        readings = [('', ex[w]['hanzi'], alt, '', ex[w]['jyutping'])
                    for w, alt in zip('史墳牛雞車', '試分魚街水')]
    else:
        readings = [re.fullmatch(r'(.*?)\[(.*?)/(.*?)\](.*?) (.+)', x).groups()
                    for x in choices[n].splitlines()[1:]]
    assert len(readings) == 5
    known = set(''.join(x['hanzi'] for v in data[:n] for x in v['examples']))
    practice = tracing + p + g + o + cats + a + choices[n] + ''.join(w for w, _ in radicals)
    assert not set(re.findall('[一-鿿]', practice)) - known, (n, set(re.findall('[一-鿿]', practice)) - known)


def i_tone(word):
    return next(x['jyutping'][-1] for x in unit['words'] if x['hanzi'] == word)


def verify(path, count):
    with pymupdf.open(path) as doc:
        assert len(doc) == count
        for page in doc:
            assert list(page.rect) == [0, 0, W, H]
            assert '�' not in page.get_text()
            assert len(page.get_text()) > 100
            for x0, y0, x1, y1, *_ in page.get_text('words'):
                assert 36 <= x0 < x1 <= 576 and 22 < y0 < y1 < 773, (path, x0, y0, x1, y1)
            words_on_page = page.get_text('words')
            for i, word in enumerate(words_on_page):
                for other in words_on_page[i+1:]:
                    overlap = pymupdf.Rect(word[:4]) & pymupdf.Rect(other[:4])
                    assert overlap.width <= 2 or overlap.height <= 5, (path, page.number, word, other)
            page.get_pixmap(matrix=pymupdf.Matrix(.7, .7))


def practice_pages(rows, offset):
    """Generate self-contained practice from dictionary data, without invented translations."""
    for start in range(0, len(rows), 8):
        batch = rows[start:start+8]
        number = offset + start//8 + 1
        page(number)
        heading(90, '讀寫練習', 'Read aloud, copy the word, then cover the left side and write it again.')
        put(47, 121, 'Word and reading', 11, bold=True)
        put(304, 121, 'Copy', 11, bold=True)
        put(447, 121, 'From memory', 11, bold=True)
        for i, row in enumerate(batch):
            y = 156 + 72*i
            put(47, y, f'{start+i+1}.', 11)
            put(76, y, row['hanzi'], 16, 210)
            put(76, y+19, row['jyutping'], 11, 210)
            put(76, y+36, row['english'], 11, 210)
            for x in (304, 447):
                line(x, y+23, x+119)
            coverage.append((n, row['id'], row['hanzi'], row['jyutping'], number, start+i+1, 'target'))
        c.showPage()


def recall_pages(rows, offset):
    """For short units, supplement writing with closed-book recall and pronunciation."""
    for k in range(offset+1, 5):
        page(k)
        prompt, answer = [('english', 'hanzi'), ('hanzi', 'jyutping'), ('jyutping', 'english')][k-2]
        label = {'english':'English meaning', 'hanzi':'Chinese word', 'jyutping':'Jyutping with tones'}
        heading(90, '溫習', 'Write the '+label[answer]+'. Check your work against the practice pages.')
        # Homophones and repeated translations need a second cue.
        for i, row in enumerate(rng.sample(rows, len(rows))):
            y = 137+i*min(60, 561/max(1, len(rows)-1))
            put(47, y, f'{i+1}.', 11)
            cue = row[prompt]
            if sum(r[prompt] == cue for r in rows) > 1:
                other = next(key for key in ('hanzi','english','jyutping') if key not in (prompt, answer))
                cue += '  '+row[other]
            put(79, y, cue, 13, 235)
            line(331, y+2, 562)
        c.showPage()


def practice_key(rows, first):
    if first:
        key.bookmarkPage(unit['unit'])
        key.addOutlineEntry(title, unit['unit'])
    for start in range(0, len(rows), 25):
        put(46, 47, f'{n:02}    {zh}    {title}', 17, 365, bold=True)
        heading(87, '溫習', 'Vocabulary reference for writing and recall. Accept equivalent meanings.')
        for i, row in enumerate(rows[start:start+25]):
            y = 119+i*24
            put(47, y, f'{start+i+1}.', 10)
            put(77, y, row['hanzi'], 12, 108)
            put(192, y, row['jyutping'], 11, 152)
            put(350, y, row['english'], 11, 216)
        c.showPage()


if len(sys.argv) > 2:
    OUT = OUT / 'pilots'
    OUT.mkdir(exist_ok=True)
keyfile = OUT / 'teacher-key.pdf'
key = canvas(keyfile, 'Worksheets | Teacher Key')
starts, key_starts, key_count = [], [], 0
for n, unit in enumerate(data, 1):
    zh, title = titles[n-1]
    if len(sys.argv) > 2 and str(n) not in sys.argv[2:]:
        continue
    rng = random.Random(n)
    print(f'Building Unit {n}: {title}', flush=True)
    assert unit['words'], f'Unit {n}: no dictionary targets'
    curated = n in blocks
    if curated:
        prepare()
        assert len(words) >= 4, f'Unit {n}: too few entries for curated matching'
        assert len({w['english'] for w in words}) == len(words), f'Unit {n}: duplicate matching meanings'
    else:
        for field in ('hanzi', 'jyutping', 'english'):
            if any(not w.get(field) for w in unit['words']):
                raise ValueError(f'Unit {n}: missing {field}')
        print(f'::notice::Unit {n} uses automatic vocabulary exercises. Review before adding curated activities.')
    additional = unit['words'][32:] if curated else unit['words']
    practice_count = (len(additional)+7)//8
    page_count = 4+practice_count if curated else max(4, practice_count)
    starts.append((title, page_count))
    key_starts.append(key_count)
    key_count += int(curated) + (len(additional)+24)//25
    slug = re.sub('[^a-z]+', '-', title.lower().replace('&', 'and'))
    path = OUT / f'unit-{n:02}-{slug}.pdf'
    c = canvas(path, f'Worksheet {n:02} | {title}')
    if curated:
        student()
    practice_pages(additional, 4 if curated else 0)
    if not curated:
        recall_pages(additional, practice_count)
    c.save()
    verify(path, page_count)
    files.append(path)
    c = key
    if curated:
        teacher()
    practice_key(additional, not curated)
key.save()
verify(keyfile, key_count)
key_starts.append(key_count)
keydir = OUT / 'answer-keys'
keydir.mkdir(exist_ok=True)
with pymupdf.open(keyfile) as full:
    for i, path in enumerate(files):
        single = keydir / (path.stem + '-answer-key.pdf')
        with pymupdf.open() as part:
            part.insert_pdf(full, from_page=key_starts[i], to_page=key_starts[i+1]-1)
            part.set_metadata({'title': full.get_toc()[i][1]+' | Worksheet Key', 'author': 'Learn Cantonese'})
            part.save(single, garbage=4, deflate=True, no_new_id=True)
        verify(single, key_starts[i+1]-key_starts[i])
if len(files) == len(data):
    required = [(i,w['id']) for i,u in enumerate(data,1) for w in u['words']]
    tested = [row[:2] for row in coverage if row[-1]=='target']
    assert sorted(tested) == sorted(required)
    with (OUT / 'coverage.csv').open('w', encoding='utf-8-sig') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('unit id hanzi jyutping page question type'.split())
        writer.writerows(coverage)
    with zipfile.ZipFile(OUT / 'student-worksheets.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.writestr(zipfile.ZipInfo(path.name), path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    with pymupdf.open() as combined:
        toc = []
        for path, (label, count) in zip(files, starts):
            toc.append([1, label, len(combined)+1])
            with pymupdf.open(path) as part:
                combined.insert_pdf(part)
        combined.set_metadata({'title': 'Worksheets | Learn Cantonese'})
        combined.set_toc(toc)
        combined.save(OUT / 'all-student-worksheets.pdf', garbage=4, deflate=True, no_new_id=True)
    verify(OUT / 'all-student-worksheets.pdf', sum(count for _, count in starts))
    with pymupdf.open(OUT / 'all-student-worksheets.pdf') as book, zipfile.ZipFile(OUT / 'student-worksheets.zip') as archive:
        assert book.get_toc() == toc and archive.namelist() == [p.name for p in files]
        for path, (_, _, start) in zip(files, toc):
            assert archive.read(path.name) == path.read_bytes()
            with pymupdf.open(path) as chapter:
                for i, page in enumerate(chapter):
                    assert page.get_pixmap().digest == book[start-1+i].get_pixmap().digest
    (OUT / 'pages.json').write_text(json.dumps(dict(zip([p.name for p in files], [count for _,count in starts]))))
    print(len(required), 'dictionary targets checked')
print(len(files), 'units rendered and verified')
