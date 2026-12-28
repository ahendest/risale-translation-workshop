# Punctual term translation

## Purpose

For a given term or list of terms, decide with the user how the book writes it, unless the
shared store already holds it
(`agentic-translate/knowledge/SOURCE_LANG.sqlite`, the store of the book's source language). Translate only after a suitable context is
established.

A concept that the target language names with a usual word is translated: record that word
as the equivalent. When it has none, propose a short rendering and a footnote with the original
and its Arabic spelling. Keep the original in the text only when the user wants it.

The original and its translation never stand side by side in the text. A record has one of them:

- equivalent: the text says it; the original stands only in the footnote, when there is one;
- reading form: the text keeps the original alone; its meaning stands only in the footnote;
- a footnote is called at the first use in the book;
- no footnote: no note call;
- a note alone: guidance for the book translator, who translates by meaning.

The source and target languages come from the project manifest of the source location; an
approved record serves only books of its source language.

## Start

Start with [term-translator](.agents/skills/term-translator/SKILL.md).

## Always do

- Run `python3 -B tools/requests.py next`. It prints `new: N` or `resume: N`, then one
  `term (source-segment.md:line)` request per line; work on those lines.
- A request line may end with `user: DECISION`, the user's own treatment of the term; record
  it with route `directed` and confirm its exact wording with the user before approval.
- Record every request: approved wording, or a note alone when it needs no wording. Then run
  `python3 -B tools/requests.py next --finished`; it refuses while runs are open. Stop on
  `new: 0`; otherwise work on the printed lines.

## Ask first

- Obtain explicit human approval of exact new equivalents and footnotes before publication.
  A reviewer choice or permission to change the system is not that approval.
- Ask about missing source identity or meaning only after using the named paragraph and
  necessary surroundings.

## Never do

- Spawn another term-translator. Delegate only research and review.
- Propose an equivalent or footnote of your own to the user; proposals come from researchers.
- Skip review or submit one candidate for a self-created translation.
- Give a researcher or reviewer anything besides its `brief` command: no reasoning, preference,
  research sources or conversation history.
- Fabricate evidence, infer approval from historical records, or silently change approved text.
- Edit a text in `briefs/` without a request.

## Checks

```bash
env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 -B tools/terms.py check
```
