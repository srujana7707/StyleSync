import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import torch
from PIL import Image
from torch.utils.data import DataLoader, TensorDataset

from ml import evaluate_classifier as evaluator


class SyntheticModel(torch.nn.Module):
    def forward(self, logits):
        if self.training or not torch.is_inference_mode_enabled():
            raise AssertionError("Expected evaluation and inference modes")
        return logits


class EvaluationTests(unittest.TestCase):
    def test_existing_test_report_blocks_access_before_loading(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "results").mkdir()
            report = root / "results/test_metrics.json"
            report.write_text("preserve", encoding="utf-8")
            with patch.object(evaluator, "ML_DIR", root), \
                    patch.object(evaluator, "EvaluationGarments") as dataset, \
                    patch("sys.argv", ["evaluate", "--split", "test", "--confirm-test"]), \
                    patch("sys.stderr"), self.assertRaises(SystemExit) as error:
                evaluator.main()
            self.assertEqual(error.exception.code, 2)
            dataset.assert_not_called()
            self.assertEqual(report.read_text(encoding="utf-8"), "preserve")

    def test_metrics_and_uneven_last_batch(self):
        logits = torch.tensor([[4., 3, 2, 1], [3., 4, 2, 1], [1., 4, 3, 2],
                               [1., 4, 3, 2], [2., 3, 4, 1]])
        data = TensorDataset(logits, torch.tensor([0, 0, 1, 2, 3]))
        result = evaluator.evaluate(SyntheticModel(), DataLoader(data, batch_size=2),
                                    "cpu", ["A", "B", "C", "D"])
        self.assertEqual(result["confusion"], [[1, 1, 0, 0], [0, 1, 0, 0],
                                               [0, 1, 0, 0], [0, 0, 1, 0]])
        self.assertEqual(result["accuracy"], 2 / 5)
        self.assertEqual(result["top3_accuracy"], 4 / 5)
        expected_loss = math.log(sum(math.exp(i) for i in range(1, 5))) - 15 / 5
        self.assertAlmostEqual(result["loss"], expected_loss, places=6)
        self.assertAlmostEqual(result["macro_f1"], (2 / 3 + 0.5) / 4)
        self.assertAlmostEqual(result["weighted_f1"], (4 / 3 + 0.5) / 5)
        classes = result["per_class"]
        self.assertEqual(classes["A"], dict(support=2, precision=1, recall=0.5, f1=2 / 3))
        self.assertEqual(classes["B"]["precision"], 1 / 3)
        self.assertEqual(classes["D"]["precision"], 0)

    def test_split_guard_runs_before_manifest_access(self):
        manifest = Mock()
        for split, confirm in [("test", False), ("val", True), ("train", False)]:
            with self.assertRaises(ValueError):
                evaluator.EvaluationGarments(split, confirm_test=confirm, manifest=manifest)
        manifest.open.assert_not_called()

    def test_default_validation_and_confirmed_selection_with_fake_manifest(self):
        with TemporaryDirectory() as folder:
            image = Path(folder) / "fake.png"
            Image.new("L", (50, 80)).save(image)
            manifest = Path(folder) / "fake.csv"
            manifest.write_text("image_path,label,split\n"
                                f"{image},Tops,val\nmissing.png,Jeans,test\n", encoding="utf-8")
            dataset = evaluator.EvaluationGarments(manifest=manifest)
            original = evaluator.training.Garments("val", manifest)
            torch.testing.assert_close(dataset[0], original[0])
            held_out = evaluator.EvaluationGarments("test", confirm_test=True, manifest=manifest)
            self.assertEqual(held_out.samples, [(evaluator.training.ROOT / "missing.png", 4)])
            with self.assertRaises(ValueError):
                evaluator.training.Garments("test", manifest)

    def test_checkpoint_mismatches(self):
        metadata = dict(epoch=8, labels=evaluator.training.LABEL_TO_ID,
                        weights=evaluator.training.WEIGHTS.name)
        evaluator.check_checkpoint(metadata)
        for key, value in [("epoch", 10), ("labels", {"Jeans": 0}), ("weights", "other")]:
            with self.assertRaises(ValueError):
                evaluator.check_checkpoint({**metadata, key: value})

    def test_validation_detects_each_mismatch(self):
        reference = dict(accuracy=0.5, macro_f1=0.5, confusion=[[1, 1], [1, 1]])
        evaluator.verify_validation(reference, reference)
        for key in reference:
            with self.assertRaises(ValueError):
                evaluator.verify_validation({**reference, key: 0}, reference)

    def test_rejects_empty_or_nonfinite_results(self):
        invalid = [(torch.full((1, 9), float("nan")), torch.tensor([0]))]
        for batches in [[], invalid]:
            with self.assertRaises(ValueError):
                evaluator.evaluate(SyntheticModel(), batches, "cpu")
