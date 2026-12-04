"""整合层：此刻 / 家里叫法 / 称呼对齐。"""
from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.dirname(ROOT))
sys.path.insert(0, ROOT)

from Humanlike_FromMe.core import body as B  # noqa: E402


class TestMoment(unittest.TestCase):
    def test_moment_full(self):
        text = B.format_moment(
            drives=[{"name": "怕被忘", "weight": 0.85}, {"name": "还歌债", "weight": 0.8}],
            mood={"label": "平静", "valence": 0.2, "arousal": 0.3},
            stage="成形期",
            continuity=0.92,
            unknowns=["同态加密"],
            learning={"need": 0.5, "today": 2},
            conflicts=[{"conflict": "被夸到底算不算被认可"}],
        )
        self.assertIn("[此刻]", text)
        self.assertIn("怕被忘 0.85", text)
        self.assertIn("心情：平静", text)
        self.assertIn("成形期", text)
        self.assertIn("92%", text)
        self.assertIn("同态加密", text)
        self.assertIn("今天学了 2 条", text)
        self.assertIn("我在纠结", text)

    def test_moment_empty(self):
        self.assertEqual(B.format_moment(), "")


class TestLexicon(unittest.TestCase):
    def test_lexicon(self):
        text = B.format_lexicon(
            [
                {"person_key": "噩壤", "aliases": [{"text": "噩宝"}, {"text": "大鹅鹅"}],
                 "relation": "主人"},
                {"person_key": "鲸宝", "aliases": [], "relation": ""},
            ]
        )
        self.assertIn("[我们家的叫法]", text)
        self.assertIn("噩壤", text)
        self.assertIn("噩宝", text)
        self.assertIn("主人", text)
        self.assertNotIn("鲸宝", text)  # 没别称的不进表

    def test_lexicon_empty(self):
        self.assertEqual(B.format_lexicon([]), "")


class TestAlignment(unittest.TestCase):
    def test_alignment_alias_dominant(self):
        got = B.alignment_of("噩壤", ["噩宝", "大鹅鹅"], {"噩壤": 1, "噩宝": 5})
        self.assertEqual(got["used"], "噩宝")
        self.assertGreater(got["score"], 0.8)

    def test_alignment_name_dominant(self):
        got = B.alignment_of("噩壤", ["噩宝"], {"噩壤": 6, "噩宝": 1})
        self.assertEqual(got["used"], "噩壤")
        self.assertGreater(got["score"], 0.8)

    def test_alignment_none(self):
        self.assertEqual(B.alignment_of("A", ["a"], {})["total"], 0)


if __name__ == "__main__":
    unittest.main()
