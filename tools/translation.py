#!/usr/bin/env python3
"""Bounded project preparation, source units, terminology requests, verbatim restoration and the source-blind edit."""
import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

import knowledge
import validate_translation

ROOT = Path(__file__).resolve().parents[1]
# The user's own, untracked settings: `editor_command`, the model call that `edit` runs.
LOCAL = 'local.json'
EDIT_TIMEOUT = 1800


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local(value):
    path = (ROOT / value).resolve()
    require(path.is_relative_to(ROOT), 'Path must stay inside the repository')
    return path


def relative(path):
    return path.resolve().relative_to(ROOT).as_posix()


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def slug(value):
    text = unicodedata.normalize('NFKD', value.replace('ı', 'i'))
    text = text.encode('ascii', 'ignore').decode().lower()
    result = re.sub(r'[^a-z0-9]+', '-', text).strip('-')
    require(result, 'Cannot derive a book ID from the filename; supply --book')
    return result


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project(value):
    path = local(value)
    require(path.name == 'project.json' and path.is_file() and path.is_relative_to(ROOT / 'translations'), 'Unknown project')
    data = load(path)
    require(data.get('source_language') and data.get('target_language') and data.get('prepared_source'), 'Incomplete project routes')
    return path, data


def units(data):
    """Each prepared segment file is one unit, in name order."""
    if not local(data['prepared_source']).is_dir():
        return []
    return [{'id': path.stem, 'path': relative(path), 'lines': len(path.read_text(encoding='utf-8').splitlines())}
            for path in knowledge.unit_files(dict(data, prepared_source=str(local(data['prepared_source']))))]


def prepare(source, source_language, target_language, book=None):
    for language in (source_language, target_language):
        require(re.fullmatch(r'[a-z]{2,3}(?:-[a-z0-9]+)*', language), 'Use language codes such as tr, ro, fr or ur')
    allowed = load(ROOT / 'knowledge' / 'config.json').get('source_languages')
    if allowed is not None:
        require(source_language in allowed, f'Supported source languages: {sorted(allowed)}')
    source = (ROOT / source).resolve()
    require(source.is_file(), 'The book path must identify an existing file')
    require(source.suffix.lower() == '.epub', 'The source must be an EPUB file')
    book_id = slug(book or source.stem)
    import_from = None
    if not source.is_relative_to(ROOT):
        destination = local(Path('Book-original-sources/imported') / source.name)
        require(not destination.exists() or fingerprint(source) == fingerprint(destination), 'Imported filename already contains a different source')
        import_from = source
        source = destination.resolve()
    path = local(Path('translations') / target_language / book_id / 'project.json')
    is_new = not path.exists()
    if is_new:
        # Reuse shared preparation only when another manifest binds it to this source.
        prepared = local(Path('sources') / book_id / 'segments')
        if prepared.exists() and any(prepared.iterdir()):
            bound = []
            for manifest in (ROOT / 'translations').glob('*/*/project.json'):
                other = load(manifest)
                if other.get('prepared_source') and local(other['prepared_source']) == prepared:
                    bound.extend(local(s['path']) for s in other.get('sources', []) if s.get('role') == 'primary')
            require(bound and all(p == source for p in bound), 'Shared source ID collision; supply a distinct --book')
        data = {'id': target_language + '-' + path.parent.name, 'source_language': source_language,
                'target_language': target_language,
                'sources': [{'path': relative(source), 'role': 'primary'}],
                'prepared_source': 'sources/' + book_id + '/segments',
                'translation': relative(path.parent / 'translation')}
        data['knowledge'] = 'knowledge/config.json'
        data['validator'] = ['python3', '-B', 'tools/validate_translation.py', '--project', relative(path), '--units', 'UNITS']
    else:
        path, data = project(relative(path))
        require(data.get('source_language') == source_language, 'Source language mismatch')
        require(any(local(item['path']) == source for item in data.get('sources', []) if item.get('role') == 'primary'), 'Requested source differs from project authority; resolve it before preparation')
    if import_from is not None and not source.exists():
        source.parent.mkdir(parents=True, exist_ok=True)
        with import_from.open('rb') as incoming, source.open('xb') as destination:
            shutil.copyfileobj(incoming, destination)
    if is_new:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        local(data['prepared_source']).mkdir(parents=True, exist_ok=True)
    rows = units(data)
    command = ['python3', '-B', 'tools/prepare_epub.py', '--epub', relative(source),
               '--book', Path(data['prepared_source']).parent.name]
    return {'state': 'available' if rows else 'preparation_required', 'project': relative(path),
            'source': relative(source), 'prepared_source': data['prepared_source'],
            'translation': data.get('translation'), 'unit_count': len(rows),
            'preparation_command': None if rows else command}


def term_request(project_path, term, location):
    _, data = project(project_path)
    require(data.get('knowledge'), 'No terminology route for this project')
    filename, separator, number = location.rpartition(':')
    require(separator and number.isdecimal(), 'Use a source-segment.md:line location')
    path = local(filename)
    prepared = local(data['prepared_source'])
    require(path.is_file() and (path == prepared or path.is_relative_to(prepared)), 'Term location is outside the prepared source')
    lines = path.read_text(encoding='utf-8').splitlines()
    line = int(number)
    require(1 <= line <= len(lines) and lines[line - 1].strip(), 'Location must identify a nonempty source line')
    start, end = line - 1, line
    while start > 0 and lines[start - 1].strip() and not lines[start - 1].startswith('#'):
        start -= 1
    while end < len(lines) and lines[end].strip() and not lines[end].startswith('#'):
        end += 1
    require(term.strip(), 'Term must not be empty')
    store = knowledge.Knowledge(local(data['knowledge']), data['source_language'])
    require(re.search(knowledge.stem_pattern(term, store.prefixes(data['source_language'])),
                      knowledge.fold('\n'.join(lines[start:end]))),
            'Term is absent from the located paragraph')
    found = store.find(term, data['target_language'], data['source_language'])
    request_text = term + ' (' + relative(path) + ':' + str(line) + ')'
    if not found:
        return {'state': 'request', 'text': request_text}
    exact = [r for r in found if r['match_type'] == 'exact']
    if exact:
        return {'state': 'approved', 'records': exact}
    # A prefix match is not proof of the same concept: the translator decides by the paragraph.
    return {'state': 'candidates', 'records': found, 'text': request_text}


def used_before(data, number, terms):
    """The retained terms that the translated units before this one already hold, as the validator reads them."""
    used = set()
    if not data.get('translation'):
        return used
    folder = local(data['translation'])
    for path in sorted(folder.glob(f"*.{data['target_language']}.md")) if folder.is_dir() else []:
        if knowledge.UNIT.match(path.name) and knowledge.unit_number(path) < number:
            text = validate_translation.PLACEHOLDER_RE.sub('', path.read_text(encoding='utf-8'))
            for start, end, _, _ in reversed(list(validate_translation.note_blocks(text, terms))):
                text = text[:start] + text[end:]
            used.update(identifier for _, _, identifier in validate_translation.retained_occurrences(text, terms))
    return used


def known_terms(data, unit_path):
    """The first occurrence in one unit of each approved term, in any inflection, with its approved wording and
    without a whole glossary. `first_use` tells whether the unit holds the first use that the validator demands:
    a retained term with an equivalent or a footnote that no earlier translated unit holds; the footnote is
    given only then."""
    require(data.get('knowledge'), 'No terminology route for this project')
    number = knowledge.unit_number(unit_path)
    found = {}
    manifest = dict(data, prepared_source=str(local(data['prepared_source'])))
    store = knowledge.Knowledge(local(data['knowledge']), data['source_language'])
    for hit in store.scan(manifest, f'{number}-{number}'):
        found.setdefault(hit['id'], {k: hit[k] for k in ('id', 'term', 'text', 'line')})
    if found:
        records = {r['id']: r for r in store.terms_list(data['target_language'], data['source_language'])}
        used = used_before(data, number, knowledge.load_project_terms(data, ROOT))
        for identifier, hit in found.items():
            record = records[identifier]
            first = bool(record['reading_form'] and (record['translation'] or record['footnote'])) and identifier not in used
            hit.update(reading_form=record['reading_form'], translation=record['translation'], note=record['note'],
                       first_use=first, footnote=record['footnote'] if first else None)
    return sorted(found.values(), key=lambda hit: (hit['line'], hit['id']))


def script_words(text, script):
    """Spans of unbroken characters of the script."""
    spans, start = [], None
    for index, character in enumerate(text):
        if validate_translation.in_script(character, script):
            start = index if start is None else start
        elif start is not None:
            spans.append((start, index))
            start = None
    if start is not None:
        spans.append((start, len(text)))
    return spans


def restore_verbatim(data, unit_path):
    """Give each word of the verbatim script in the unit's target file the source's exact characters when both
    are the same text in Unicode: a copy can change the order of combining marks. Other differences stay for
    the validator to report."""
    script = (data.get('verbatim_script') or '').upper()
    require(script, 'This project keeps no script verbatim')
    source = local(unit_path)
    target = local(data['translation']) / f"{source.stem}.{data['target_language']}.md"
    require(target.is_file(), 'The unit has no translation file')
    text = source.read_text(encoding='utf-8')
    exact = {}
    for start, end in script_words(text, script):
        exact.setdefault(unicodedata.normalize('NFD', text[start:end]), set()).add(text[start:end])
    text = target.read_text(encoding='utf-8')
    parts, position, restored = [], 0, 0
    for start, end in script_words(text, script):
        forms = exact.get(unicodedata.normalize('NFD', text[start:end]), ())
        # Two source spellings of one word give no single answer; leave the word to the validator.
        if len(forms) == 1 and text[start:end] not in forms:
            parts += [text[position:start], *forms]
            position = end
            restored += 1
    if restored:
        target.write_text(''.join(parts) + text[position:], encoding='utf-8')
    return {'target': relative(target), 'restored_words': restored}


def protected_marks(line, terms, script):
    """What an edit must keep in a line: note calls, waiting placeholders, kept titles, emphasis marks, text in
    the verbatim script, and each retained term with the form of its first use. Inflection is free."""
    v = validate_translation
    plain = v.PLACEHOLDER_RE.sub(lambda match: ' ' * len(match.group()), line)
    retained = []
    for _, end, identifier in v.retained_occurrences(plain, terms):
        parenthetical = v.PARENTHETICAL_RE.match(plain, end)
        after = parenthetical.end() if parenthetical else end
        retained.append((identifier, bool(parenthetical), plain.startswith('[^', after)))
    return (sorted(v.NOTE_ID_RE.findall(line)), bool(re.match(r'\s*\[\^[^\]\n]+\]:', line)),
            sorted(v.PLACEHOLDER_RE.findall(line)), sorted(v.TITLE_RE.findall(line)), line.count('**'),
            sorted(v.script_runs(line, script)) if script else [], sorted(retained))


def edit(project_path, unit_id):
    """Have the unit's target text edited by a model call that receives the target language and nothing else.

    The call is the user's `editor_command` in local.json. Its instruction is the language's SOUL.md, put in
    place of `{brief}`; its input is the unit's target lines, without the notes of approved terms and without
    the lines that the source also holds (locators, quotations kept as printed); it runs in an empty folder.
    Its output must hold the same lines in the same order. A heading, and a line whose protected marks
    changed, keeps its draft form."""
    path, data = project(project_path)
    row = next((row for row in units(data) if row['id'] == unit_id), None)
    require(row, 'Unknown source unit')
    target = local(data['translation']) / f"{unit_id}.{data['target_language']}.md"
    require(target.is_file(), 'The unit has no translation file')
    brief = path.parent.parent / 'SOUL.md'
    instruction = brief.read_text(encoding='utf-8').strip() if brief.is_file() else ''
    require(instruction, f'No editor brief: write {relative(brief)} in the target language only')
    settings = ROOT / LOCAL
    command = load(settings).get('editor_command') if settings.is_file() else None
    require(isinstance(command, list) and command and all(isinstance(part, str) for part in command),
            f'No editor command: set editor_command in {LOCAL}')
    terms = knowledge.load_project_terms(data, ROOT)
    script = (data.get('verbatim_script') or '').upper()
    text = target.read_text(encoding='utf-8')
    lines = text.splitlines(keepends=True)
    starts, offset = [], 0
    for line in lines:
        starts.append(offset)
        offset += len(line)
    notes = [(start, end) for start, end, _, _ in validate_translation.note_blocks(text, terms)]
    in_source = {line.strip() for line in local(row['path']).read_text(encoding='utf-8').splitlines()}
    sent = [index for index, line in enumerate(lines)
            if line.strip() and line.strip() not in in_source
            and not any(start <= starts[index] < end for start, end in notes)]
    result = {'target': relative(target), 'lines_sent': len(sent), 'lines_changed': 0, 'lines_kept_for_marks': []}
    if not sent:
        return result
    command = [shutil.which(command[0]) or command[0]] + [part.replace('{brief}', instruction) for part in command[1:]]
    with tempfile.TemporaryDirectory() as empty:
        try:
            done = subprocess.run(command, input='\n\n'.join(lines[index].strip() for index in sent) + '\n',
                                  capture_output=True, encoding='utf-8', cwd=empty, timeout=EDIT_TIMEOUT)
        except subprocess.TimeoutExpired:
            raise ValueError('Editor command gave no answer in time; the unit is unchanged')
    require(done.returncode == 0, 'Editor command failed; the unit is unchanged: ' + (done.stderr or done.stdout)[-300:])
    answer = [line.strip() for line in done.stdout.splitlines() if line.strip()]
    require(len(answer) == len(sent), f'Editor returned {len(answer)} lines for {len(sent)}; the unit is unchanged')
    for index, new in zip(sent, answer):
        old = lines[index]
        body = old.strip()
        if new == body or body.startswith('#'):
            continue
        if protected_marks(new, terms, script) != protected_marks(body, terms, script):
            result['lines_kept_for_marks'].append(index + 1)
            continue
        lines[index] = old.replace(body, new, 1)
        result['lines_changed'] += 1
    if result['lines_changed']:
        target.write_text(''.join(lines), encoding='utf-8')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare')
    p.add_argument('--source', required=True)
    p.add_argument('--source-language', required=True)
    p.add_argument('--target-language', required=True)
    p.add_argument('--book')
    p = commands.add_parser('segments')
    p.add_argument('--project', required=True)
    p.add_argument('--cursor', type=int, default=0)
    p.add_argument('--limit', type=int, default=10)
    for name in ('read', 'verbatim', 'edit'):
        p = commands.add_parser(name)
        p.add_argument('--project', required=True)
        p.add_argument('--unit', required=True)
    p = commands.add_parser('term-request')
    p.add_argument('--project', required=True)
    p.add_argument('--term', required=True)
    p.add_argument('--at', required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'prepare':
            result = prepare(args.source, args.source_language, args.target_language, args.book)
        elif args.command == 'edit':
            result = edit(args.project, args.unit)
        elif args.command in ('segments', 'read', 'verbatim'):
            _, data = project(args.project)
            rows = units(data)
            if args.command == 'segments':
                require(args.cursor >= 0 and 1 <= args.limit <= 20, 'Use nonnegative cursor and limit 1–20')
                stop = args.cursor + args.limit
                result = {'items': rows[args.cursor:stop], 'total': len(rows), 'next_cursor': stop if stop < len(rows) else None}
            else:
                row = next((row for row in rows if row['id'] == args.unit), None)
                require(row, 'Unknown source unit')
                # The source file itself is the text: it is read once, with its line numbers.
                result = ({'source': row, 'known_terms': known_terms(data, row['path'])} if args.command == 'read'
                          else restore_verbatim(data, row['path']))
        else:
            result = term_request(args.project, args.term, args.at)
        print(json.dumps({'ok': True, 'result': result}, ensure_ascii=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError, sqlite3.Error, knowledge.KnowledgeError) as error:
        print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
