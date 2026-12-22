import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from ml.split_manifest import LABELS, assign_splits, group_images, verify


class SplitTests(unittest.TestCase):
    def test_duplicate_ids_are_rejected_before_reading_images(self):
        with self.assertRaisesRegex(ValueError, "Duplicate product IDs"):
            group_images([{"product_id": "1"}, {"product_id": "1"}], Path("."))

    def test_split_keeps_identical_files_together_across_labels(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            rows = []
            for label in LABELS:
                for index in range(10):
                    key = f"{label}-{index}"
                    content = "shared" if index == 0 else key
                    (root / key).write_bytes(content.encode())
                    rows.append(dict(product_id=key, image_path=key, label=label, gender="Men"))

            groups = group_images(rows, root)
            assign_splits(rows, groups)
            verify(rows, groups)
            self.assertEqual(len({row["split"] for row in rows[::10]}), 1)
            for label in LABELS:
                counts = Counter(row["split"] for row in rows if row["label"] == label)
                self.assertEqual(counts, {"train": 8, "val": 1, "test": 1})

            with self.assertRaisesRegex(ValueError, "exactly once"):
                verify(rows, groups[:-1])
            for row in rows[:10]:
                row["split"] = "train"
            with self.assertRaisesRegex(ValueError, "nine labels"):
                verify(rows, groups)
