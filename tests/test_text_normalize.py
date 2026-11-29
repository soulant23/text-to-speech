import unittest

from tts_app.text_normalize import normalize, number_to_words


class NumberToWordsTest(unittest.TestCase):
    def test_teens_and_tens(self):
        self.assertEqual(number_to_words(15), "mười lăm")
        self.assertEqual(number_to_words(21), "hai mươi mốt")
        self.assertEqual(number_to_words(25), "hai mươi lăm")

    def test_year(self):
        self.assertEqual(number_to_words(2026), "hai nghìn hai mươi sáu")

    def test_large_number(self):
        self.assertEqual(number_to_words(1_500_000), "một triệu năm trăm nghìn")


class NormalizeTest(unittest.TestCase):
    def test_date_and_time(self):
        text = normalize("Họp ngày 29/11/2026 lúc 14:30.")
        self.assertIn("hai mươi chín tháng mười một năm hai nghìn hai mươi sáu", text)
        self.assertIn("mười bốn giờ ba mươi", text)

    def test_units_and_abbreviations(self):
        self.assertEqual(normalize("nặng 5kg"), "nặng năm kilôgam")
        self.assertEqual(normalize("GS Nguyễn"), "giáo sư Nguyễn")

    def test_english_code_switching_is_preserved(self):
        self.assertEqual(normalize("Dùng AI và voice cloning."), "Dùng AI và voice cloning.")


if __name__ == "__main__":
    unittest.main()
