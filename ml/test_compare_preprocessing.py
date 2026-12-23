import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch
from PIL import Image

from ml import compare_preprocessing as comparison
from ml.test_evaluate_real_world import FakeModel


class ComparisonTests(unittest.TestCase):
    def test_padding_preserves_full_frame_and_normalisation(self):
        transform = comparison.real.evaluator.training.WEIGHTS.transforms()
        for size in [(168, 224), (224, 168), (224, 224)]:
            image = Image.new("RGB", size, "blue")
            image.putpixel((0, 0), (255, 0, 0))
            image.putpixel((size[0]-1, size[1]-1), (0, 255, 0))
            actual = comparison.padded(image, transform)
            expected = torch.zeros(3, 224, 224)
            x, y = [(224 - side) // 2 for side in size]
            raw = torch.frombuffer(bytearray(image.tobytes()), dtype=torch.uint8)
            rgb = raw.view(size[1], size[0], 3).permute(2, 0, 1) / 255
            for i in range(3):
                expected[i, y:y+size[1], x:x+size[0]] = (rgb[i] - transform.mean[i]) / transform.std[i]
            torch.testing.assert_close(actual, expected)

    def test_seen_comparison_separates_unsupported_and_omits_paths(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "sample.csv"
            for i in range(2):
                Image.new("RGB", (60, 80), (0, 0, i * 200)).save(root / f"private{i}.png")
            header = "image_path,label,image_type,status\n"
            excluded = "private0.png,unsupported,flat,seen\n"
            manifest.write_text(header + excluded, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "supported category"):
                comparison.read_cases(manifest)
            for status in ("fresh", "seen"):
                manifest.write_text(header + excluded + f"private1.png,Shirts,flat,{status}\n",
                                    encoding="utf-8")
                if status == "fresh":
                    with self.assertRaisesRegex(ValueError, "previously seen"):
                        comparison.read_cases(manifest)
            with self.assertRaises(ValueError):
                comparison.real.read_samples(manifest)
            with patch.object(comparison, "OUTPUT", root), patch("builtins.print"), \
                    patch.object(sys, "argv", ["compare", str(manifest)]), \
                    patch.object(comparison.real.evaluator, "load_model", return_value=(FakeModel(), {})), \
                    patch.object(torch.cuda, "is_available", return_value=False):
                comparison.main()
            text = (root / "comparison.json").read_text(encoding="utf-8")
            self.assertNotIn("private", text)
            result = json.loads(text)
            self.assertEqual(len(result["unsupported"]), 1)
            for key in ("A", "B"):
                self.assertEqual(result["scores"][key]["count"], 1)
                self.assertEqual(result["scores"][key]["top1_accuracy"], 0)
                self.assertEqual(result["scores"][key]["top3_accuracy"], 1)
                self.assertEqual(len(result["unsupported"][0][key]), 3)
            with Image.open(root / "inputs.png") as preview:
                self.assertEqual(preview.size, (496, 568))
                self.assertEqual(preview.getpixel((256, 68)), (124, 116, 104))
