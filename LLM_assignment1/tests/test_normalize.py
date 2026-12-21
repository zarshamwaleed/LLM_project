"""Unit tests for src/normalize.py, one group per row of the assignment's table.

Run:  python -m unittest tests.test_normalize -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from normalize import normalize  # noqa: E402

URDU_YEH, URDU_KAF = "ی", "ک"
GOL_HEH, DO_CHASHMI_HEH = "ہ", "ھ"
ZWNJ = "‌"


class TestYeh(unittest.TestCase):
    def test_arabic_yeh_to_urdu_yeh(self):
        self.assertEqual(normalize("ي"), URDU_YEH)
        self.assertEqual(normalize("ميں"), "میں")  # میں

    def test_alef_maksura_to_urdu_yeh(self):
        self.assertEqual(normalize("ى"), URDU_YEH)

    def test_urdu_yeh_and_bari_yeh_unchanged(self):
        self.assertEqual(normalize("یے"), "یے")


class TestKaf(unittest.TestCase):
    def test_arabic_kaf_to_urdu_kaf(self):
        self.assertEqual(normalize("كتاب"), "کتاب")  # کتاب

    def test_urdu_kaf_unchanged(self):
        self.assertEqual(normalize(URDU_KAF), URDU_KAF)


class TestHeh(unittest.TestCase):
    def test_arabic_heh_to_gol_heh(self):
        self.assertEqual(normalize("ه"), GOL_HEH)

    def test_gol_heh_and_do_chashmi_heh_stay_apart(self):
        self.assertEqual(normalize(GOL_HEH), GOL_HEH)
        self.assertEqual(normalize(DO_CHASHMI_HEH), DO_CHASHMI_HEH)
        self.assertEqual(normalize("پھر پہر"), "پھر پہر")


class TestTatweel(unittest.TestCase):
    def test_tatweel_removed(self):
        self.assertEqual(normalize("کــتاب"), "کتاب")


class TestInvisible(unittest.TestCase):
    def test_removed(self):
        for ch in ["​", "‍", "‎", "‏", "﻿", "‫", "⁧", "؜", "­"]:
            with self.subTest(ch=hex(ord(ch))):
                self.assertEqual(normalize("ک" + ch + "ت"), "کت")

    def test_bom_at_start(self):
        self.assertEqual(normalize("﻿کتاب"), "کتاب")

    def test_control_characters_removed(self):
        self.assertEqual(normalize("a\x00b\x07c\x9fd"), "abcd")


class TestZWNJ(unittest.TestCase):
    def test_kept_between_letters(self):
        word = "خوش" + ZWNJ + "نما"  # خوش‌نما
        self.assertEqual(normalize(word), word)

    def test_runs_collapsed(self):
        self.assertEqual(normalize("ش" + ZWNJ * 3 + "ن"), "ش" + ZWNJ + "ن")

    def test_stray_removed(self):
        self.assertEqual(normalize(ZWNJ + "ش"), "ش")  # line start
        self.assertEqual(normalize("ش" + ZWNJ), "ش")  # line end
        self.assertEqual(normalize("ش" + ZWNJ + " ن"), "ش ن")  # before space
        self.assertEqual(normalize("ش" + ZWNJ + "۔"), "ش۔")  # before full stop


class TestDigits(unittest.TestCase):
    def test_arabic_indic_to_ascii(self):
        self.assertEqual(normalize("".join(chr(0x0660 + i) for i in range(10))), "0123456789")

    def test_urdu_digits_to_ascii(self):
        self.assertEqual(normalize("".join(chr(0x06F0 + i) for i in range(10))), "0123456789")

    def test_ascii_unchanged(self):
        self.assertEqual(normalize("0123456789"), "0123456789")

    def test_arabic_number_signs(self):
        self.assertEqual(normalize("۱۲٫۵٪"), "12.5%")
        self.assertEqual(normalize("۱٬۰۰۰"), "1,000")


class TestWhitespace(unittest.TestCase):
    def test_nbsp_and_odd_spaces(self):
        self.assertEqual(normalize("a b c d\te"), "a b c d e")

    def test_space_runs(self):
        self.assertEqual(normalize("a    b"), "a b")

    def test_line_breaks(self):
        self.assertEqual(normalize("a\r\nb\rc d"), "a\nb\nc\nd")

    def test_blank_lines_and_edge_spaces(self):
        self.assertEqual(normalize("  a  \n\n \n  b  \n"), "a\nb")

    def test_only_whitespace(self):
        self.assertEqual(normalize(" \n\t  "), "")


class TestExtra(unittest.TestCase):
    def test_presentation_forms(self):
        self.assertEqual(normalize("ﯾ"), URDU_YEH)  # yeh medial form
        self.assertEqual(normalize("ﻛ"), URDU_KAF)  # Arabic kaf initial form -> kaf -> Urdu kaf
        self.assertEqual(normalize("ﻪ"), GOL_HEH)  # Arabic heh final form
        self.assertEqual(normalize("ﻷ"), "لأ")  # lam-alef ligature

    def test_hamza_composition(self):
        self.assertEqual(normalize("آ"), "آ")  # alef + madda -> آ
        self.assertEqual(normalize("ؤ"), "ؤ")  # waw + hamza -> ؤ
        self.assertEqual(normalize("ئ"), "ئ")  # Arabic yeh + hamza -> ئ
        self.assertEqual(normalize("یٔ"), "ئ")  # Urdu yeh + hamza -> ئ
        self.assertEqual(normalize("هٔ"), "ۂ")  # Arabic heh + hamza -> ۂ

    def test_diacritics_kept(self):
        word = "اُردُو"  # اُردُو
        self.assertEqual(normalize(word), word)

    def test_non_urdu_unchanged(self):
        for text in ["Hello, world!", "\U0001F600 emoji", "naya Pakistan", "<|endoftext|>", ""]:
            with self.subTest(text=text):
                self.assertEqual(normalize(text), text)

    def test_idempotent(self):
        messy = (
            "﻿اسلام  عليكمــ۔ "
            "سال ۲۰۲۶\r\n\r\nش" + ZWNJ * 2 + "ن ‏هٔ "
        )
        once = normalize(messy)
        self.assertEqual(normalize(once), once)
        self.assertEqual(
            once,
            "اسلام علیکم۔ سال 2026\n"
            "ش" + ZWNJ + "ن ۂ",
        )


if __name__ == "__main__":
    unittest.main()
