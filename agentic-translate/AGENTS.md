# Book translation

The agent that receives a translation request follows the
[translation-coordinator skill](.agents/skills/translation-coordinator/SKILL.md). Use only the requested project's context. Maintenance requests
do not start translation.

## Briefs

`briefs/` holds the master texts of the agents that work on the text: translator, reviewer,
their shared term rules, and editor (SOUL). A command prints each agent's whole task, and it reads
no other instruction: the translator's from the master, the others' from the version in the
target language, `translations/TARGET_LANG/`. Change a rule of the text only in its master, then renew each language with the
[session-start](../.agents/skills/session-start/SKILL.md) steps. The user decides requested
terms in the terminology area; proposals and lexical matches approve no wording.

## Always do

- Preserve accepted text, boundaries, format, names, headings and author notes. Do not restore
  excluded publisher material or editorial references.
- Hold only unresolved passages; global blocking requires substantial unreadability or
  uncertain completeness.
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
