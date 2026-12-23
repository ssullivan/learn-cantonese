# Worksheets

From the repository root, run the following with Node and uv installed.
Use the [Noto Sans HK variable TrueType font](https://github.com/google/fonts/tree/main/ofl/notosanshk) and keep its OFL license with any redistributed font file.

```sh
uv run tools/worksheets/build.py /path/to/NotoSansHK.ttf
```

To preview specific units, append numbers such as `1 4 20`. This writes to
`summer-worksheets/pilots/` so a preview does not replace the full key.

The full build produces four US Letter pages per unit, a ZIP of the individual
PDFs, a combined student PDF, a combined teacher key, individual PDFs in `answer-keys/` and a CSV that maps each
dictionary ID to its student question. Print at actual size. For duplex
printing use long-edge binding.

## Content

- The unit order, titles, vocabulary, pronunciations and writing models come
  from the site. Matching groups use every new dictionary entry. Units 4
  and 18 include extra lesson examples. A row marked `example` in the CSV is
  supplemental.
- Each block in `activities.txt` starts with the unit number and title.
  The next six lines give pairs, gap fills, character and dictionary radical
  pairs, ordering tasks, categories, and oral prompts with sample answers.
  Slashes mark joins, brackets mark answers, and pipes separate longer items.
- In `choices.txt`, the first bracketed alternative is correct before
  shuffling. Unit 1 uses tone and Jyutping exercises. Unit 4 uses number
  building, and Unit 18 matches opposites. Section 4 practises classifiers
  or a topic-specific word bank. Section 5 includes handwriting grids.
- Keep the unit numbers stable for reproducible shuffles. Check that each
  question has a clear intended answer, especially when changing categories
  or matching pairs. Accept other natural spoken answers.

The generator checks character coverage against the current and preceding
lessons, checks font glyphs, validates the ordering prompts against site
examples, renders every page, checks for margin and text collisions and
compares the target IDs with the site dictionary. Review printed spacing
after layout changes.

## Automatic publication

Push the course changes to main as usual. Pull requests run a read-only preview.
The Check workflow regenerates the complete edition when the resolved vocabulary,
writing models, unit list, titles, exercise sources, generator, lockfile or font
change. It reuses the previous edition for unrelated changes. The pinned build
uses Node 22.23.2, uv 0.12.1 and Python 3.14.6.

Add a numbered unit and its bilingual homepage card in course order. Include
dictionary entries and the normal lesson data. CI adds the worksheet card, the individual worksheet and answer key PDFs,
and the corresponding row in `worksheets/index.html`. A unit without authored exercises gets vocabulary writing and recall
practice. Review the automatic exercises, then add matching unit numbers to
both activities.txt and choices.txt to supply curated material. The generator
retains reviewed work and adds pages for large vocabulary sets. A change
that invalidates a reviewed exercise needs a content edit before publication.

To preview the complete update, use a disposable checkout and run

    python3 tools/worksheets/edition.py prepare --force
    node tools/check.mjs
    python3 tools/worksheets/test_edition.py

The preview updates generated files and links locally. Leave publication of
the edition manifest, individual PDFs, directory and release links to Actions.
The two release bundles contain student worksheets only. The combined teacher
key and coverage data stay local to the standalone build above.

### Operations

- Pages uses GitHub Actions. The repository variable WORKSHEET_PUBLISH must
  be true to publish. Set it to false to pause publication while retaining
  read-only checks. The main publishing job needs contents write access and
  the deployment job needs Pages write access and OIDC.
- Every edition has a release tag derived from its inputs. The workflow
  checks the two uploaded student assets before publishing, commits the
  individual PDFs, counts, links and edition.json to main, then deploys
  that exact tree. Pull main before starting more work after a course edit.
- To retry, run Check on main from the Actions tab. Select force to rebuild
  missing assets or test reproducibility. Reruns reuse a matching release.
  A hash mismatch stops publication. Inspect the failing unit or release
  before retrying. Never overwrite a published edition.
- The live worksheet-revision.txt file records the deployed Git commit.
  If verification fails, the workflow attempts to restore the previous
  revision when available. For manual recovery run Check on main with
  restore set to a full previous main commit SHA. This redeploys the site
  without changing branch history. Fix main before the next normal push.
- Run python3 tools/worksheets/edition.py verify from a synced checkout
  to compare live links and downloads with the committed manifest.
