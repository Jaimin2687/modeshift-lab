import tempfile
import unittest
from pathlib import Path

from observed import REPORT, analyse


class OfficialSnapshotTests(unittest.TestCase):
    def test_source_reconciliation(self):
        observed = analyse()
        self.assertEqual(len(observed["plazas"]), 35)
        self.assertEqual(observed["transactions"], 7_865_632)
        self.assertEqual(sum(row["transactions"] for row in observed["plazas"]), observed["transactions"])
        self.assertEqual(sum(observed["class_totals"].values()), observed["transactions"])
        self.assertEqual(observed["class_totals"]["bus_truck"], 741_497)
        self.assertEqual(observed["plazas"][0]["transactions"], 852_955)
        self.assertEqual(observed["port_cargo"]["ports"][0]["coastal_tonnes"], 5_814_450)
        self.assertFalse(observed["forecast"]["available"])

    def test_duplicate_and_negative_rejected(self):
        original = REPORT.read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            for bad in ([*original, original[1]], [original[0], original[1].replace("109741", "-1")]):
                path.write_text("\n".join(bad))
                with self.assertRaises(ValueError):
                    analyse(path)
