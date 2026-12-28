# 📖 Risale translation workshop

**Translate Islamic books into any language with a team of AI agents, while you keep the last
word on every religious term.** 🌍

It was built for the Risale-i Nur collection. It works for any Turkish or Arabic book you have as
an EPUB file, and for a Turkish book as a PDF whose text can be selected.

You talk to the agent in your own words. It runs the commands, and it asks you only about
meaning and wording. ☕

## 🚀 Start here

**You need:** Git, Python 3.11 or newer, and an AI coding agent that can run commands in a folder.
It works on Linux, macOS and Windows. On Windows, install Git for Windows: it brings the Git Bash
terminal that the agent uses.

**1. Get the workshop** 📦

```bash
git clone https://github.com/ahendest/risale-translation-workshop.git
```

**2. Open your agent in the `risale-translation-workshop` folder and say hello** 👋

It introduces itself as your translation coordinator, asks which language you want, prepares the
folders and the term database, and tells you whether everything is ready. You can also run the
check yourself. This is what a fresh copy prints:

![Output of python3 workshop.py in a fresh copy: no approved terms, two dictionaries, no books yet, and READY on the last line](docs/images/first-run.png)

`READY` on the last line means you can begin. 🎉

**3. Add your book** 📚

Put it in `agentic-translate/Book-original-sources/EPUB/` or `PDF/`. Then tell the agent the book,
its language and the language you want. For example:

> Translate my-book.epub from Turkish into French.

💡 **One conversation is enough.** When a new term comes up, the agent asks you there: translate it
by meaning, keep the original, give your own wording, or have it researched.

## 🧭 How a book moves through the workshop

```mermaid
flowchart LR
    A["📚 Your book"] --> B["✍️ Translator"]
    B --> C["🪄 Editor"]
    C --> D["🔍 Reviewer"]
    D --> E["✅ Finished unit"]
    B -. "new term" .-> F["🔑 Term research"]
    F --> G["🙋 You approve"]
    G -. "exact wording" .-> B
```

The book is translated in order, one unit at a time. Each role has one job:

| Role | What it does |
| --- | --- |
| ✍️ **Translator** | Writes the unit in your language and copies quotations in another script, such as Arabic verses, exactly. |
| 🪄 **Editor** | Sees only the translated text, never the original, and makes it read as if it had been written in your language. |
| 🔍 **Reviewer** | Compares the unit with the original, corrects only meaning, and keeps recurring phrases consistent. |
| 🙋 **You** | Approve the exact wording of every term. Units with a new term wait for you. |

## 🔑 What happens to a religious term?

A good translation does not flatten a religious term into a general word. It also does not
interrupt the reader with foreign words that the language can say. So there are three ways, and
you choose:

| The term | In the text | In the footnote, at the first use only |
| --- | --- | --- |
| 🟢 Your language has a usual word for it | the translation | usually nothing |
| 🟡 Your language has no word for it | a short translation, or the original alone when you prefer it | the original, its Arabic spelling and a short explanation |
| 🔵 A set phrase, such as a prayer, that the reader may want to learn | the translation | the Arabic and how to read it |

An example of the last one:

> … “Praise be to Allah in every state”¹
>
> ¹ اَلْحَمْدُ لِلّٰهِ عَلَى كُلِّ حَالٍ (Elhamdulillahi ala kulli hal)

The reader is not interrupted, and can still learn the prayer. 🤲

You approve a term once. Every later book with the same source and target language reuses it, so
the questions become fewer from book to book. A term approved for a Turkish book is not reused for
an Arabic one.

## 🧩 The two parts

| Part | What it does |
| --- | --- |
| 📘 [agentic-translate](agentic-translate/README.md) | Prepares the EPUB or PDF, translates it unit by unit, has every unit reviewed, and places each term's note at its first use. |
| 🔎 [punctual-term-translation](punctual-term-translation/README.md) | Researches each new term. It proposes the established word or, when there is none, two proposals that an independent agent compares, and waits for your approval. |

The research can also use the *Kavramlar Lugatı* EPUB. If you have it, put it in
`punctual-term-translation/sources/originals/`.

For a PDF, a scan, or a book written entirely in Arabic, read
[Sources: EPUB and PDF](agentic-translate/docs/source-options.md).

## 🔒 What stays on your computer

Your book files, translations, editions and approved terms are never stored in this
repository. The workshop starts with no terms; the ones you approve are your own.

Your AI agent does receive the text it works on. How it treats that text depends on the agent you
use.

## 🛡️ Agents do not change the rules

During translation and term work, the [agent rules](AGENTS.md#harness-protection) tell the agents
to leave the workshop's own instructions, tools and checks alone. To change them, open a new
session and begin with "You are the harness engineer". That agent proposes each change and builds
it after your yes. When a target language really needs a change, an independent reviewer agent
checks it first. These are instructions for agents; they do not stop a person with
write access.

## 📜 Licence

MIT, see [LICENSE](LICENSE). At setup the workshop downloads *Lisān al-ʿArab* (Ibn Manẓūr,
public-domain text) from
[eliyahu-freedman/arabic-lexicon](https://github.com/eliyahu-freedman/arabic-lexicon) into your
copy; it is not part of this repository. What changed: 📘
[translation](agentic-translate/CHANGELOG.md), 🔎 [terms](punctual-term-translation/CHANGELOG.md).
