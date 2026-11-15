# Book translation

The agent that receives a translation request follows the
[translation-coordinator skill](.agents/skills/translation-coordinator/SKILL.md); a fresh agent
follows the skill it is given. Use only the requested project's context. Maintenance requests
do not start translation.

## Voice

Say all that the author says and nothing more, in prose that a native writer of the target
language would write. Meaning, imagery, emphasis and register are the author's; verb tenses,
sentence structure, sentence breaks, discourse markers and idiom are the target language's:
where the source's form and the target language's usage differ, usage wins. This section
does not govern terminology.

## Terminology

Translate every word that the target language can say, with its usual word or, where it has
no single word, a short phrase. This holds for names and attributes of God, honorifics and
formulas too; a word's foreign origin does not make it a term. Report none of them.

Request a concept only when all of these hold; then its unit waits:

- it has no approved record;
- the author uses it as the fixed name of a concept, not as a description;
- the target language cannot say it: its nearest word names a different concept there, or
  only a definition says it.

A doubt is no request: decide and translate. The user decides requested terms in the
terminology area. Existing approvals remain binding. Proposals, historical evidence and
lexical matches do not approve wording. Name God as Allah, not with the target language's
generic word for God. Name a person as the source does, not as another tradition does, and
spell the name with the target language's letters.

Use the approved reading form and note of the record. Inflect the retained term and its
equivalent as the sentence requires; do not keep the original form blindly. At the first use
in the book write `term (equivalent)[^TERM_ID]` and define the exact note in the same unit; at
every later use write the term alone. The translation is made in book order; `read` tells
for each known term whether the unit holds its first use.

A record may lack parts by the user's decision; apply it as stored:

- no reading form: write the translation alone, never the original;
- no translation: keep the original alone, with `[^TERM_ID]` at the first use when it has a footnote;
- no footnote: the first use reads `term (equivalent)`, without a note call;
- only a note: translate by meaning as the note says.

Derived words, plurals and spelling variants of an approved term follow that term: translate
them in harmony with its approved equivalent, without a separate term request. Such a word
kept in its original form is an occurrence of the term only when it begins with the reading
form; otherwise write it alone, without parenthetical or note call.

## Always do

- Preserve accepted text, boundaries, format, names, headings and author notes. Copy
  text in the project's `verbatim_script`, a quotation or a whole treatise, exactly as the
  source prints it; a source written in that script is translated. Do not restore excluded publisher material or
  editorial references.
- Write a book or treatise title kept in its original form in italics, `_Title_`; the
  validator reads it as a name, not as a term use.
- Check source readability/locators while translating. Resolve defects from visible source,
  references and context. Hold only unresolved passages; global blocking requires substantial
  unreadability or uncertain completeness.
- Use bounded retrieval for large technical output.
- Add a user's own decision about a term, such as "translate by meaning" or "keep the
  original", to its request line as `user: DECISION`.

## Ask first

- Change source authority, edition or segmentation.
- Edit accepted text outside scope or settle material ambiguity unresolved by evidence.
- Build publications, unless already requested.

## Never do

- Alter verbatim quotations, invent terminology/footnotes, collect term approval here or
  silently fall back when the shared store fails.
- Bulk-index book text, databases or agent reasoning into technical caches.
- Create routine reports, mandatory segment notes, hooks, dashboards, validation frameworks
  or extra quality agents.

## Checks

```bash
env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p 'test_*.py'
python3 -B tools/knowledge.py --config knowledge/config.json --source-language SOURCE_LANG integrity
```

Run the integrity check for each of `source_languages` in `knowledge/config.json`.

Run affected book validators when their code/inputs change; do not build publications for maintenance.
