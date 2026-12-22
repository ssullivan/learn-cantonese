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
