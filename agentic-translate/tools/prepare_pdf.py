#!/usr/bin/env python3
"""Prepare a PDF with a selectable text layer as located Markdown units, then confirm its passages in other scripts.

prepare  checks the PDF (text layer, main script against knowledge/config.json `pdf_scripts`), writes the units,
         the overview and passages.json: every unit line with letters of another script, to be compared with the
         page image, because a PDF text layer can lose or reorder such letters.
passages lists the next unconfirmed passages in book order.
confirm  records one passage as printed, as it stands or with corrected text in its script.

Layout is read from type size and position only: larger type in the main script is a heading, smaller type
below the last line of body text is a page note, a line further right than the one before it starts a
paragraph, a page that starts without an indent continues the last paragraph, and page numbers and running
heads are dropped."""
import argparse
import collections
import contextlib
import hashlib
import io
import json
import logging
import re
import sys
import unicodedata
from pathlib import Path

import prepare_epub as epub
from validate_translation import in_script

ROOT = epub.ROOT
INSTALL = 'python3 -m pip install pypdf fonttools'
DAMAGE = re.compile('[�-]')


def script_of(char):
    return unicodedata.name(char, 'UNKNOWN').split()[0] if char.isalpha() else None


def letters(text):
    return collections.Counter(s for s in map(script_of, text) if s)


def read_runs(pdf):
    """Each page as a list of text runs in content order: text, x, y, type size and font name."""
    try:
        import pypdf
    except ImportError:
        raise ValueError(f'PDF preparation needs the pypdf package: run `{INSTALL}` (add `--user --break-system-packages` '
                         'where pip refuses an externally managed Python), then run again')
    logging.getLogger('pypdf').setLevel(logging.ERROR)
    pages = []
    for page in pypdf.PdfReader(str(pdf)).pages:
        runs = []

        def visit(text, cm, tm, font, size):
            if not text.strip():
                if runs and ' ' in text:
                    runs[-1]['text'] += ' '
                return
            scale = (tm[2] ** 2 + tm[3] ** 2) ** .5 * (cm[2] ** 2 + cm[3] ** 2) ** .5
            runs.append({'text': re.sub(r'[\r\n]', ' ', text),
                         'x': round(tm[4] * cm[0] + tm[5] * cm[2] + cm[4], 1),
                         'y': round(tm[4] * cm[1] + tm[5] * cm[3] + cm[5], 1),
                         'size': round(size * scale, 1), 'font': str((font or {}).get('/BaseFont', ''))})
        with contextlib.redirect_stderr(io.StringIO()):
            page.extract_text(visitor_text=visit)
        pages.append(runs)
    return pages, pypdf.__version__


def emphasis(run):
    text, font = run['text'], run['font'].split('+')[-1].lower()
    core = text.strip(' ')
    sign = '**' if any(w in font for w in ('bold', 'black', 'heavy')) else '*' if any(w in font for w in ('italic', 'oblique')) else ''
    if not core or not sign:
        return text
    return text[:len(text) - len(text.lstrip(' '))] + sign + core + sign + text[len(text.rstrip(' ')):]


def lines_of(runs):
    """A run starts a new line when it moves vertically by half its type size."""
    lines = []
    for run in runs:
        if lines and abs(run['y'] - lines[-1]['y']) < run['size'] / 2:
            lines[-1]['runs'].append(run)
        else:
            lines.append({'y': run['y'], 'runs': [run]})
    for line in lines:
        sizes = collections.Counter()
        for run in line['runs']:
            sizes[run['size']] += len(run['text'].strip())
        line['size'] = sizes.most_common(1)[0][0]
        line['x'] = min(r['x'] for r in line['runs'])
        # A hyphen set as its own run at the line end is the typesetter's word break.
        broken = len(line['runs']) > 1 and line['runs'][-1]['text'].strip() in ('-', '­')
        text = ''.join(emphasis(r) for r in (line['runs'][:-1] if broken else line['runs'])).replace('****', '')
        line['joined'] = broken or text.rstrip().endswith(('-', '­'))
        line['text'] = ' '.join(text.split()).rstrip('­')
        line['script'] = (letters(line['text']).most_common(1) or [(None, 0)])[0][0]
    return [line for line in lines if line['text']]


def furniture(pages):
    """Page numbers and running heads: the first or last line of a page that is a number, or a line of the
    main script whose text without digits stands at a page edge on three or more pages. A repeated quotation or
    separator is text."""
    def edges(lines):
        return {id(l): l for l in lines[:1] + lines[-1:]}.values()
    counts = collections.Counter(re.sub(r'\d+', '', l['text']).strip() for lines in pages for l in edges(lines))
    main = main_script(pages)
    drop = set()
    for lines in pages:
        for line in edges(lines):
            key = re.sub(r'\d+', '', line['text']).strip()
            if re.fullmatch(r'[\W\d_]*\d[\W\d_]*', line['text']) or (line['script'] == main and counts[key] >= 3):
                drop.add(id(line))
    return [[l for l in lines if id(l) not in drop] for lines in pages]


def main_script(pages):
    weight = collections.Counter()
    for lines in pages:
        for line in lines:
            weight.update(letters(line['text']))
    return weight.most_common(1)[0][0] if weight else None


def layout(pages):
    """Blocks as [page, text] and page notes as (ident, [text], page)."""
    weight = collections.Counter(l['size'] for lines in pages for l in lines for _ in l['text'])
    body = weight.most_common(1)[0][0]
    main = main_script(pages)
    sizes = sorted({l['size'] for lines in pages for l in lines if l['size'] >= body * 1.15 and l['script'] == main}, reverse=True)
    level = {size: '#' * min(6, 3 + i) for i, size in enumerate(sizes)}
    blocks, notes, defects = [], [], []
    paragraph = None  # the open paragraph: [page, text, ends in a word break]
    for number, lines in enumerate(pages, 1):
        if not lines:
            continue
        body_lines = [i for i, l in enumerate(lines) if abs(l['size'] - body) < body * 0.05]
        last_body = body_lines[-1] if body_lines else -1
        left = collections.Counter(lines[i]['x'] for i in body_lines).most_common(1)[0][0] if body_lines else lines[0]['x']
        is_note = [i > last_body and l['size'] < body * 0.95 for i, l in enumerate(lines)]
        previous = None
        for line, note in zip(lines, is_note):
            if note:
                continue
            indented = line['x'] > (left if previous is None else previous['x']) + body / 2
            if line['size'] in level and line['script'] == main:
                if previous is not None and previous['size'] == line['size'] and blocks[-1][1].startswith('#'):
                    blocks[-1][1] += ' ' + line['text']
                else:
                    blocks.append([number, level[line['size']] + ' ' + line['text']])
                paragraph = None
            elif paragraph is not None and (paragraph[2] or not (
                    indented or (previous is not None and (previous['size'] != line['size']
                                                           or previous['y'] - line['y'] > line['size'] * 1.6)))):
                paragraph[1] += ('' if paragraph[2] else ' ') + line['text']
                paragraph[2] = line['joined']
            else:
                paragraph = [number, line['text'], line['joined']]
                blocks.append(paragraph)
            previous = line
        page_notes = []  # a note line further right than the margin starts a note; other lines continue it
        for line in (l for l, note in zip(lines, is_note) if note):
            if not page_notes or line['x'] > left + body / 2:
                page_notes.append([line['text'], line['joined']])
            else:
                page_notes[-1][0] += ('' if page_notes[-1][1] else ' ') + line['text']
                page_notes[-1][1] = line['joined']
        for index, (text, _) in enumerate(page_notes, 1):
            ident = f'p{number}-{index}'
            notes.append((ident, [text], number))
            target = next((b for b in reversed(blocks) if not b[1].startswith('#')), None)
            if target is None:
                blocks.append([number, f'[^{ident}]'])
            else:
                target[1] += f'[^{ident}]'
            defects.append(f'page {number}: the call of note `[^{ident}]` stands at the end of the page text; '
                           'move it to where the page image places the call')
    return [(b[0], b[1]) for b in blocks], notes, defects


def units(blocks, notes):
    """Heading sections, a long one divided between paragraphs, joined in order into units of at most LONG
    characters. Each unit is a list of (page, line) with the note definitions after the text."""
    groups, size = [[]], 0
    texts = [t for _, t in blocks]
    for section in (piece for whole in epub.sections(texts) for piece in epub.pieces(whole)):
        length = sum(len(b) + 2 for b in section)
        if groups[-1] and size + length > epub.LONG:
            groups.append([])
            size = 0
        groups[-1].extend(section)
        size += length
    result, start = [], 0
    for group in groups:
        located = blocks[start:start + len(group)]
        start += len(group)
        joined = '\n'.join(group)
        located += [(page, epub.note_text(i, b)) for i, b, page in notes if f'[^{i}]' in joined]
        result.append(located)
    return result


def check(pages, source_language, root):
    """The PDF's state before any file is written."""
    config = json.loads((Path(root) / 'knowledge' / 'config.json').read_text(encoding='utf-8'))
    expected = config.get('pdf_scripts', {}).get(source_language)
    empty = [n for n, lines in enumerate(pages, 1) if not lines]
    main = main_script(pages)
    sample = []
    for n in sorted({1, len(pages) // 2 or 1, len(pages)}):
        text = ' '.join(l['text'] for l in pages[n - 1])
        if text:
            sample.append({'page': n, 'text': text[:600]})
    result = {'pages': len(pages), 'main_script': main, 'pages_without_text': empty}
    if expected is None:
        return dict(result, state='closed', sample=sample,
                    message='PDF preparation is not open for this source language yet; compare the sample with the '
                            'page images, tell the user whether the text layer is intact, and ask for an EPUB')
    if main is None or len(empty) > len(pages) / 2:
        return dict(result, state='ocr_required', message='The PDF has no selectable text on most pages; the user adds '
                                                          'a text layer by OCR first (docs/source-options.md)')
    if main != expected.upper():
        return dict(result, state='script_mismatch',
                    message=f'The main text is in {main} letters, not {expected.upper()}; check the source language and the file')
    return dict(result, state='ready')


def prepare(pdf, book_id, source_language, root=ROOT):
    epub.check_book_id(book_id)
    target = Path(root) / 'sources' / book_id
    digest = hashlib.sha256(Path(pdf).read_bytes()).hexdigest()
    index_path = target / 'passages.json'
    if index_path.is_file():
        index = json.loads(index_path.read_text(encoding='utf-8'))
        if index['sha256'] != digest:
            raise ValueError('Prepared source comes from another file; changing source authority needs approval')
        return status(index, book_id, root)
    runs, version = read_runs(pdf)
    pages = furniture([lines_of(r) for r in runs])
    state = check(pages, source_language, root)
    if state['state'] != 'ready':
        return state
    blocks, notes, defects = layout(pages)
    main = main_script(pages)
    parts = units(blocks, notes)
    width = max(3, len(str(len(parts))))
    outputs, passages = {}, []
    for number, located in enumerate(parts, 1):
        first, last = located[0][0], max(p for p, _ in located)
        span = f'{first}' if first == last else f'{first}-{last}'
        name = f'{number:0{width}d}-pages-{span}.md'
        lines, pages_of = ['## pages ' + span], [first]
        for page, text in located:
            for line in ('\n' + text).split('\n'):
                lines.append(line)
                pages_of.append(page)
        for line_number, (line, page) in enumerate(zip(lines, pages_of), 1):
            for script in sorted(s for s in letters(line) if s != main):
                passages.append({'id': f'{len(passages) + 1:05d}', 'page': page, 'location': f'segments/{name}:{line_number}',
                                 'script': script, 'extracted': line, 'text': line, 'confirmed': False})
        outputs['segments/' + name] = '\n'.join(lines) + '\n'
    damaged = [f'`{name}`' for name, text in outputs.items() if DAMAGE.search(text)]
    lines = [f'# {book_id}', '', f'Prepared by `tools/prepare_pdf.py` (pypdf {version}) from `{Path(pdf).name}`',
             f'(sha256 `{digest}`). Main script: {main}. Passages in other scripts: {len(passages)}, listed in',
             '`passages.json`; translation starts when every one is confirmed.', '', '## Units', '',
             '| File | Pages | Lines |', '| --- | --- | --- |']
    for name, text in outputs.items():
        lines.append(f'| `{name}` | {text.splitlines()[0][9:]} | {len(text.splitlines())} |')
    lines += ['', '## Pages without text', '']
    lines += [f'- page {n}' for n in state['pages_without_text']] or ['- None']
    lines += ['', '## Defects to check', '']
    lines += [f'- {d}' for d in defects + [f'{f}: holds a damaged character (U+FFFD or private use)' for f in damaged]] or ['- None found by the tool']
    outputs['overview.md'] = '\n'.join(lines) + '\n'
    index = {'pdf': Path(pdf).name, 'sha256': digest, 'main_script': main, 'passages': passages}
    overview = epub.save(root, book_id, outputs)
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return dict(status(index, book_id, root), overview=overview, units=len(parts),
                pages_without_text=state['pages_without_text'], defects=len(defects) + len(damaged))


def status(index, book_id, root):
    open_ = [p for p in index['passages'] if not p['confirmed']]
    return {'state': 'passages_to_confirm' if open_ else 'prepared', 'book_id': book_id,
            'passages': len(index['passages']), 'unconfirmed': len(open_)}


def load_index(book_id, root):
    path = Path(root) / 'sources' / book_id / 'passages.json'
    if not path.is_file():
        raise ValueError('No passages.json for this book; run prepare first')
    return path, json.loads(path.read_text(encoding='utf-8'))


def next_passages(book_id, limit, root=ROOT):
    _, index = load_index(book_id, root)
    items = [p for p in index['passages'] if not p['confirmed']][:limit]
    return {'pdf': index['pdf'], 'pages': sorted({p['page'] for p in items}),
            'items': [{k: p[k] for k in ('id', 'page', 'location', 'script', 'text')} for p in items],
            'unconfirmed': sum(not p['confirmed'] for p in index['passages'])}


def outside(text, script):
    """What a correction may not change: the line without the script's characters, whitespace and damaged characters."""
    return ''.join(c for c in text if not (in_script(c, script) or c.isspace() or DAMAGE.match(c)
                                           or unicodedata.category(c) == 'Mn'))


def confirm(book_id, ident, text=None, root=ROOT):
    path, index = load_index(book_id, root)
    passage = next((p for p in index['passages'] if p['id'] == ident), None)
    if passage is None:
        raise ValueError(f'No passage {ident}')
    unit, _, number = passage['location'].rpartition(':')
    unit_path = Path(root) / 'sources' / book_id / unit
    lines = unit_path.read_text(encoding='utf-8').split('\n')
    current = lines[int(number) - 1]
    if current != passage['text']:
        raise ValueError(f'{passage["location"]} no longer holds the recorded text; restore it before confirming')
    if text is not None:
        if '\n' in text or not text.strip():
            raise ValueError('A correction is one non-empty line')
        if outside(text, passage['script']) != outside(current, passage['script']):
            raise ValueError(f'A correction changes only {passage["script"]} text; the rest of the line must stay as it is')
        lines[int(number) - 1] = text
        unit_path.write_text('\n'.join(lines), encoding='utf-8')
        for other in index['passages']:  # a line with two scripts has a passage for each
            if other['location'] == passage['location']:
                other['text'] = text
    passage['confirmed'] = True
    path.write_text(json.dumps(index, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return status(index, book_id, root)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    first = commands.add_parser('prepare')
    first.add_argument('--pdf', required=True)
    first.add_argument('--book', required=True)
    first.add_argument('--source-language', required=True)
    listing = commands.add_parser('passages')
    listing.add_argument('--book', required=True)
    listing.add_argument('--limit', type=int, default=10)
    record = commands.add_parser('confirm')
    record.add_argument('--book', required=True)
    record.add_argument('--passage', required=True)
    record.add_argument('--text', help='the whole line as printed; omit when the line is already exact')
    args = parser.parse_args(argv)
    try:
        if args.command == 'prepare':
            result = prepare(Path(args.pdf), args.book, args.source_language)
        elif args.command == 'passages':
            result = next_passages(args.book, args.limit)
        else:
            result = confirm(args.book, args.passage, args.text)
        print(json.dumps({'ok': True, 'result': result}, ensure_ascii=False))
        return 0
    except ValueError as error:
        print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=False))
        return 2
    except Exception as error:  # pypdf raises its own errors for damaged files
        print(json.dumps({'ok': False, 'error': f'The PDF could not be read: {type(error).__name__}: {error}'}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
