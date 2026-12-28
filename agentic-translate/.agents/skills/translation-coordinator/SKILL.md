---
name: translation-coordinator
description: Coordinate a book translation. Prepare the source, give each unit to a fresh segment translator, have its draft edited without the source and then reviewed against the source by a fresh reviewer, collect missing terms and validate.
---

# Coordinate the translation

Require the source language, the target language and an existing EPUB or PDF file; ask for
missing fields. The source language must be one of `source_languages` in
`knowledge/config.json`; the target language is free. The supplied file is the only source of
truth; use no other edition unless the user names it. Derive the book ID from the filename.
Without narrower scope, proceed through the book in order, preserving accepted translation.

Run from agentic-translate. Replace uppercase arguments with request values or returned
IDs/paths.

The agent that receives the request coordinates. It runs the commands below, starts fresh
agents and keeps only their short reports; it does not read or translate book text itself.
Every fresh agent starts without inherited history. The whole prompt of a translator or
reviewer is its `brief` command, with the absolute path of agentic-translate; add nothing.
When an agent is refused or stops before its report, start it once more; only a second
refusal goes to the user. The target language must be ready:
`python3 -B ../workshop.py language TARGET_LANG`; otherwise prepare it as
[session-start](../../../../.agents/skills/session-start/SKILL.md) describes.

1. Prepare routes without loading book text:

   ```bash
   python3 -B tools/translation.py prepare --source "SOURCE_FILE" --source-language SOURCE_LANG --target-language TARGET_LANG
   ```

   It creates or reuses `translations/TARGET_LANG/BOOK_ID/project.json`; external originals
   are imported unchanged. For `preparation_required`, start a preparation
   agent of your own model with the
   [prepare-translation-source skill](../prepare-translation-source/SKILL.md),
   the returned `preparation_command` and the project path, then rerun prepare; while it still
   returns `preparation_required` after a PDF report, start a fresh preparation agent to
   continue. Tell the user what blocks a stopped preparation. `available` confirms
   existence, not extraction quality.
2. List the unfinished units, also after an interruption or a compaction:

   ```bash
   python3 -B tools/translation.py segments --project PROJECT_JSON --open
   ```

   `next` is what a unit needs now: `translate`, `edit` (step 3), `review` (step 4) or `terms`
   (step 5). Go by it, never by the existence of a file, and finish started units first. When a
   translated book has no `progress.json`, ask the user which units are finished before you edit
   any, and record those with `mark` as `edited`, then `reviewed`.

   Translate in book order. Give each unit to a fresh **segment-translator** of your own
   model, one unit at a time, so first uses and the reviewer's comparison follow the book:

   ```bash
   cd PATH && python3 -B tools/translation.py brief --role translator --project PROJECT_JSON --unit UNIT_ID
   ```

3. Edit each translated unit:

   ```bash
   python3 -B tools/translation.py edit --project PROJECT_JSON --unit UNIT_ID
   ```

   The editor is a call of your own model that receives the unit's target text and
   `translations/TARGET_LANG/SOUL.md`, and nothing in another language: no source, rule,
   history or tool. It returns only the paragraphs it changed. The call takes minutes. When it fails, run it once more; a second failure
   goes to the user. `lines_kept_as_draft` needs no action.

   When the user gives a lasting style decision for the target language, add it to SOUL.md
   as one short line in the target language.

   When `edit` reports no editor command, write `editor_command` to `local.json` once, for
   your agent tool: a command list that calls your own model, reads the text on standard
   input and prints the answer, takes `{brief}` as its whole system prompt, and loads no
   tools, instruction files, memory or settings.
4. While the next unit is translated, give the edited unit to a fresh
   **translation-reviewer** of your own model: the same command with `--role reviewer`. A unit with term
   placeholders waits for its terms: do not review it yet. Record a review only when the
   reviewer's report says that the check passed:

   ```bash
   python3 -B tools/translation.py mark --project PROJECT_JSON --unit UNIT_ID --stage reviewed
   ```

   Before a reviewed unit is translated anew, mark it `draft`.
5. Append the term requests from the translators' and reviewers' reports, one
   `term (source-segment.md:line)` per line, to
   `../punctual-term-translation/results/requested-terms.md`. Ask the user about the new terms
   in one short message: translate by meaning, keep the original, their own wording, or
   research. Add each decision to its line; a term without one is researched. Then resolve the
   requests in this conversation as [the terminology area](../../../../punctual-term-translation/AGENTS.md)
   describes. When they are resolved, give each waiting unit to a fresh reviewer, which
   completes its placeholders and reviews it. When the user changes an approved term, give
   the units that hold it to a fresh reviewer with `--scope "CORRECTION"`. Do both in book
   order.
6. After the reviews, run the manifest's validator with the unit range as scope
   (`--units 001-010`). Give a unit it rejects to a fresh reviewer with the message as
   `--scope`, then run it again. A waiting placeholder is reported last and is no fault of the
   text. Report scope, checks and unresolved passages; do not finalize passages awaiting
   terminology.
