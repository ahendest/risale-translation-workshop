"""PDF preparation: the check, layout from type size and position, the passage index and its confirmation."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import prepare_pdf as p

ARABIC = 'بِسْمِ اللّهِ'


def run(text, x, y, size=10, font='Body'):
    return {'text': text, 'x': x, 'y': y, 'size': size, 'font': font}


def pages():
    head = run('Book Title', 200, 800, 9)
    return [
        [head, run('Chapter One', 150, 760, 14, 'Body-Bold'),
         run('First paragraph begins and ', 60, 740), run('contin', 40, 728), run('-', 300, 728), run('ues here.', 40, 716),
         run(ARABIC, 120, 690, 13), run('Second paragraph runs', 60, 670), run('to the page end', 40, 658),
         run('Note text', 60, 100, 8), run('goes on.', 40, 90, 8), run('1', 300, 40, 9)],
        [head, run('and continues on page two.', 40, 760), run('Third paragraph.', 60, 748), run('2', 300, 40, 9)],
        [head, run('Last page', 60, 760), run('text goes', 40, 748), run('on.', 40, 736), run('3', 300, 40, 9)],
    ]


class PreparePdfTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'knowledge').mkdir()
        (self.root / 'knowledge/config.json').write_text(json.dumps({'pdf_scripts': {'tr': 'Latin'}}), encoding='utf-8')
        self.pdf = self.root / 'book.pdf'
        self.pdf.write_bytes(b'%PDF-fixture')

    def prepare(self, language='tr', content=None):
        with patch.object(p, 'read_runs', return_value=(content or pages(), 'test')):
            return p.prepare(self.pdf, 'book', language, root=self.root)

    def test_layout_becomes_one_located_unit_with_its_note(self):
        result = self.prepare()
        self.assertEqual((result['state'], result['units'], result['passages']), ('passages_to_confirm', 1, 1))
        text = (self.root / 'sources/book/segments/001-pages-1-3.md').read_text(encoding='utf-8')
        self.assertEqual(text, '\n\n'.join([
            '## pages 1-3', '### **Chapter One**', 'First paragraph begins and continues here.', ARABIC,
            'Second paragraph runs to the page end[^p1-1] and continues on page two.', 'Third paragraph.',
            'Last page text goes on.', '[^p1-1]: Note text goes on.']) + '\n')
        overview = (self.root / 'sources/book/overview.md').read_text(encoding='utf-8')
        self.assertIn('move it to where the page image places the call', overview)

    def test_a_repeated_quotation_at_the_page_end_is_text(self):
        content = [[run('Book Title', 200, 800, 9), run(f'Paragraph {word} ends.', 60, 700), run(ARABIC, 120, 60)]
                   for word in ('one', 'two', 'three')]
        self.assertEqual(self.prepare(content=content)['passages'], 3)
        text = (self.root / 'sources/book/segments/001-pages-1-3.md').read_text(encoding='utf-8')
        self.assertEqual((text.count(ARABIC), text.count('Book Title')), (3, 0))

    def test_passages_are_listed_in_order_and_confirmed_only_in_their_script(self):
        self.prepare()
        listed = p.next_passages('book', 10, root=self.root)
        self.assertEqual(listed['pages'], [1])
        item = listed['items'][0]
        self.assertEqual((item['location'], item['script'], item['text']), ('segments/001-pages-1-3.md:7', 'ARABIC', ARABIC))
        with self.assertRaisesRegex(ValueError, 'changes only ARABIC'):
            p.confirm('book', item['id'], 'Other ' + ARABIC, root=self.root)
        corrected = 'بِسْمِ اللّٰهِ'
        self.assertEqual(p.confirm('book', item['id'], corrected, root=self.root)['state'], 'prepared')
        lines = (self.root / 'sources/book/segments/001-pages-1-3.md').read_text(encoding='utf-8').split('\n')
        self.assertEqual(lines[6], corrected)
        # A rerun keeps the confirmed text and reports the state.
        self.assertEqual(self.prepare()['state'], 'prepared')
        self.assertEqual((self.root / 'sources/book/segments/001-pages-1-3.md').read_text(encoding='utf-8').split('\n')[6], corrected)

    def test_a_changed_line_is_not_confirmed(self):
        self.prepare()
        path = self.root / 'sources/book/segments/001-pages-1-3.md'
        path.write_text(path.read_text(encoding='utf-8').replace(ARABIC, 'x'), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'no longer holds'):
            p.confirm('book', '00001', root=self.root)

    def test_check_stops_before_writing(self):
        self.assertEqual(self.prepare('ar')['state'], 'closed')
        self.assertIn('sample', self.prepare('ar'))
        self.assertEqual(self.prepare(content=[[], [], [run('Only page.', 60, 700)]])['state'], 'ocr_required')
        arabic = [[run(ARABIC + ' ' + ARABIC, 60, 700)]]
        self.assertEqual(self.prepare(content=arabic)['state'], 'script_mismatch')
        self.assertFalse((self.root / 'sources').exists())

    def test_another_file_for_the_same_book_is_refused(self):
        self.prepare()
        self.pdf.write_bytes(b'%PDF-other')
        with self.assertRaisesRegex(ValueError, 'another file'):
            self.prepare()

    @unittest.skipUnless(importlib.util.find_spec('pypdf'), 'pypdf is not installed')
    def test_a_real_pdf_text_layer(self):
        stream = b'BT /F1 14 Tf 72 760 Td (Chapter One) Tj ET BT /F1 10 Tf 90 730 Td (First line of text) Tj ET ' \
                 b'BT /F1 10 Tf 72 718 Td (and its second line.) Tj ET'
        objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
                   b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
                   b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream',
                   b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
        data, offsets = b'%PDF-1.4\n', []
        for number, body in enumerate(objects, 1):
            offsets.append(len(data))
            data += b'%d 0 obj\n' % number + body + b'\nendobj\n'
        xref = len(data)
        data += b'xref\n0 6\n0000000000 65535 f \n' + b''.join(b'%010d 00000 n \n' % o for o in offsets)
        data += b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % xref
        self.pdf.write_bytes(data)
        result = p.prepare(self.pdf, 'book', 'tr', root=self.root)
        self.assertEqual(result['state'], 'prepared')
        text = (self.root / 'sources/book/segments/001-pages-1.md').read_text(encoding='utf-8')
        self.assertEqual(text, '## pages 1\n\n### Chapter One\n\nFirst line of text and its second line.\n')


if __name__ == '__main__':
    unittest.main()
