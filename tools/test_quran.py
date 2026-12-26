"""Exercise verse location and verse notes against a small reference text."""
import tempfile
import unittest
from pathlib import Path

import quran
import validate_translation

REFERENCE = """1|1|بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ
1|2|ٱلْحَمْدُ لِلَّهِ رَبِّ ٱلْعَـٰلَمِينَ
2|29|هُوَ ٱلَّذِى خَلَقَ لَكُم مَّا فِى ٱلْأَرْضِ جَمِيعًا ثُمَّ ٱسْتَوَىٰٓ إِلَى ٱلسَّمَآءِ فَسَوَّىٰهُنَّ سَبْعَ سَمَـٰوَٰتٍ ۚ وَهُوَ بِكُلِّ شَىْءٍ عَلِيمٌ
3|173|ٱلَّذِينَ قَالَ لَهُمُ ٱلنَّاسُ إِنَّ ٱلنَّاسَ قَدْ جَمَعُوا۟ لَكُمْ فَٱخْشَوْهُمْ فَزَادَهُمْ إِيمَـٰنًا وَقَالُوا۟ حَسْبُنَا ٱللَّهُ وَنِعْمَ ٱلْوَكِيلُ
16|98|فَإِذَا قَرَأْتَ ٱلْقُرْءَانَ فَٱسْتَعِذْ بِٱللَّهِ مِنَ ٱلشَّيْطَـٰنِ ٱلرَّجِيمِ
27|30|إِنَّهُۥ مِن سُلَيْمَـٰنَ وَإِنَّهُۥ بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ
27|31|أَلَّا تَعْلُوا۟ عَلَىَّ وَأْتُونِى مُسْلِمِينَ
37|182|وَٱلْحَمْدُ لِلَّهِ رَبِّ ٱلْعَـٰلَمِينَ
"""
ARABIC = lambda character: validate_translation.in_script(character, 'ARABIC')


class QuranTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'quran.txt'
        self.path.write_text('# header\n' + REFERENCE, encoding='utf-8')

    def locate(self, piece):
        return quran.locate(piece, self.path, 10)

    def test_book_spelling_matches_reference_spelling(self):
        self.assertEqual(self.locate('حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ'), '3:173')
        self.assertEqual(self.locate('ثُمَّ اسْتَوٰى اِلَى السَّمَاۤءِ فَسَوّٰيهُنَّ سَبْعَ سَمٰوَاتٍ'), '2:29')

    def test_span_over_verses_names_both(self):
        self.assertEqual(self.locate('الرَّحْمٰنِ الرَّحِيمِ اَلْحَمْدُ لِلّٰهِ'), '1:1-2')
        self.assertEqual(self.locate('ٱلْوَكِيلُ فَإِذَا قَرَأْتَ ٱلْقُرْءَانَ'), '3:173-16:98')

    def test_repeated_short_or_partial_pieces_get_no_number(self):
        self.assertIsNone(self.locate('بِسْمِ اللّٰهِ الرَّحْمٰنِ الرَّحِيمِ'))  # 1:1 and 27:30
        self.assertIsNone(self.locate('حَسْبُنَا اللّٰهُ'))  # shorter than the minimum
        self.assertIsNone(self.locate('اَعُوذُ بِاللّٰهِ مِنَ الشَّيْطَانِ الرَّجِيمِ'))  # not at a word start
        self.assertIsNone(self.locate('سُبْحَانَ اللّٰهِ وَ بِحَمْدِهِ سُبْحَانَ اللّٰهِ'))

    def test_annotate_numbers_each_quotation_once_and_is_stable(self):
        text = ('Ayet: حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ ❊ ثُمَّ اسْتَوٰى اِلَى السَّمَاۤءِ فَسَوّٰيهُنَّ dedi.\n'
                '## حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ\n'
                '[^1]: حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ\n'
                '[^1](*)حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ âyeti\n'
                'Dua: اَعُوذُ بِاللّٰهِ مِنَ الشَّيْطَانِ الرَّجِيمِ\n')
        first, notes = quran.annotate(text, 'Kur’an', self.path, 10, ARABIC)
        self.assertEqual(notes, {'quran-3-173_2-29': 'Kur’an 3:173; 2:29', 'quran-3-173': 'Kur’an 3:173'})
        self.assertIn('فَسَوّٰيهُنَّ[^quran-3-173_2-29] dedi.', first)
        self.assertIn('## حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ\n[^1]: حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ\n', first)
        self.assertIn('[^1](*)حَسْبُنَا اللّٰهُ وَنِعْمَ الْوَكِيلُ[^quran-3-173] âyeti', first)
        self.assertTrue(first.endswith('\n[^quran-3-173_2-29]: Kur’an 3:173; 2:29\n\n[^quran-3-173]: Kur’an 3:173\n'))
        again, _ = quran.annotate(first, 'Kur’an', self.path, 10, ARABIC)
        self.assertEqual(again, first)
        followed = first + '\n[^term]: A note after the verse notes.\n'
        self.assertEqual(quran.annotate(quran.annotate(followed, 'Kur’an', self.path, 10, ARABIC)[0], 'Kur’an',
                                        self.path, 10, ARABIC)[0],
                         quran.annotate(followed, 'Kur’an', self.path, 10, ARABIC)[0])
        relabelled, _ = quran.annotate(first, 'Coran', self.path, 10, ARABIC)
        self.assertEqual(relabelled, first.replace('Kur’an 3', 'Coran 3'))

    def test_expected_note_reads_the_identifier(self):
        self.assertEqual(quran.expected_note('quran-2-255-256_2-286-3-1_3-173', 'Coran'),
                         'Coran 2:255-256; 2:286-3:1; 3:173')


if __name__ == '__main__':
    unittest.main()
