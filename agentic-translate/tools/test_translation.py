"""Exercise project routing and read-only source/terminology access in disposable projects."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import knowledge
import translation as t


class TranslationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=knowledge.ROOT / 'knowledge', prefix='.test-translation-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        patched = patch.object(t, 'ROOT', self.root)
        patched.start()
        self.addCleanup(patched.stop)
        self.source = self.save('Book-original-sources/book.epub', b'PK-fixture')
        self.segment = self.save('sources/book/segments/001-one.md', '## text/one.xhtml\nNamaz ve saadet-i ebediye.\n')
        self.manifest = self.save('translations/ro/book/project.json', {
            'id': 'ro-book', 'source_language': 'tr', 'target_language': 'ro',
            'sources': [{'path': t.relative(self.source), 'role': 'primary'}],
            'prepared_source': 'sources/book/segments',
            'translation': 'translations/ro/book/translation', 'knowledge': 'knowledge/config.json'})
        config = self.save('knowledge/config.json', {'engine': 'sqlite', 'path': str(self.root / 'knowledge/store.sqlite')})
        self.store = knowledge.Knowledge(config)
        self.store.init()

    def save(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(value, bytes):
            path.write_bytes(value)
        else:
            path.write_text(json.dumps(value, ensure_ascii=False) if isinstance(value, dict) else value, encoding='utf-8')
        return path

    def cli(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            result = t.main(list(args))
        return result, json.loads(output.getvalue())

    def prepare(self, **kwargs):
        return t.prepare(t.relative(self.source), 'tr', 'ro', **kwargs)

    def term(self, **changes):
        record = {'id': 'namaz', 'language': 'ro', 'source_language': 'tr', 'source_form': 'namaz', 'reading_form': 'namaz', 'translation': 'rugăciune rituală',
                  'arabic': 'صَلَاة', 'footnote': 'Exact Romanian note\nwith Unicode: ăîșț and صَلَاة.',
                  'sense': 'Islamic ritual prayer', 'note': None, 'approval': 'Exact fixture wording',
                  'approved_at': '2026-10-24'}
        record.update(changes)
        with self.store.write() as connection:
            self.store.put_term(connection, record)
        return record

    def test_existing_preparation_returns_metadata_without_mutation(self):
        before = {p: t.fingerprint(p) for p in (self.manifest, self.source, self.segment)}
        result = self.prepare()
        self.assertEqual(result['state'], 'available')
        self.assertEqual(result['unit_count'], 1)
        self.assertNotIn('Namaz', json.dumps(result))
        self.assertEqual(before, {p: t.fingerprint(p) for p in before})

    def test_only_configured_source_languages(self):
        self.save('knowledge/config.json', {'engine': 'sqlite', 'path': str(self.root / 'knowledge/store.sqlite'), 'source_languages': ['ar', 'tr']})
        with self.assertRaisesRegex(ValueError, r"Supported source languages: \['ar', 'tr'\]"):
            t.prepare(t.relative(self.source), 'de', 'ro')

    def test_new_project_derives_identity_and_reports_missing_extraction(self):
        source = self.save('Book-original-sources/İkinci Kitap.epub', b'PK-other')
        result = t.prepare(t.relative(source), 'tr', 'ro')
        self.assertEqual(result['project'], 'translations/ro/ikinci-kitap/project.json')
        self.assertEqual(result['state'], 'preparation_required')
        data = t.load(self.root / result['project'])
        self.assertEqual(data['knowledge'], 'knowledge/config.json')
        self.assertTrue((self.root / data['prepared_source']).is_dir())
        self.assertEqual(result['preparation_command'], ['python3', '-B', 'tools/prepare_epub.py', '--epub',
                                                         'Book-original-sources/İkinci Kitap.epub', '--book', 'ikinci-kitap'])

    def test_source_authority_and_language_mismatch_are_rejected(self):
        before = t.fingerprint(self.manifest)
        source = self.save('other/book.epub', b'PK-other')
        with self.assertRaisesRegex(ValueError, 'source differs'):
            t.prepare(t.relative(source), 'tr', 'ro')
        with self.assertRaisesRegex(ValueError, 'Source language mismatch'):
            t.prepare(t.relative(self.source), 'ar', 'ro')
        self.assertEqual(t.fingerprint(self.manifest), before)

    def test_shared_source_collision_does_not_create_project(self):
        source = self.save('different/book.epub', b'PK-other-edition')
        with self.assertRaisesRegex(ValueError, 'collision'):
            t.prepare(t.relative(source), 'tr', 'fr')
        self.assertFalse((self.root / 'translations/fr/book/project.json').exists())

    def test_external_import_preserves_bytes_and_rejects_conflicting_name(self):
        with tempfile.TemporaryDirectory() as external:
            source = Path(external) / 'external.epub'
            source.write_bytes(b'PK-external')
            result = t.prepare(str(source), 'tr', 'ro')
            imported = self.root / result['source']
            self.assertEqual(imported.read_bytes(), source.read_bytes())
            t.prepare(str(source), 'tr', 'ro')
            source.write_bytes(b'PK-changed')
            with self.assertRaisesRegex(ValueError, 'different source'):
                t.prepare(str(source), 'tr', 'ro')
            self.assertEqual(imported.read_bytes(), b'PK-external')

    def test_only_epub_and_pdf_sources_are_accepted(self):
        source = self.save('Book-original-sources/book.docx', b'PK-fixture')
        with self.assertRaisesRegex(ValueError, 'EPUB or PDF'):
            t.prepare(t.relative(source), 'tr', 'ro')

    def test_pdf_units_wait_until_every_passage_is_confirmed(self):
        source = self.save('Book-original-sources/Kitap.pdf', b'%PDF-fixture')
        result = t.prepare(t.relative(source), 'tr', 'ro')
        self.assertEqual(result['preparation_command'], ['python3', '-B', 'tools/prepare_pdf.py', 'prepare', '--pdf',
                                                         'Book-original-sources/Kitap.pdf', '--book', 'kitap',
                                                         '--source-language', 'tr'])
        self.save('sources/kitap/segments/001-pages-1.md', '## pages 1\n\nText.\n')
        index = {'passages': [{'id': '00001', 'confirmed': False}]}
        self.save('sources/kitap/passages.json', index)
        self.assertEqual(t.prepare(t.relative(source), 'tr', 'ro')['state'], 'preparation_required')
        index['passages'][0]['confirmed'] = True
        self.save('sources/kitap/passages.json', index)
        self.assertEqual(t.prepare(t.relative(source), 'tr', 'ro')['state'], 'available')

    def test_units_follow_file_names_and_read_one_unit(self):
        self.save('sources/book/segments/002-two.md', '## text/two.xhtml\nSecond paragraph.\n')
        code, output = self.cli('segments', '--project', t.relative(self.manifest), '--limit', '1')
        self.assertEqual(code, 0)
        self.assertEqual(output['result']['next_cursor'], 1)
        self.assertEqual(output['result']['items'][0]['id'], '001-one')
        self.assertNotIn('Namaz', json.dumps(output))
        _, second = self.cli('segments', '--project', t.relative(self.manifest), '--cursor', '1')
        unit = second['result']['items'][0]
        self.assertEqual(unit, {'id': '002-two', 'path': 'sources/book/segments/002-two.md', 'lines': 2, 'next': 'translate'})
        _, read = self.cli('read', '--project', t.relative(self.manifest), '--unit', unit['id'])
        # read names the source file and its terms; the text is read from the file, once.
        unit.pop('next')
        self.assertEqual(read['result'], {'source': unit, 'known_terms': []})

    def test_verbatim_restores_the_source_order_of_combining_marks_only(self):
        manifest = dict(t.load(self.manifest), verbatim_script='Arabic')
        self.save('translations/ro/book/project.json', manifest)
        shadda_first, fatha_first = 'اِنَّ', 'اِنَّ'
        self.assertNotEqual(shadda_first, fatha_first)
        self.save('sources/book/segments/001-one.md', f'## text/one.xhtml\n{shadda_first} الله ve metin.\n')
        target = self.save('translations/ro/book/translation/001-one.ro.md', f'## text/one.xhtml\n{fatha_first} اللة și text.\n')
        code, output = self.cli('verbatim', '--project', t.relative(self.manifest), '--unit', '001-one')
        self.assertEqual((code, output['result']['restored_words']), (0, 1))
        # The reordered word is the source's again; the word with another letter is left for the validator.
        self.assertEqual(target.read_text(encoding='utf-8'), f'## text/one.xhtml\n{shadda_first} اللة și text.\n')
        self.assertEqual(self.cli('verbatim', '--project', t.relative(self.manifest), '--unit', '001-one')[1]['result']['restored_words'], 0)

    def test_verses_number_source_and_translation_with_each_language_label(self):
        verse = 'حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ'
        self.save('knowledge/quran.txt', f'3|173|{verse}\n3|174|فَٱنقَلَبُوا۟ بِنِعْمَةٍ\n')
        config = dict(t.load(self.root / 'knowledge/config.json'), quran={
            'text': 'knowledge/quran.txt', 'script': 'Arabic', 'min_letters': 10, 'label': {'tr': 'Kur’an', 'ro': 'Coran'}})
        self.save('knowledge/config.json', config)
        self.assertEqual(self.cli('verses', '--project', t.relative(self.manifest))[0], 2)  # no verbatim script
        self.save('translations/ro/book/project.json', dict(t.load(self.manifest), verbatim_script='Arabic'))
        source = self.save('sources/book/segments/001-one.md', f'## text/one.xhtml\nAyet: {verse}\n')
        target = self.save('translations/ro/book/translation/001-one.ro.md', f'## text/one.xhtml\nVersetul: {verse}\n')
        code, output = self.cli('verses', '--project', t.relative(self.manifest))
        self.assertEqual((code, output['result']), (0, {'source_units': 1, 'translated_units': 1, 'notes': 1}))
        self.assertEqual(source.read_text(encoding='utf-8'),
                         f'## text/one.xhtml\nAyet: {verse}[^quran-3-173]\n\n[^quran-3-173]: Kur’an 3:173\n')
        self.assertEqual(target.read_text(encoding='utf-8'),
                         f'## text/one.xhtml\nVersetul: {verse}[^quran-3-173]\n\n[^quran-3-173]: Coran 3:173\n')
        self.assertEqual(self.cli('verses', '--project', t.relative(self.manifest))[1]['result']['source_units'], 0)

    def test_bad_locations_and_empty_terms_do_not_emit_requests(self):
        for term, at in [('namaz', 'other.md:2'), ('namaz', t.relative(self.segment) + ':99'),
                         ('maz', t.relative(self.segment) + ':2'), ('', t.relative(self.segment) + ':2')]:
            with self.assertRaises(ValueError):
                t.term_request(t.relative(self.manifest), term, at)

    def test_missing_term_request_has_exact_pointer_and_no_sqlite_write(self):
        before = t.fingerprint(self.store.db)
        result = t.term_request(t.relative(self.manifest), 'namaz', t.relative(self.segment) + ':2')
        self.assertEqual(result, {'state': 'request', 'text': 'namaz (sources/book/segments/001-one.md:2)'})
        self.assertEqual(t.fingerprint(self.store.db), before)

    def test_approved_reuse_preserves_whole_note(self):
        record = self.term()
        before = t.fingerprint(self.store.db)
        result = t.term_request(t.relative(self.manifest), 'Namaz', t.relative(self.segment) + ':2')
        self.assertEqual(result['state'], 'approved')
        approved = result['records'][0]
        self.assertEqual(approved['footnote'], record['footnote'])
        self.assertEqual(approved['language'], 'ro')
        self.assertEqual(t.fingerprint(self.store.db), before)

    def test_prefix_match_is_a_candidate_not_an_approval(self):
        self.segment.write_text('## text/one.xhtml\nHak ve hakikat.\n', encoding='utf-8')
        self.term(id='hak', source_form='hak', reading_form='hak')
        at = t.relative(self.segment) + ':2'
        self.assertEqual(t.term_request(t.relative(self.manifest), 'hak', at)['state'], 'approved')
        result = t.term_request(t.relative(self.manifest), 'hakikat', at)
        self.assertEqual((result['state'], [r['id'] for r in result['records']], result['text']),
                         ('candidates', ['hak'], 'hakikat (sources/book/segments/001-one.md:2)'))

    def test_other_language_terms_are_invisible_to_this_project(self):
        self.term(id='namaz-fr', language='fr', translation='prière', footnote='Note française.')
        result = t.term_request(t.relative(self.manifest), 'namaz', t.relative(self.segment) + ':2')
        self.assertEqual(result, {'state': 'request', 'text': 'namaz (sources/book/segments/001-one.md:2)'})
        french = self.save('translations/fr/book/project.json', dict(t.load(self.manifest), id='fr-book', target_language='fr',
                                                                     translation='translations/fr/book/translation'))
        result = t.term_request(t.relative(french), 'namaz', t.relative(self.segment) + ':2')
        self.assertEqual(result['state'], 'approved')
        self.assertEqual(result['records'][0]['id'], 'namaz-fr')
        code, read = self.cli('read', '--project', t.relative(french), '--unit', '001-one')
        self.assertEqual([row['id'] for row in read['result']['known_terms']], ['namaz-fr'])

    def test_cli_rejects_unbounded_listing(self):
        code, result = self.cli('segments', '--project', t.relative(self.manifest), '--limit', '21')
        self.assertEqual(code, 2)
        self.assertFalse(result['ok'])

    def test_read_flags_existing_terms_without_research_or_complete_glossary(self):
        self.term()
        self.term(id='unrelated', source_form='unrelated', sense='Not in the source')
        self.segment.write_text('## text/one.xhtml\nNamaz ve namaz.\n', encoding='utf-8')
        before = t.fingerprint(self.store.db)
        code, result = self.cli('read', '--project', t.relative(self.manifest), '--unit', '001-one')
        self.assertEqual(code, 0)
        record = self.term()
        wording = {'id': 'namaz', 'term': 'namaz', 'text': 'Namaz', 'line': 2, 'reading_form': 'namaz',
                   'translation': None, 'note': None}
        self.assertEqual(result['result']['known_terms'], [dict(wording, first_use=True, footnote=record['footnote'])])
        self.assertEqual(t.fingerprint(self.store.db), before)
        # An earlier translated unit that holds the term: this unit writes a later use and needs no footnote.
        self.save('sources/book/segments/002-two.md', '## text/two.xhtml\nNamaz.\n')
        self.save('translations/ro/book/translation/001-one.ro.md',
                  f"## text/one.xhtml\nNamazul[^namaz].\n\n[^namaz]: {record['footnote']}\n".replace('\nwith', '\n    with'))
        _, later = self.cli('read', '--project', t.relative(self.manifest), '--unit', '002-two')
        self.assertEqual(later['result']['known_terms'], [dict(wording, text='Namaz', first_use=False, footnote=None)])
        # While no earlier unit holds the term, the first use stays open.
        self.save('translations/ro/book/translation/001-one.ro.md', '## text/one.xhtml\nText.\n')
        _, again = self.cli('read', '--project', t.relative(self.manifest), '--unit', '002-two')
        self.assertTrue(again['result']['known_terms'][0]['first_use'])
        # A retained term without a footnote has no first use, as in the validator.
        self.term(footnote=None)
        _, bare = self.cli('read', '--project', t.relative(self.manifest), '--unit', '002-two')
        self.assertFalse(bare['result']['known_terms'][0]['first_use'])
        # A translated term with a footnote: its first use stays open until an earlier unit calls the note.
        self.term(reading_form=None, footnote='Nota.')
        _, open_use = self.cli('read', '--project', t.relative(self.manifest), '--unit', '002-two')
        self.assertEqual((open_use['result']['known_terms'][0]['first_use'], open_use['result']['known_terms'][0]['footnote']), (True, 'Nota.'))
        self.save('translations/ro/book/translation/001-one.ro.md', '## text/one.xhtml\nRugăciunea rituală[^namaz].\n\n[^namaz]: Nota.\n')
        _, closed = self.cli('read', '--project', t.relative(self.manifest), '--unit', '002-two')
        self.assertEqual((closed['result']['known_terms'][0]['first_use'], closed['result']['known_terms'][0]['footnote']), (False, None))
        # A project without a translation route still reads its units.
        manifest = json.loads(self.manifest.read_text(encoding='utf-8'))
        del manifest['translation']
        self.save('translations/ro/book/project.json', manifest)
        code, routed = self.cli('read', '--project', t.relative(self.manifest), '--unit', '002-two')
        self.assertEqual((code, routed['ok']), (0, True))

    def test_brief_is_the_whole_task_of_one_role(self):
        self.term()
        manifest = json.loads(self.manifest.read_text(encoding='utf-8'))
        manifest['validator'] = ['python3', 'check.py', '--units', 'UNITS']
        self.save('translations/ro/book/project.json', manifest)
        project = t.relative(self.manifest)
        with self.assertRaisesRegex(ValueError, 'prepare this target language'):
            t.brief(project, '001-one', 'translator')
        for name in ('TRANSLATOR', 'REVIEWER', 'TERMS'):
            self.save(f'briefs/{name}.md', (knowledge.ROOT / f'briefs/{name}.md').read_text(encoding='utf-8'))
        for name in ('REVIEWER', 'TERMS'):
            self.save(f'translations/ro/{name}.md', 'Own version.\n' + (knowledge.ROOT / f'briefs/{name}.md').read_text(encoding='utf-8'))
        self.save('translations/ro/briefs.json', {'language': 'Romanian'})
        text = t.brief(project, '001-one', 'translator')
        for part in ('## Terms', '"reading_form": "namaz"', '"first_use": true', '--units 001-001',
                     'sources/book/segments/001-one.md:LINE', '{{TERM:original form}}'):
            self.assertIn(part, text)
        self.assertNotIn('null', text)
        # The translator works from the master with the language's name, the reviewer from the language's own version.
        self.assertIn('native writer of Romanian', text)
        self.assertNotIn('TARGET LANGUAGE', text)
        self.assertNotIn('Own version.', text)
        with self.assertRaisesRegex(ValueError, 'no translation file'):
            t.brief(project, '001-one', 'reviewer')
        self.save('translations/ro/book/translation/001-one.ro.md', 'Text.\n')
        review = t.brief(project, '001-one', 'reviewer', 'Fix {source} in line 2')
        self.assertIn('Fix {source} in line 2', review)
        self.assertEqual(review.count('Own version.'), 2)
        with self.assertRaisesRegex(ValueError, 'Only a review'):
            t.brief(project, '001-one', 'translator', 'scope')

    def test_read_does_not_silently_skip_unavailable_terminology_store(self):
        self.store.db.unlink()
        code, result = self.cli('read', '--project', t.relative(self.manifest), '--unit', '001-one')
        self.assertEqual(code, 2)
        self.assertFalse(result['ok'])

    def test_failed_authority_check_does_not_import_an_external_file(self):
        with tempfile.TemporaryDirectory() as external:
            source = Path(external) / 'book.epub'
            source.write_bytes(b'PK-other-edition')
            with self.assertRaisesRegex(ValueError, 'source differs'):
                t.prepare(str(source), 'tr', 'ro')
            self.assertFalse((self.root / 'Book-original-sources/imported').exists())

    def test_corrupt_store_is_a_structured_error_without_source_output(self):
        self.store.db.write_bytes(b'not a SQLite database')
        code, result = self.cli('read', '--project', t.relative(self.manifest), '--unit', '001-one')
        self.assertEqual(code, 2)
        self.assertFalse(result['ok'])
        self.assertNotIn('Namaz', json.dumps(result))


    # A stand-in for the editor's model call: it records what it received, then prints its edit.
    EDITOR = ("import json, os, sys\n"
              "sys.stdin.reconfigure(encoding='utf-8'); sys.stdout.reconfigure(encoding='utf-8')\n"
              "text = sys.stdin.read()\n"
              "json.dump({'brief': sys.argv[1], 'text': text, 'folder': os.listdir('.')}, open(sys.argv[2], 'w', encoding='utf-8'))\n")

    def edit_unit(self, answer):
        """A translated unit with a locator, a heading, two paragraphs, an author note and a term note."""
        self.term(footnote='Approved note.')
        self.save('translations/ro/book/project.json', dict(t.load(self.manifest), verbatim_script='Arabic'))
        self.save('sources/book/segments/001-one.md',
                  '## text/one.xhtml\n\n### Source heading\n\nSource one الله.\n\nSource two.[^1]\n\n[^1]: Source note.\n')
        self.seen = self.root / 'seen.json'
        self.save('local.json', {'editor_command': [sys.executable, '-c', self.EDITOR + answer, '{brief}', str(self.seen)]})
        self.save('translations/ro/SOUL.md', 'Brief in the target language.\n')
        return self.save('translations/ro/book/translation/001-one.ro.md',
                         '## text/one.xhtml\n\n### Draft heading\n\nDraft one الله, namaz[^namaz].\n\n'
                         '**Draft** two.[^1]\n\n[^1]: Draft note.\n\n    Draft continued.\n\n[^namaz]: Approved note.\n')

    def test_edit_gives_the_editor_only_the_brief_and_the_target_text(self):
        target = self.edit_unit("print(text.replace('Draft', 'Edited'))")
        code, output = self.cli('edit', '--project', t.relative(self.manifest), '--unit', '001-one')
        self.assertEqual((code, output['result']), (0, {'target': 'translations/ro/book/translation/001-one.ro.md',
                                                        'lines_sent': 5, 'lines_changed': 4, 'lines_kept_as_draft': []}))
        seen = json.loads(self.seen.read_text(encoding='utf-8'))
        # The instruction is the language's SOUL.md; the call runs in an empty folder.
        self.assertEqual((seen['brief'], seen['folder']), ('Brief in the target language.', []))
        # Neither the locator that the source also holds nor the approved term's note is sent.
        self.assertEqual(seen['text'], '¶1 ### Draft heading\n\n¶2 Draft one الله, namaz[^namaz].\n\n'
                                       '¶3 **Draft** two.[^1]\n\n¶4 [^1]: Draft note.\n\n¶5 Draft continued.\n')
        # The heading keeps its draft form; a continued note line keeps its indent.
        self.assertEqual(target.read_text(encoding='utf-8'),
                         '## text/one.xhtml\n\n### Draft heading\n\nEdited one الله, namaz[^namaz].\n\n'
                         '**Edited** two.[^1]\n\n[^1]: Edited note.\n\n    Edited continued.\n\n[^namaz]: Approved note.\n')

    def test_edit_keeps_the_draft_of_a_line_whose_protected_marks_changed(self):
        target = self.edit_unit("print(text.replace('Draft', 'Edited').replace('.[^1]', '.').replace('الله', 'الل'))")
        result = t.edit(t.relative(self.manifest), '001-one')
        self.assertEqual((result['lines_changed'], result['lines_kept_as_draft']), (2, [5, 7]))
        text = target.read_text(encoding='utf-8')
        self.assertIn('Draft one الله, namaz[^namaz].\n', text)
        self.assertIn('**Draft** two.[^1]\n', text)
        self.assertIn('[^1]: Edited note.\n', text)
        terms = knowledge.load_project_terms(t.load(self.manifest), self.root)
        marks = lambda line: t.protected_marks(line, terms, 'ARABIC')
        # A retained term may be inflected; its note call, emphasis and note definition may not change.
        self.assertEqual(marks('A namaz[^namaz] b.'), marks('B, namazul[^namaz].'))
        for changed in ('A namaz (x)[^namaz] b.', 'A namaz b.', 'A b.', 'A **namaz**[^namaz] b.', '[^namaz]: A namaz b.'):
            self.assertNotEqual(marks('A namaz[^namaz] b.'), marks(changed), changed)

    def test_edit_takes_the_returned_lines_and_keeps_the_others(self):
        target = self.edit_unit("print('¶5 New end.\\n\\n¶4 [^1]: Broken\\nover lines.')")
        result = t.edit(t.relative(self.manifest), '001-one')
        self.assertEqual((result['lines_changed'], result['lines_kept_as_draft']), (1, [9]))
        text = target.read_text(encoding='utf-8')
        for line in ('**Draft** two.[^1]\n', '[^1]: Draft note.\n', '    New end.\n'):
            self.assertIn(line, text)
        self.edit_unit("print('¶0')")
        self.assertEqual(t.edit(t.relative(self.manifest), '001-one')['lines_changed'], 0)

    def test_edit_leaves_the_unit_unchanged_when_the_answer_or_the_call_fails(self):
        target = self.edit_unit("print('')")
        before = t.fingerprint(target)
        for answer, error in (('', 'returned nothing'), ('Draft', 'without a line number'), ('¶6 x', 'line number 6'),
                              ('¶2 x\\n¶2 y', 'line number 2'), ('¶0\\n¶2 x', 'line number 0')):
            self.edit_unit(f"print('{answer}')")
            code, output = self.cli('edit', '--project', t.relative(self.manifest), '--unit', '001-one')
            self.assertEqual(code, 2)
            self.assertIn(error, output['error'])
        self.edit_unit("sys.exit('refused')")
        with self.assertRaisesRegex(ValueError, 'Editor command failed'):
            t.edit(t.relative(self.manifest), '001-one')
        self.assertEqual(t.fingerprint(target), before)

    def test_progress_names_the_next_step_of_each_unit(self):
        project = t.relative(self.manifest)
        step = lambda *more: [item['next'] for item in self.cli('segments', '--project', project, *more)[1]['result']['items']]
        mark = lambda stage: self.cli('mark', '--project', project, '--unit', '001-one', '--stage', stage)
        self.assertEqual(step(), ['translate'])
        self.assertIn('no translation file', mark('edited')[1]['error'])
        target = self.edit_unit("print('¶0')")
        self.assertEqual(step(), ['edit'])
        self.assertIn('not been edited', mark('reviewed')[1]['error'])
        # A failed call finishes no stage.
        self.edit_unit("sys.exit('refused')")
        self.assertEqual(self.cli('edit', '--project', project, '--unit', '001-one')[0], 2)
        self.assertEqual(step(), ['edit'])
        self.edit_unit("print('¶0')")
        t.edit(project, '001-one')
        self.assertEqual(step(), ['review'])
        finished = target.read_text(encoding='utf-8')
        target.write_text(finished + '\n{{TERM:audit}}\n', encoding='utf-8')
        self.assertEqual(step(), ['terms'])
        self.assertIn('waits for terms', mark('reviewed')[1]['error'])
        target.write_text(finished, encoding='utf-8')
        self.assertEqual(mark('reviewed')[1]['result'], {'id': '001-one', 'next': 'done'})
        self.assertEqual((step(), step('--open')), (['done'], []))
        # Reviewed text does not go back to the editor; a new draft does. A corrected text stays reviewed.
        with self.assertRaisesRegex(ValueError, 'already reviewed'):
            t.edit(project, '001-one')
        target.write_text(finished.replace('two', 'three'), encoding='utf-8')
        self.assertEqual(step(), ['done'])
        self.assertEqual(mark('draft')[1]['result']['next'], 'edit')
        target.unlink()
        self.assertEqual(step(), ['translate'])

    def test_edit_needs_the_brief_and_the_command(self):
        self.edit_unit("print(text)")
        (self.root / 'translations/ro/SOUL.md').write_text(' \n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'No editor brief: write translations/ro/SOUL.md'):
            t.edit(t.relative(self.manifest), '001-one')
        self.save('translations/ro/SOUL.md', 'Brief.\n')
        (self.root / 'local.json').unlink()
        with self.assertRaisesRegex(ValueError, 'No editor command'):
            t.edit(t.relative(self.manifest), '001-one')
        self.assertFalse(self.seen.exists())



if __name__ == '__main__':
    unittest.main()
