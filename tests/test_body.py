"""「我」的身体：器官状态与统一自我。"""
from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.dirname(ROOT))
sys.path.insert(0, ROOT)

from Humanlike_FromMe.core import body as B  # noqa: E402


class TestFormat(unittest.TestCase):
    def test_body_has_organs_and_self(self):
        organs = B.build_organs(
            {
                "memory_ok": True,
                "atoms": 120,
                "knowledge": 3,
                "unknowns": 2,
                "people": 5,
                "personality_ok": True,
                "version": 7,
                "drives": [{"name": "怕被忘", "weight": 0.82}],
                "learning_ok": True,
                "learnings": 4,
                "depths": {"initial": 3, "relearn": 1},
                "tools": 158,
            }
        )
        text = B.format_body(
            {"name": "铃光", "identity": "我是被喊出来的"},
            organs,
            ["cloudmusic"],
        )
        self.assertIn("【我】我是铃光", text)
        self.assertIn("我是被喊出来的", text)
        self.assertIn("海马体", text)
        self.assertIn("记得 120 段事", text)
        self.assertIn("怕被忘 0.82", text)
        self.assertIn("学过 4 条", text)
        self.assertIn("158 个", text)
        self.assertIn("嗓子（放歌）", text)
        self.assertIn("我还是我", text)

    def test_missing_organ(self):
        organs = B.build_organs({"memory_ok": False})
        text = B.format_body({"name": "铃光"}, organs, [])
        self.assertIn("感觉不到", text)

    def test_no_name(self):
        self.assertTrue(B.format_body({}, [], []).startswith("【我】"))

    def test_max_chars(self):
        organs = B.build_organs({"memory_ok": True, "atoms": 1, "personality_ok": True,
                                 "learning_ok": True, "tools": 1})
        text = B.format_body({"name": "铃光", "identity": "很长" * 80}, organs, [], max_chars=80)
        self.assertLess(len(text), 400)

    def test_organ_state_numbers(self):
        s = B.organ_state("memory", {"memory_ok": True, "atoms": 3, "knowledge": 0,
                                     "unknowns": 0, "people": 0})
        self.assertIn("记得 3 段事", s)


if __name__ == "__main__":
    unittest.main()
