---
name: translation-coordinator
description: Coordinate a book translation. Prepare the source, give each unit to a fresh segment translator, have its draft edited without the source and then reviewed against the source by a fresh reviewer, collect missing terms and validate.
---

# Coordinate the translation

Require the source language, the target language and an existing EPUB file; ask for missing
fields. The source language must be one of `source_languages` in
`knowledge/config.json`; the target language is free. The supplied EPUB is the only source of
truth; use no other edition unless the user names it. Derive the book ID from the filename.
Without narrower scope, proceed through the book in order, preserving accepted translation.

Run from agentic-translate. Replace uppercase arguments with request values or returned
IDs/paths.

The agent that receives the request coordinates. It runs the commands below, starts fresh
agents and keeps only their short reports; it does not read or translate book text itself.
Every fresh agent starts without inherited history, with AGENTS.md, its skill and the paths it needs.
When an agent is refused or stops before its report, start it once more with the same task
in a shorter prompt of one unit; only a second refusal goes to the user.

1. Prepare routes without loading book text:

   ```bash
   python3 -B tools/translation.py prepare --source "SOURCE_FILE" --source-language SOURCE_LANG --target-language TARGET_LANG
   ```

   It creates or reuses `translations/TARGET_LANG/BOOK_ID/project.json`; external originals
   are imported unchanged. For `preparation_required`, start a preparation
   agent of your own model with the
   [prepare-translation-source skill](../prepare-translation-source/SKILL.md),
   the returned `preparation_command` and the project path, then rerun prepare. `available`
   confirms existence, not extraction quality.
2. List the units with cursor continuation:

   ```bash
   python3 -B tools/translation.py segments --project PROJECT_JSON --limit 10
   ```

   Translate in book order. Give each unit to a fresh segment translator of your own model with the
   [segment-translator skill](../segment-translator/SKILL.md),
   one unit at a time, so earlier renderings exist when the next unit starts.
3. Edit each translated unit:

   ```bash
   python3 -B tools/translation.py edit --project PROJECT_JSON --unit UNIT_ID
   ```

   The editor is a call of your own model that receives the unit's target text and
   `translations/TARGET_LANG/SOUL.md`, and nothing in another language: no source, rule,
   history or tool. The call takes minutes. When it fails, run it once more; a second failure
   goes to the user. `lines_kept_for_marks` needs no action.

   SOUL.md is the editor's whole instruction, written in the target language only. When it is
   missing, write it with this content and no other:
   - the reader is an editor and native writer of the language; the text is the draft of a
     book translated into it;
   - edit each paragraph as a whole until it reads as written in the language: verb tenses and
     their sequence, the links between sentences, word order, idiom;
   - say all that the draft says and nothing more: add, drop and explain nothing;
   - keep each line as one line, in the same order; keep unchanged the headings, `**` marks,
     text in another script, marks such as `[^1]`, `{{…}}` and `_…_`, and each foreign term
     with the parenthetical after it (the term's ending may change with the sentence);
   - return the whole text and nothing else.

   When the user gives a lasting style decision for the target language, add it there as one
   short line in the target language.

   When `edit` reports no editor command, write `editor_command` to `local.json` once, for
   your agent tool: a command list that calls your own model, reads the text on standard
   input and prints the answer, takes `{brief}` as its whole system prompt, and loads no
   tools, instruction files, memory or settings.
4. While the next unit is translated, give the edited unit to a fresh reviewer of your own
   model with the [translation-reviewer skill](../translation-reviewer/SKILL.md), the project
   and the unit; pass no translator reasoning or prior verdicts. A unit with term
   placeholders waits for its terms: do not review it yet.
5. Append the term requests from the translators' and reviewers' reports, one
   `term (source-segment.md:line)` per line, to
   `../punctual-term-translation/results/requested-terms.md`; the terminology area resolves
   it. When approved wording arrives, give each waiting unit to a fresh reviewer, which
   completes its placeholders and reviews it. When the user changes an approved term, give
   the units that hold it to a fresh reviewer with that correction as scope. Do both in book
   order.
6. After the reviews, run the manifest's validator with the unit range as scope
   (`--units 001-010`). Give a unit it rejects, with the message, to a fresh reviewer as
   scope, then run it again. A waiting placeholder is reported last and is no fault of the
   text. Report scope, checks and unresolved passages; do not finalize passages awaiting
   terminology.
