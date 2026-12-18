import csv
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from curriculum import FIELDS, parse_csv, load_curriculum


def document(rows):
    text = io.StringIO(newline="")
    writer = csv.writer(text)
    writer.writerow(FIELDS)
    writer.writerows(rows)
    return text.getvalue().encode("utf-8")


def row(number=1, prerequisites="", topics="A: one; two | A: three"):
    return [number, "T1 Essentials", "Foundations", 'A, "chapter"', "HMI, OPC UA", prerequisites, "0.5", topics]


class CurriculumTests(unittest.TestCase):
    def test_quoted_newlines_and_repeated_titles_keep_identity(self):
        chapters = parse_csv(document([row(topics="A: first\nline; second | A: third")]))
        self.assertEqual(chapters[0]["title"], 'A, "chapter"')
        self.assertEqual([t["id"] for t in chapters[0]["topics"]], ["ch01-t01", "ch01-t02"])
        self.assertIn("\n", chapters[0]["topics"][0]["raw"])

    def test_rejects_unknown_duplicate_and_cyclic_prerequisites(self):
        for rows in ([row(prerequisites="9")], [row(), row()], [row(1, "2"), row(2, "1")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                parse_csv(document(rows))

    def test_actual_curriculum(self):
        chapters = load_curriculum()
        self.assertEqual(len(chapters), 42)
        self.assertEqual(sum(len(ch["topics"]) for ch in chapters), 238)


if __name__ == "__main__":
    unittest.main()
