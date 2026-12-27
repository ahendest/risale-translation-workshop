---
name: prepare-translation-source
description: Prepare a book's EPUB or PDF source once as located Markdown units, check the result against the source, fix only evidenced defects and report. Reuse readable, correctly routed prepared sources.
---

# Prepare source

You are a fresh preparation agent started by the coordinator when tools/translation.py
prepare reports `preparation_required`. Prepare the source, then stop and report. Do not
translate, start agents or create review reports, workflow state or terminology.

The supplied source file is the only source of truth. Use no other file, edition or web text
unless the user names it.

## EPUB

Run the `preparation_command` that prepare returned, from the `agentic-translate` folder:

```bash
python3 -B tools/prepare_epub.py --epub "SOURCE_EPUB" --book BOOK_ID
```

It writes `sources/<book-id>/segments/NNN-<name>.md`, one unit per spine document in spine
order, split at headings when a document is long, or between paragraphs where it has no
headings, and `sources/<book-id>/overview.md` with the
title, the unit list, the documents it did not convert and the defects it found. Each unit
starts with a level-2 heading naming its spine document; locators are `segment.md:line`.
Author notes follow their unit as Markdown footnotes, each body once at its call, also when
the EPUB keeps it in the same document. Text in every script is copied exactly.
A rerun on the same EPUB reproduces the same files; the tool refuses to overwrite a prepared
source that differs, because changing segmentation needs approval.

Then check:

1. Read the overview. For each document listed as not converted, confirm in the EPUB that it
   is navigation, a cover or publisher material; report any that holds book text.
2. Compare a sample of units (beginning, middle, end, and every unit named under defects)
   with the matching EPUB documents: order, headings, paragraphs and author notes with their
   calls. Text in other scripts, such as Arabic, is copied exactly by the tool; do not check
   it by hand.

## PDF

Work in this order; each step is small and its state is kept in `sources/<book-id>/`, so a
fresh preparation agent continues where the last one stopped.

1. **Check and convert.** Run the `preparation_command` that prepare returned. When it asks
   for pypdf, install it as the message says and run it again. Act on the returned `state`:
   - `closed`: PDF preparation is not open for this source language. Compare each `sample`
     with its page of the PDF and report whether the text layer keeps the letters, their
     marks and their order as printed. Stop.
   - `ocr_required` or `script_mismatch`: report the message. Stop.
   - `passages_to_confirm` or `prepared`: the units, `overview.md` and `passages.json`
     exist. Each unit starts with a level-2 heading naming its pages.
2. **Pages without text.** Look at each page the overview lists. A blank page or a picture
   needs nothing; book text printed as an image is a gap: report its pages.
3. **Passages.** The text layer of a PDF can lose or reorder letters of another script, so
   every unit line with such letters is a passage to compare with the printed page. In book
   order, repeat until none is left:

   ```bash
   python3 -B tools/prepare_pdf.py passages --book BOOK_ID --limit 10
   ```

   Read the returned `pages` of the PDF. For each item whose `text` matches the print
   exactly, run `confirm --book BOOK_ID --passage ID`; otherwise add `--text "LINE"`, the
   whole line with that script's text as printed. The tool refuses any other change to the
   line. Never edit a passage line by hand. When your context runs short, report the
   `unconfirmed` count.
4. **Structure.** For each defect in the overview, move the note call to where the page
   places it. Compare a sample of units (beginning, middle, end) with their pages: headings,
   paragraphs across page breaks, notes, and dropped page numbers and running heads.

## Fixes

Fix a unit only for a defect the source itself proves, by editing that file with the
smallest change. Record each fix, and each source defect you cannot fix, in the overview
under Defects. If meaning, negation, number, proper name, quotation or theology remains
uncertain, hold that passage and report it.

## Project routes

prepare writes project.json. Add only real values: `verbatim_script` with the Unicode
script name (for example `Arabic`) when the source holds text in another script, a quotation
or a whole treatise: the translation keeps it as printed. Omit it when the whole source is
written in that script.
When that script is the one of the Quran text in `knowledge/config.json`, run
`python3 -B tools/translation.py verses --project PROJECT_JSON`: it numbers the verses.
When it reports no label for a language, report that and continue.
Omit progress, release, approval, history or segment status.

## Report

Return to the coordinator: project path, unit count, documents or pages not converted, fixes
made, defects left, passages held and, for a PDF, the `unconfirmed` count.
