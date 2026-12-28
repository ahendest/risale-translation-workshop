# Changelog

## 0.2.0 (2026-12-28)

- This area is now a folder of the risale-translation-workshop repository, with its full history.
- The coordinator asks about new terms and resolves them in the same conversation.
- A kept original is written alone, also at its first use; the form `term (equivalent)` is gone. The
  validator refuses it, and the brief gives no translation for a kept original.
- `progress.json` beside each project records which units are edited and reviewed. `segments` shows
  each unit's `next` step, `--open` only the unfinished ones; `mark` records a stage. `edit` refuses a
  reviewed unit.
- A term that is translated in the text can have a footnote, called at its first use. The brief
  offers it there; the validator demands it by the first unit whose source holds the term, once,
  unaltered and attached to the text.
- The editor receives numbered paragraphs and returns only those it changed, each one whole. A
  paragraph that comes back broken keeps its draft; an answer with unknown, repeated or missing
  numbers changes nothing. `edit` reports `lines_kept_as_draft`.
- Translator and editor prefer today's common word to an archaic one.
- The agents that work on the text receive one task and no other instruction. The translator
  works from the English master, with the language's name filled in; reviewer, editor and the
  term agents work in the target language. `briefs/` holds the master texts of translator, reviewer, term rules and editor;
  `translation.py brief --role translator|reviewer --project P --unit U [--scope TEXT]` prints
  it with the unit's paths, commands and approved terms.
  It replaces the segment-translator and translation-reviewer skills and the Voice and
  Terminology sections of AGENTS.md.
- `translation.py verses` numbers the Quran verses that a book keeps in its verbatim script:
  a note call after the quotation and a footnote with the reference, such as `Coran 2:29`,
  in the source and in the translation, with each language's label. The reference text is
  the Tanzil Uthmani text in `knowledge/sources/quran/`. A quotation gets a number only when
  its letters occur once in the Quran, at word boundaries, and are not too short. The
  validator checks each verse note against its reference.
- A religious formula keeps its original wording, spelled with the target language's letters;
  a blessing on a person is translated.
- Terminology: `Allah` stands where the source names God; the source's words for god, lord and
  the like, also in an address, are translated with their usual word.
- Voice: where the source joins a word and its synonym and both say one thing in the target
  language, the translation writes it once.
- The translator no longer searches earlier translated units for recurring wording: `read`
  gives the approved terms, and the reviewer still checks recurring titles, formulas and names.
- A book can be a PDF with selectable text. `tools/prepare_pdf.py prepare` first checks the
  PDF: selectable text on most pages, a main script that matches `pdf_scripts` in
  `knowledge/config.json`, and a source language for which PDF preparation is open; otherwise
  it stops and writes nothing. It writes the same located units as an EPUB, read from type
  size and position, and `passages.json`, every line with letters of another script.
  `passages` and `confirm` compare those lines with the printed page one by one; a correction
  may change only that script's text. `translation.py prepare` reports a PDF's units
  available when every passage is confirmed. PDF preparation needs pypdf.
- Each unit passes three roles. The translator writes the draft from the source. The editor,
  `translation.py edit`, is a model call that receives only the unit's target text and
  `translations/<language>/SOUL.md`, the instruction written in the target language: no
  source, rule, history or tool, in an empty folder. The reviewer compares with the source
  and corrects meaning only; it no longer reads as a native reader, rewrites sentences or
  corrects grammar, and it leaves wording that keeps the meaning. `edit` keeps the draft of a
  heading and of a line whose note calls, placeholders, kept titles, emphasis marks, verbatim
  text or retained terms changed. SOUL.md is the
  editor's alone: translator and reviewer no longer read it. The call's command is the
  user's `editor_command` in the untracked `local.json`.
- A derived word kept in its original form is an occurrence of its term only when it begins
  with the reading form, as the validator reads it; another form is written alone, and the
  note stays at the term's own first use.
- Explicit term removal can refresh the text copy to empty after the last term is removed; other writes keep the empty-store safeguard.
- Voice names what is the author's (meaning, imagery, emphasis, register) and what is the
  target language's (verb tenses, sentence structure, sentence breaks, discourse markers,
  idiom), and that usage wins where the source's form differs from it; the list of things to
  preserve is gone. The translator no longer compares each paragraph with its
  source: the reviewer does. The reviewer reads the target as a native reader, also corrects
  sentences that read as translated, and returns no language lessons.
- Terminology: every word that the target language can say is translated and not reported,
  also names and attributes of God, honorifics and formulas. A concept is requested only when
  it has no record, the author uses it as a fixed name, and the target language cannot say it
  (its nearest word names another concept, or only a definition says it). The report
  `translated: WORD` is gone: a doubt is no request. A person is named as the source names
  the person, in the target language's letters.
- The reviewer skill is rewritten as one complete job: read the unit's terms, review, correct
  a fixed list of faults, validate, report. A waiting unit is reviewed once, after its terms
  arrive: the reviewer completes its placeholders; the translator no longer does. The
  coordinator gives a unit that the validator rejects to a reviewer.
- The validator reports a waiting placeholder after every other check, so a waiting unit
  shows its other faults first; it still fails. The translator runs the validator on its unit.
- `translation.py verbatim` restores the source's exact characters in verbatim words whose
  combining marks changed order in a copy; the validator names the command. `read` returns the
  source path and the known terms, no longer the text: the source file is read once.
- Text in the verbatim script is kept as printed also when it is a whole treatise. The
  preparation agent records unfixed source defects in the overview.

- A concept with a usual target-language word is translated without a term request; only a
  concept without one is requested and holds its unit. A word translated in doubt is reported
  as `translated: WORD` and its unit does not wait.
- A retained term is written alone after its first use; the form `term equivalent` is gone.
  Store schema 12 drops `later_use`; a text copy written before it is still imported. A term
  with an equivalent and no footnote now has its first use `term (equivalent)`. A book
  translated before this change fails validation at such terms until it is revised.
- `read` returns the approved wording of each known term, `first_use`, and the footnote when
  the unit holds the first use; translators no longer look each known term up.
- `prepare_epub.py` divides a long document without headings between paragraphs into units of
  about `LONG` characters; a paragraph is never cut. Headings that follow each other without
  text stay with the text after them. Prepared books stay as they are.
- One store per source language: `knowledge/SOURCE_LANG.sqlite` holds that language's
  dictionaries (`dictionaries` in `knowledge/config.json`) and the terms approved for its books;
  its text copy is `knowledge/SOURCE_LANG.jsonl`. Every `knowledge.py` command takes
  `--source-language`; a store refuses terms of another source language. `workshop.py` splits
  an earlier single store once and keeps the old files as `.old`.
- Steps move out of AGENTS.md into the `translation-coordinator` and `segment-translator`
  skills, so each fresh agent loads only its own steps; AGENTS.md keeps Voice, Terminology and
  the boundaries. Rules of the workshop root are no longer repeated. Book text names God as
  Allah in every target language. `translations/<language>/SOUL.md` holds the user's own style
decisions for a target language: the coordinator writes it and Git does not track it.
- `import-lisan` joins each continued part `(تابع...)` to the entry it continues, so every
  Lisan al-Arab entry has its root as headword; a changed reading replaces the Lisan data.
- CI pins `actions/checkout` v7.0.1 and `actions/setup-python` v7.1.0 by commit (Node.js 24),
  with a read-only token that the checkout does not keep.
- `word_prefixes` in `knowledge/config.json` lists, per source language, the prefixes attached
  to the front of a word. Term lookup, `scan` and `term-request` accept them, so a record of an
  Arabic word also finds the word with an attached article or particle.
- Each user's term store is their own and starts empty. `knowledge/knowledge.jsonl` is a local,
  untracked text copy and backup; `knowledge/sources/legacy-records.json` is no longer shipped.
- Store schema 11: `lugat` names each entry's `dictionary`. `import-lisan` imports the Lisan
  al-Arab text (Arabic, by root) that the workshop downloads; `lugat search` and `lugat get`
  return the dictionary name; `integrity` counts entries per dictionary. Search ignores tatweel.
- Store schema 10: every term records its `source_language`. Lookups, `scan` and the validator
  use only records of the book's source language, so an Arabic book no longer receives wording
  approved for Turkish books. `terms find` needs `--source-language`; `terms list` accepts it.
  The existing records are from Turkish books and carry `tr`. Rebuild an older store from
  `knowledge/knowledge.jsonl` (the workshop's `workshop.py` does this).
- Agent instructions carry no source- or target-language example words; only the
  terminology area writes terms.
- The tools write their output as UTF-8 and read the store schema as UTF-8 on every system;
  on Windows they failed on non-ASCII text in piped output. The checks run on Linux, Windows
  and macOS. Paths in tool output and project files use `/` on every system.
- The coordinator appends missing terms to `punctual-term-translation/results/requested-terms.md`.
- Segment translators request a concept only when no ordinary target-language word carries its
  full meaning in the paragraph; in doubt they request it.
- Store schema 9: `reading_form` and `translation` may be null and `later_use` records whether
  later uses repeat the equivalent or keep the original alone; a record may hold only a note.
  Term IDs are the plain term slug, without a prefix or language; the validator recognizes a
  term note by its ID in the store. Rebuild an older store from `knowledge/knowledge.jsonl`.

- Store schema 8: `footnote` may be null for a term approved without a note; every use of such
  a term reads `term equivalent`. Rebuild an older store from `knowledge/knowledge.jsonl`.
- Translators request every religious or technical concept without an approved record; later
  uses place the equivalent directly after the term. The validator collapses whitespace in
  verbatim runs and ignores waiting placeholders outside the scope and term IDs inside note calls. In the target text it keeps letter diacritics, and an inflected
  reading form of three letters or fewer counts only before its equivalent. A kept title is
  written `_Title_`; terms inside it are not term uses.
- Store schema 7 holds the dictionary and approved terms only. The `placements` table, the
  `place`, `check` and `migrate` commands and `first_expression` are removed; a store of another
  schema is rebuilt from `knowledge/knowledge.jsonl`, which no longer lists placements. `scan`
  takes `--project` and `--units`; `lugat get` follows "Bak:" references one step.
- A term's first-use note is read from the translation: in book order, the first retained
  occurrence carries `[^TERM_ID]`, defined once with the exact approved footnote in the same unit.
- `knowledge/config.json` lists the accepted source languages (`source_languages`: Arabic and
  Turkish); `prepare` refuses another. The target language is free.
- `term-request` reuses only an exact original; a prefix match or an approved term inside a
  compound is returned as `candidates` for a context decision. Matching ignores the apostrophe
  form and vowel signs (Arabic harakat).
- Only the first use carries the parenthetical: `Rahman (cel mai milostiv)[^term-ro-rahman]`,
  later `Rahman cel mai milostiv`. The validator rejects empty units, changed author notes, a
  first use without its parenthetical or note and a later use with a parenthetical. The success
  line names what was checked.
- The preparation agent and the reviewer no longer check Arabic quotations by hand; the
  validator's verbatim check covers them.
- `prepare` always creates or reuses `translations/<target>/<book>/project.json`; `--create`
  and `--project` are removed. Units list their line count only.
- EPUB preparation emits a same-document EPUB 3 note body once, at its call, and keeps the
  source list numbers (`<ol start>`, `<li value>`).

## 0.1.0 (2026-10-25)

First public release.

- The source of a book is its EPUB file. `tools/prepare_epub.py` turns it into located units,
  one per spine document in spine order, split at headings when long, with author notes and
  text in every script copied exactly. Reruns are byte-identical.
- Arabic is ordinary text. There is no Arabic index, placeholder or crop. A project may declare
  `verbatim_script`; the shared validator then checks that every quotation in that script is
  copied exactly.
- Locators are `segment.md:line`. The shared store is schema 6: placements record the source
  line and the translation line of the footnote call. Page and PDF routes are removed.
- One shared validator, `tools/validate_translation.py`, with unit scope (`--units 001-010`).
- Books are no longer tracked. The earlier PDF-based books moved out of the repository.
- MIT licence and CI.
