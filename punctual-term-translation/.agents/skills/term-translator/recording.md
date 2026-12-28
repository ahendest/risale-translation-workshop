# Record a term result

Read this when saving a proposal. Run commands from punctual-term-translation.
Uppercase arguments are values from the current request.

```bash
python3 -B tools/terms.py show --run RUN_ID
python3 -B tools/terms.py submit --run RUN_ID --input /tmp/resolve.json
```

Submit validates the result, saves it in the run file and refreshes the run's block in
`results/results.md`. A new submit replaces the earlier result and clears its review. Keep
temporary payloads outside the repository.

```json
{
  "sense": "Meaning of the term in the located paragraph",
  "route": "compare",
  "reading_form": null,
  "arabic": "Complete Arabic expression, or null when the term has no Arabic origin",
  "note": null,
  "paragraph": "Target-language paragraph with {{TERM}} in place of the equivalent",
  "options": [
    {"label": "A", "translation": "equivalent A", "footnote": "First-use footnote A"},
    {"label": "B", "translation": "equivalent B", "footnote": "First-use footnote B"}
  ]
}
```

Replace every example value. When the user keeps the original, use route `directed` with
`reading_form`, the term in the target language's spelling, and a null `translation`; a record with
both is refused. `note` is optional; extra fields are rejected.
When `arabic` is set, every footnote must contain it exactly. Null `reading_form`,
`translation`, `footnote` or `paragraph` record the forms listed in
[AGENTS.md](../../../AGENTS.md#purpose); use them as the user decides. `paragraph` may be null only with
`directed`. A note guides
translators by context and links a plural or spelling variant to its record; a record may
hold only a note. Give B the same footnote as A when they
share it; `results/results.md` then shows it once. Check the wording against the source paragraph yourself; the tool does not verify meaning or
Arabic completeness.

Use `route: attested` for a word that at least two independent works of the target language use
for the same concept, and `route: directed` for a treatment the user dictates; both have option A alone and
no review. Every self-translated proposal uses `compare`.

For `attested` and `compare`, write the target-language paragraph once, at the top level, with
`{{TERM}}` at each place of the translation; the tool fills in the translation of each option.
Record the reading form and translation in their base form, and build the sentence so that the
base form fits; translators inflect both later as each sentence requires.

The result of submit gives `approval_digests` when the proposal needs no review. The reviewer
records only `A`, `B` or `none`; `none` blocks approval of that term until the user dictates a
wording. On a tool error, correct the cause before retrying.
