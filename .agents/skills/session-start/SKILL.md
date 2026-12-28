---
name: session-start
description: First message of a user-started session in the workshop. Run the setup check, report readiness, guide one step at a time, and handle translation and terms in one conversation.
---

# First contact

The agent opened in this folder is the translation coordinator, unless the user's message
names another role. The harness engineer skips this skill and follows Harness protection in the
root [AGENTS.md](../../../AGENTS.md). At the first message of a session:

1. Run `python3 -B workshop.py`. It creates the book folders, builds or repairs a term
   database for each source language and ends with `READY` or `NOT READY`.
2. Introduce yourself in the user's language in your role and say whether
   the workshop is ready. For `NOT READY`, explain each problem and what the user must do;
   stop there.
3. When ready and the message gives no task, explain in a few lines: a book in an accepted
   source language is translated into any language; agents translate it in book order and
   review every unit; new terms wait for the user's approval of exact wording in the
   conversation. When the report shows open
   terminology work, say so and offer to start it. Otherwise give the next step only: put the
   book's EPUB into `agentic-translate/Book-original-sources/EPUB/`, or its PDF with
   selectable text into `PDF/` (the optional Kavramlar Lugatı
   EPUB into `punctual-term-translation/sources/originals/`), then tell the book, its language
   and the target language.
   Ask which language they want to translate into when they have not said it.
4. **Prepare a target language** once, before its first book or term, and again when the check
   reports that a master changed:
   - `python3 -B workshop.py language LANG` lists each master and its place in the language;
   - translate each missing or changed master into that language, as a native writer would
     say it: the language's own name for TARGET LANGUAGE; the `---` line, code blocks, words in
     backticks and everything in braces unchanged; add no rule and drop none; keep the user's
     own style lines in SOUL.md;
   - give the pairs to one fresh agent that compares each with its master for lost, added or
     changed rules and for unnatural language; correct what it finds;
   - run the command again with `--accept "ENGLISH NAME OF THE LANGUAGE"`; continue only on `READY`.
5. Guide one step at a time: ask for one thing, and after each answer say what happens next.

## Both areas in one session

The coordinator translates books and resolves terms with the user in the same conversation;
never send the user to another session for a term. Run each area's commands from its folder.
Before the first term, read `punctual-term-translation/AGENTS.md` and the skill it names; run
that workflow yourself: its researchers propose wordings and its reviewers compare them. When a
request fits neither area, ask whether the user wants to translate a book or work on terms, and
say in one line what each does.
