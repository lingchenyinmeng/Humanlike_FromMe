"""成长事件的展示格式。"""
from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.dirname(ROOT))
sys.path.insert(0, ROOT)

from Humanlike_FromMe.core import body as B  # noqa: E402


class TestGrowthFormat(unittest.TestCase):
    def test_format(self):
        text = B.format_growth(
            [
                {"resolved_version": 12, "reflection": "因为「被夸」，我把「values」改成了：靠自己"},
                {"resolved_version": 0, "reflection": "我调整了对「owner」的看法"},
            ]
        )
        self.assertIn("[我改过的地方]", text)
        self.assertIn("第 12 版", text)
        self.assertIn("靠自己", text)
        self.assertIn("自己想通", text)

    def test_empty(self):
        self.assertEqual(B.format_growth([]), "")
        self.assertEqual(B.format_growth([{"reflection": ""}]), "")

    def test_max_chars(self):
        events = [{"resolved_version": i, "reflection": "很长" * 60} for i in range(5)]
        self.assertLessEqual(len(B.format_growth(events, max_chars=80)), 200)


if __name__ == "__main__":
    unittest.main()
