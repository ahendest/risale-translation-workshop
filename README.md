# 📘 Agentic translate

This is the book translation part of the Risale translation workshop. It translates Islamic
books from an EPUB or PDF file into another language. AI agents do the translation and review it; you
keep control of the religious and technical terms.

## 📚 What you supply

- **The book as an EPUB file or a PDF whose text can be selected.** It is the only source of
  the translation. For a PDF or a scan, read [Sources: EPUB and PDF](docs/source-options.md).
- **The source language and the target language**, as short codes. The book must be in
  Turkish (`tr`) or Arabic (`ar`). It can be translated into any language, for example `ro`
  (Romanian), `fr` (French) or `ur` (Urdu).

## 🚀 How to start

Open an agent in the workshop folder, say hello and tell it the book, its language and the
language you want, in your own words. The agent prepares the book, divides it into units in book order and translates them one by
one. An editor that sees only the translated text, never the original, then makes each unit
read as written in your language, and an independent agent compares it with the original and
corrects only meaning. Quotations that the book keeps in another script, for example Arabic
verses, are copied exactly as printed.

## 🔑 What you approve

Some words must not be flattened into a general word: the name of a ritual prayer is not just
"prayer". When the translation meets such a term for the first time, it asks the terminology
part of the workshop,
[punctual-term-translation](https://github.com/ahendest/punctual-term-translation). There you
read the established word, or two proposals when there is none, and approve the exact wording.
A term that is translated in the text can also have a footnote with the original, for example a
prayer that the reader may want to learn. Approved wording is
reused in every book with the same source and target language. Units that wait for a term are
finished after your approval.

## 📂 Where the results appear

- `sources/<book>/overview.md`: what was prepared from the source and anything to check.
- `translations/<language>/<book>/translation/`: the translated units. A Quran verse that the
  book quotes gets a footnote with its sura and verse number.
- `translations/<language>/SOUL.md`: the editor's instruction, written in your language. You
  can correct it; your lasting style decisions are added to it.
- `knowledge/<source language>.jsonl`, for example `ar.jsonl`: your approved terms for books of
  that language, readable as text. Your terms stay on your computer; the workshop starts with
  none.

Books and translations stay on your computer; they are not part of this repository. Building a
printed edition from a translation is a later feature.

## 🔗 More

- [AGENTS.md](AGENTS.md): the agents' instructions, commands and checks.
- [Knowledge overview](knowledge/overview.md): how approved terms are stored and rebuilt.
- [CHANGELOG.md](CHANGELOG.md) and [LICENSE](LICENSE) (MIT).
