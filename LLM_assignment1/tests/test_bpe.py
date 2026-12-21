"""Unit tests for src/bpe.py.

Run:  python -m unittest tests.test_bpe -v
"""
import os
import random
import sys
import tempfile
import unittest

import regex

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from bpe import EOT, EOT_ID, BPETokenizer, pretokenize  # noqa: E402

URDU = ("پاکستان کی معیشت میں بہتری کے آثار نظر آ رہے ہیں۔ اُردُو ہماری قومی زبان ہے، "
        "اور خوش‌نما باغ میں 25 درخت ہیں! Hello world, it's 2026.\n")


class TestSanity(unittest.TestCase):
    """Hand-worked example: 'aaabdaaabac' with 3 merges.

    counts: aa 4, ab 2, ...                  -> merge 1: (a, a)      = 'aa'
    'aa a b d aa a b a c': (aa,a) 2 = (a,b) 2; b'aa' > b'a'  -> merge 2: (aa, a) = 'aaa'
    'aaa b d aaa b a c': (aaa, b) 2          -> merge 3: (aaa, b)    = 'aaab'
    """

    def check(self, tok):
        a, b = ord("a"), ord("b")
        self.assertEqual(tok.merges, [(a, a), (257, a), (258, b)])
        self.assertEqual(tok.encode("aaabdaaabac"), [259, ord("d"), 259, a, ord("c")])

    def test_reference(self):
        self.check(BPETokenizer().train_reference("aaabdaaabac", 260))

    def test_fast(self):
        self.check(BPETokenizer().train("aaabdaaabac", 260))


class TestPretokenize(unittest.TestCase):
    def test_urdu_words_stay_whole(self):
        self.assertEqual(pretokenize("اُردُو"), ["اُردُو"])
        self.assertEqual(pretokenize("خوش‌نما"), ["خوش‌نما"])

    def test_gpt2_pattern_breaks_urdu(self):
        """GPT-2's pattern cuts اُردُو into 5 pieces at its diacritics, and splits at ZWNJ."""
        gpt2 = regex.compile(r"""'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+""")
        self.assertEqual(gpt2.findall("اُردُو"), ["ا", "ُ", "رد", "ُ", "و"])
        self.assertEqual(len(gpt2.findall("خوش‌نما")), 3)

    def test_leading_space_joins_next_word(self):
        self.assertEqual(pretokenize("یہ کتاب ہے۔"), ["یہ", " کتاب", " ہے", "۔"])

    def test_covers_whole_text(self):
        self.assertEqual("".join(pretokenize(URDU)), URDU)


class TestRoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tok = BPETokenizer().train(URDU * 20, 400)

    def test_lossless(self):
        cases = ["", " ", "\n\n", "hello", URDU, "😀👨‍👩‍👧 emoji", "  leading and trailing  ",
                 "tabs\tand\r\nCRLF", "‌‍﻿", "a" * 1000, "\ud800 lone surrogate",
                 "مخلوط English اور اردو", "١٢٣ ۴۵۶ 789", EOT, "x" + EOT + "y" + EOT]
        for text in cases:
            with self.subTest(text=text[:20]):
                self.assertEqual(self.tok.decode(self.tok.encode(text)), text)

    def test_random_unicode(self):
        rng = random.Random(0)
        for _ in range(200):
            text = "".join(chr(rng.choice([rng.randint(32, 126), rng.randint(0x600, 0x6FF),
                                           rng.randint(0x80, 0xFFFF), rng.randint(0x10000, 0x10FFFF)]))
                           for _ in range(rng.randint(0, 40)))
            self.assertEqual(self.tok.decode(self.tok.encode(text)), text)

    def test_special_token(self):
        ids = self.tok.encode("abc" + EOT + "abc")
        self.assertEqual(ids.count(EOT_ID), 1)
        self.assertNotIn(EOT_ID, self.tok.encode_ordinary("abc" + EOT))
        for a, b in self.tok.merges:
            self.assertNotIn(EOT_ID, (a, b))

    def test_save_load(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "tok.json")
            self.tok.save(path)
            other = BPETokenizer.load(path)
        self.assertEqual(other.merges, self.tok.merges)
        self.assertEqual(other.encode(URDU), self.tok.encode(URDU))


class TestFastMatchesReference(unittest.TestCase):
    def test_same_merges(self):
        rng = random.Random(1)
        words = URDU.split() + ["aa", "aaa", "ab", "ba", "😀", "۔", "\n"]
        for _ in range(5):
            text = " ".join(rng.choice(words) for _ in range(300)) + EOT + " ".join(rng.choice(words) for _ in range(50))
            ref = BPETokenizer().train_reference(text, 450)
            fast = BPETokenizer().train(text, 450)
            self.assertEqual(fast.merges, ref.merges)


if __name__ == "__main__":
    unittest.main()
