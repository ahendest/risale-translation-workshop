# Approval, reconsideration and recovery

Read only the section needed for the current operation. Run commands from
punctual-term-translation.

## Input routing

Use `--project PROJECT_JSON` only if ask cannot find the segment's project manifest uniquely. Use
`--term-id TERM_ID`, with a distinct ID, for a second meaning of an existing spelling. A
derived ID that already holds another source form is refused; choose an explicit `--term-id`.

## Approval

`show` returns
`approval_digests`: `default` for the reviewer's choice or the single option, and one per
label. An approve digest covers the whole proposal; the review packet digest covers only
what the reviewer saw. Save the user's words for this term in a file outside the repository.
For the option the reviewer did not choose, pass `--choice LABEL` with that label's digest;
the user's choice is final. For a user-edited footnote, wording or treatment, submit it with
route `directed` first.

```bash
python3 -B tools/terms.py show --run RUN_ID
python3 -B tools/terms.py approve --run RUN_ID --digest DIGEST --user-text-file APPROVAL_FILE --dry-run
python3 -B tools/terms.py approve --run RUN_ID --digest DIGEST --user-text-file APPROVAL_FILE
python3 -B tools/terms.py approved --id TERM_ID
```

Use the real approval message and the current digest. Changed wording needs a new submit, a fresh comparison
when required, and approval of that wording.

Approve refuses a digest or a visible block that differs from the stored proposal. It writes
the term and the approval text in one transaction, deletes the run file and removes the run's
block from the canvas. The dry run writes nothing.

## Unclear meaning

When a researcher reports an unclear meaning, look it up before you ask the user: the paragraph's
section (`context --run RUN_ID --nearby`), the Kavramlar Lugatı EPUB under `sources/originals/`
when it is there, and the dictionaries (from `agentic-translate`; Lisan al-Arab headwords are
Arabic roots):

```bash
python3 -B tools/knowledge.py --config knowledge/config.json --source-language SOURCE_LANG lugat search --query WORD --limit 20
python3 -B tools/knowledge.py --config knowledge/config.json --source-language SOURCE_LANG lugat get --id ID
```

## Removal
Only after the user approves the exact list in the conversation, save their words outside the repository.
Run `python3 -B tools/terms.py remove --id TERM_ID --user-text-file FILE --dry-run`, then without `--dry-run`; a reading form, translation or footnote prevents removal.

## Reconsideration

Only when the user asks to revise an approved term:

```bash
python3 -B tools/terms.py ask --term TERM --at SEGMENT:LINE --reconsider
```

The run follows the normal research, comparison and approval steps. Its approval replaces the
wording.

## Recovery

```bash
python3 -B tools/terms.py list
python3 -B tools/terms.py show --run RUN_ID
python3 -B tools/terms.py canvas --run RUN_ID
python3 -B tools/terms.py check
```

List shows open runs and their status. Canvas rebuilds a run's block. Check verifies the
shared store's structure, not research quality. Discard a run only on explicit user request or when
step 4 of the skill says so.

```bash
python3 -B tools/terms.py discard --run RUN_ID
```
