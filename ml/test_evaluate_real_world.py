import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch
from PIL import Image

from ml import evaluate_real_world as real


class FakeModel(torch.nn.Module):
    def forward(self, image):
        if self.training or not torch.is_inference_mode_enabled():
            raise AssertionError("Expected inference mode")
        if tuple(image.shape) != (1, 3, 224, 224):
            raise AssertionError("Expected RGB validation preprocessing")
        return torch.tensor([[5., 4., 3., 2., 1., 0., -1., -2., -3.]])


class RealWorldTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.csv = self.root / "labels.csv"
        for i in range(3):
            Image.new("L", (60, 80), i * 90).save(self.root / f"private{i}.png")

    def write_rows(self, rows):
        self.csv.write_text("image_path,label,image_type,status\n" + rows, encoding="utf-8")

    def test_local_report_and_group_scores(self):
        self.write_rows("private0.png,Tshirts,standalone,fresh\n"
                        "private1.png,Shirts,model_worn,seen\n"
                        "private2.png,Jeans,screenshot,fresh\n")
        output = self.root / "reports" / "sample.json"
        with patch.object(real, "OUTPUT", output), patch.object(real, "ROOT", self.root), \
                patch.object(real, "PRIVATE", self.root), patch("builtins.print"), \
                patch.object(sys, "argv", ["script", str(self.csv)]), \
                patch.object(real.evaluator, "load_model", return_value=(FakeModel(), {})), \
                patch.object(torch.cuda, "is_available", return_value=False):
            real.main()
        text = output.read_text(encoding="utf-8")
        self.assertNotIn("private", text)
        report = json.loads(text)
        self.assertEqual(report["overall"]["top1_accuracy"], 1/3)
        self.assertEqual(report["overall"]["top3_accuracy"], 2/3)
        self.assertEqual(report["overall"]["incorrect_top1_rows"], [3, 4])
        self.assertEqual(report["overall"]["missed_top3_rows"], [4])
        self.assertEqual(report["by_status"]["fresh"]["top3_accuracy"], 0.5)
        self.assertEqual(report["by_status"]["seen"]["top3_accuracy"], 1)
        self.assertEqual(report["images"][1]["image_type"], "model_worn")
        guesses = report["images"][0]["predictions"]
        self.assertEqual([g["label"] for g in guesses], ["Tshirts", "Shirts", "Kurtas"])
        expected = torch.arange(5., -4., -1.).softmax(0)
        for i, guess in enumerate(guesses):
            self.assertAlmostEqual(guess["confidence"], expected[i].item())

    def test_empty_group_has_no_score(self):
        self.assertIsNone(real.summary([])["top1_accuracy"])
        self.assertIsNone(real.summary([])["top3_accuracy"])

    def test_rejects_duplicates_across_groups(self):
        (self.root / "copy.png").write_bytes((self.root / "private0.png").read_bytes())
        self.write_rows("private0.png,Tops,test,fresh\ncopy.png,Tops,test,seen")
        with self.assertRaisesRegex(ValueError, "identical"):
            real.read_samples(self.csv)

    def test_bad_rows(self):
        for row in ["", "private0.png,Unknown,flat,fresh", "private0.png,Tops,,fresh",
                    "private0.png,Tops,flat,unknown", "missing.png,Tops,flat,seen"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.write_rows(row)
                real.read_samples(self.csv)

    def test_invalid_image(self):
        (self.root / "bad.png").write_bytes(b"invalid")
        self.write_rows("bad.png,Tops,flat,fresh")
        with self.assertRaisesRegex(ValueError, "row 2"):
            real.evaluate(real.read_samples(self.csv), FakeModel(), "cpu")

    def test_project_inputs_stay_in_private_folder(self):
        with self.assertRaises(ValueError):
            real.local_path(real.ROOT / "data" / "myntra" / "example.jpg")
        self.assertEqual(real.local_path(real.PRIVATE / "example.jpg"), real.PRIVATE / "example.jpg")
