# Sources: EPUB and PDF

The workshop reads a book from an EPUB file or from a PDF whose text can be selected. Both
become the same located units, and the translation works on those units. This note is for
people choosing or repairing a source. The agents do not read it, and nothing here changes
how the workshop works.

## EPUB

Give the EPUB as it is. Whatever it says is what will be translated, so fix problems in the
EPUB, not later.

## PDF with selectable text

Give the PDF as it is; do not convert it. The workshop first checks it:

- most pages must have selectable text, otherwise it asks for OCR (see below);
- the main text must be in the script of the source language;
- PDF preparation must be open for the source language. It is open for the languages listed
  under `pdf_scripts` in `knowledge/config.json`. For another language, the workshop tells you
  whether the PDF's text layer is intact and asks for an EPUB.

The workshop then reads headings, paragraphs and page notes from type size and position, and
drops page numbers and running heads. A PDF's text layer often damages text in a second
script, such as Arabic quotations: letters come out in the wrong order, or vowel marks are
lost. So the agents compare every line with such text with the printed page and correct it
before translation starts. In a book with many quotations this takes time and agent work.

Pages that hold book text only as a picture are reported; give their text by OCR.

## A scanned book

A scanned book is a set of page images with no text. Add a text layer by OCR (optical
character recognition) first; a tool such as OCRmyPDF writes it into the PDF. Check the
result on a few pages, then give the PDF.

For Arabic passages that OCR reads badly, choose one of these ways:

1. **Use an Arabic-capable OCR model** on the whole page. "Nuqta 0.8B" is one candidate that
   was suggested for this kind of work. Check its output on a few pages against the printed
   book.
2. **Crop each Arabic passage** on your own computer and give the crops to a small model that
   can read images. Have two independent readings made for every passage and compare them;
   where they differ, look at the printed page and decide.

## A book written entirely in Arabic

When the whole source is Arabic, there are no "Arabic quotations" to keep: the Arabic text is
the text to translate. Do not ask for the Arabic to be kept as printed. Technical and religious
terms are handled by the terminology area like any other term: the book prints the approved
translation, or the original when the user keeps it, and a short note can explain it at its first use.

## Before you start a request

- Use one file: the EPUB or PDF you checked. The workshop uses no other edition or web text
  unless you name it.
- Keep your original PDF or scans; they are your evidence when a passage is unclear.
