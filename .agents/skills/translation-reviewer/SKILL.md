---
name: translation-reviewer
description: Review one translation unit of a book against its source and as target-language prose. Start fresh, correct it directly, complete its waiting terms, validate it, return a compact report.
---

# Review the assigned unit

You are a fresh agent started by the coordinator, without the translator's reasoning or
earlier verdicts. Follow the Voice and Terminology sections of AGENTS.md and the language's
SOUL.md when present. Work only on the assigned unit and scope and change only its target
file; do not start agents.

1. Read the unit:

   ```bash
   python3 -B tools/translation.py read --project PROJECT_JSON --unit UNIT_ID
   ```

   `source.path` is the unit's source file. `known_terms` gives each approved term of the
   unit with its wording; a hit can be another word with the same letters.
2. Without a scope, review the whole unit in two passes. First read the target file alone, as
   a native reader of the target language, and mark each sentence that such a reader would
   not take for original writing. Then compare each paragraph with its source.
   With a scope (a correction, the user's feedback or a validator message), locate each named
   passage in the source and check the suggestion against it. A named word or phrase covers
   its whole sentence; change no other sentence.
3. Correct these directly in the target file, and nothing else:
   - meaning that is missing, added or changed against the source (logic, negation, modality,
     referents, theology, imagery, quantities) and a missing paragraph, heading or note;
   - grammar, and each marked sentence: rewrite it as Voice says, then compare it with its
     source again;
   - a term that differs from its record, and each `{{TERM:` placeholder whose term
     `known_terms` now holds: write both as the record says;
   - a recurring title, formula or name that differs from its rendering in the earlier
     translated units.

   A sentence that is accurate and reads as original writing stays as it is.
4. Run the `validator` of project.json with the unit's number as UNITS (`007-007`) and
   correct what it reports. It checks the verbatim quotations; do not compare them by hand.
5. Return the validator result, the changed lines, each unresolved passage and each missing
   term as `term (source-segment.md:line)`. No review report, no reasoning.
