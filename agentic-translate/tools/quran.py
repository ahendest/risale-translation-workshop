"""Number the Quran verses that a unit keeps in the verbatim script: a note call after the quotation, and a note
with the verse reference.

The reference text is the one named in `knowledge/config.json` under `quran`. Letters are compared without marks,
hamza or long vowels, so that the book's spelling and the reference's spelling of a verse agree. A quotation is
numbered only when its letters occur exactly once in the Quran, start at a word start and end at a word end, and
are not shorter than `min_letters`. A repeated phrase or a formula that the Quran also holds gets no number.
"""
import bisect
import re
from functools import lru_cache
from pathlib import Path

# Letters left out of the comparison: alef forms, hamza forms, long vowels, tatweel and the superscript alef.
SKIPPED = set('اٱأإآءئؤىيوٰـ')
PREFIX = 'quran-'
NOTE_CALL = re.compile(r'\[\^' + PREFIX + r'[0-9_-]+\]')
NOTE_LINE = re.compile(r'(?:^\n)?^\[\^(' + PREFIX + r'[0-9_-]+)\]:[^\n]*\n?', re.M)  # with its blank line
SEPARATORS = '❊٭'
NOTE_DEFINITION = re.compile(r'\[\^[^\]\s]+\]:')


def letters(text):
    """The compared letters of a text: Arabic base letters without the skipped ones; ta marbuta reads as ha."""
    return ''.join('ه' if c == 'ة' else c for c in text if 'ب' <= c <= 'ي' and c not in SKIPPED)


@lru_cache(maxsize=4)
def reference(path):
    """The compared letters of the whole Quran, with each verse's start and the word starts and ends."""
    joined, starts, verses, word_starts, word_ends = [], [], [], set(), set()
    position = 0
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        parts = line.split('|', 2)
        if len(parts) != 3 or not parts[0].isdigit():
            continue
        starts.append(position)
        verses.append((int(parts[0]), int(parts[1])))
        for word in parts[2].split():
            found = letters(word)
            if found:
                word_starts.add(position)
                position += len(found)
                word_ends.add(position)
                joined.append(found)
    return ''.join(joined), starts, verses, word_starts, word_ends


def locate(piece, path, min_letters):
    """The reference of one quotation, such as 2:29, 2:255-256 or 2:286-3:1, or None."""
    text, starts, verses, word_starts, word_ends = reference(str(path))
    wanted = letters(piece)
    if len(wanted) < min_letters:
        return None
    hits = [m.start() for m in re.finditer('(?=' + re.escape(wanted) + ')', text)
            if m.start() in word_starts and m.start() + len(wanted) in word_ends]
    if len(hits) != 1:
        return None
    first = verses[bisect.bisect_right(starts, hits[0]) - 1]
    last = verses[bisect.bisect_right(starts, hits[0] + len(wanted) - 1) - 1]
    if first == last:
        return f'{first[0]}:{first[1]}'
    if first[0] == last[0]:
        return f'{first[0]}:{first[1]}-{last[1]}'
    return f'{first[0]}:{first[1]}-{last[0]}:{last[1]}'


def blocks(line, in_script):
    """Spans of text in the script, from its first to its last character, across spaces, separators and
    punctuation but not across a letter of another script."""
    spans, start, end = [], None, None
    for index, character in enumerate(line):
        if in_script(character):
            start = index if start is None else start
            end = index + 1
        elif character.isalpha() or character.isdigit() or character in '[]*_':
            if start is not None:
                spans.append((start, end))
            start = None
    if start is not None:
        spans.append((start, end))
    return spans


def annotate(text, label, path, min_letters, in_script):
    """The text with one note call after each quotation that holds verses and one note per reference set, in
    order of first call. Headings and note texts get no call. Earlier verse calls and notes are replaced, so the
    result does not depend on them."""
    text = NOTE_CALL.sub('', NOTE_LINE.sub('', text)).rstrip('\n') + '\n'
    notes, out = {}, []
    for line in text.splitlines(keepends=True):
        if line.startswith('#') or NOTE_DEFINITION.match(line):
            out.append(line)
            continue
        parts, position = [], 0
        for start, end in blocks(line, in_script):
            references = []
            for piece in re.split('[' + SEPARATORS + ']', line[start:end]):
                found = locate(piece, path, min_letters)
                if found and found not in references:
                    references.append(found)
            if references:
                identifier = PREFIX + '_'.join(r.replace(':', '-') for r in references)
                notes.setdefault(identifier, label + ' ' + '; '.join(references))
                parts += [line[position:end], f'[^{identifier}]']
                position = end
        out.append(''.join(parts) + line[position:])
    result = ''.join(out)
    for identifier, body in notes.items():
        result += f'\n[^{identifier}]: {body}\n'
    return result, notes


def expected_note(identifier, label):
    """The note text that a verse note ID stands for in a language."""
    forms = {2: '{}:{}', 3: '{}:{}-{}', 4: '{}:{}-{}:{}'}
    return label + ' ' + '; '.join(forms[len(r.split('-'))].format(*r.split('-'))
                                   for r in identifier[len(PREFIX):].split('_'))
