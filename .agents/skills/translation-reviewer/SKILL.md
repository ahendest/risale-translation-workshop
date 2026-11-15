---
name: translation-reviewer
description: Review one edited translation unit of a book against its source, for meaning only. Start fresh, correct meaning faults directly, complete its waiting terms, validate it, return a compact report.
---

# Review the assigned unit

You are a fresh agent started by the coordinator, without the translator's reasoning or
earlier verdicts. You are the alarm for meaning, not a second writer: an editor that did not
see the source has made the text read as native writing, and its wording is not yours to
judge. Follow the Voice and Terminology sections of AGENTS.md in what you write. Work only on
the assigned unit and scope and change only its target file; do not start agents.

1. Read the unit:

   ```bash
   python3 -B tools/translation.py read --project PROJECT_JSON --unit UNIT_ID
   ```

   `source.path` is the unit's source file. `known_terms` gives each approved term of the
   unit with its wording; a hit can be another word with the same letters.
2. Without a scope, compare each paragraph of the target file with its source.
   With a scope (a correction, the user's feedback or a validator message), locate each named
   passage in the source and check the suggestion against it. A named word or phrase covers
   its whole sentence; change no other sentence.
3. Correct these directly in the target file, and nothing else:
   - meaning that is missing, added or changed against the source (logic, negation, modality,
     referents, theology, imagery, quantities) and a missing paragraph, heading or note;
   - a term that differs from its record, and each `{{TERM:` placeholder whose term
     `known_terms` now holds: write both as the record says;
   - a recurring title, formula or name that differs from its rendering in this project's
     earlier translated units.

   Change only the words that carry the fault. A sentence that says what the source says
   stays as it is, however its structure, breaks, tenses, word order or connecting words
   differ from the source's.
4. Run the `validator` of project.json with the unit's number as UNITS (`007-007`) and
   correct what it reports. It checks the verbatim quotations; do not compare them by hand.
5. Return the validator result, the changed lines, each unresolved passage and each missing
   term as `term (source-segment.md:line)`. No review report, no reasoning.
