---
name: term-translator
description: Resolve the requested terms of Islamic books with the user. Give each term to a fresh researcher, have self-made translations compared independently, and record the user's approval.
---

# Resolve the requested terms

You are the agent addressed by the user. You coordinate and record; you do not research, so
no research accumulates in this conversation. Speak plainly and directly. Run commands from
punctual-term-translation.

1. Open a run for each request `term (segment:line)`:

   ```bash
   python3 -B tools/terms.py ask --term TERM --at SEGMENT:LINE
   ```

   `created` returns the run ID and the paragraph. `open` names a run already in progress:
   compare its source and meaning with the request, then continue it. `approved` returns the
   existing record: give it to the user unchanged. `candidates` returns approved terms whose
   original is only a word prefix of the request or a part of a compound request; decide by the
   paragraph: for a derived or inflected word of a candidate, ask again with
   `--term-id CANDIDATE_ID`; for another concept, ask again with `--new`.
2. **Wording the user has already decided** (`user: DECISION`, or their own words in the
   conversation; a yes to wording you suggested is not a decision): no agent and no research.
   Submit it with route `directed` ([recording.md](recording.md)) and go to approval. For a word
   derived from an approved term, ask the user for the wording first. For "translate by meaning"
   without wording, submit a note alone that contains no equivalent. When the user wants a
   footnote but gives no words for it, take the term through step 3 and offer the researcher's
   footnote with the user's treatment; when it has none, ask the user for the words or record none.
3. **Every other term:** start one fresh **term-researcher** per run, up to three at a time.
   Give terms that must stay distinct from each other to one researcher together, with
   `--run` repeated. Its whole prompt is this command, with the absolute path of
   punctual-term-translation; add nothing, not even these instructions:

   ```bash
   cd PATH && python3 -B tools/terms.py brief --role researcher --run RUN_ID
   ```

4. `attested` needs no comparison; when the researcher's answer names fewer than two independent
   works, discard the run ([operations.md](operations.md)), ask again and start one fresh
   researcher for the new run, once. When all researchers have reported, start one fresh
   **term-reviewer** of your own model for all `compare` runs, up to 5; start another only for
   more. Its whole prompt is the same command with `--role reviewer`. If the environment
   refuses an agent, retry once, then report the refusal to the user.
5. Show the user each equivalent and footnote unchanged, with the reviewer's choice where
   there is one, and point to `results/results.md`. For `none`, say that both alternatives are
   inadequate and stop only that term. Do not overrule a choice or restart it automatically.
   Changed wording is a new submit; a changed comparison needs a fresh review.

`brief` prints the agent's whole task in the target language from
`agentic-translate/translations/TARGET_LANG/`. When the language is not ready, prepare it as
[session-start](../../../../.agents/skills/session-start/SKILL.md) describes.

The user approves in the conversation: an option, a mix of one option's equivalent and the
other's footnote, or their own wording. Write each approval as
[operations.md](operations.md) describes; runs remain unapproved until then. Read
operations.md also for reconsideration, an unclear meaning or recovery.
