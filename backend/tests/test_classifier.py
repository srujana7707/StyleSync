"""Model V1 service checks using generated images and isolated model doubles."""

import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import torch
from PIL import Image

from backend.app.services import classifier as service
from ml import train_classifier as training


class ClassifierTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(service, "_runtime", None))
        self.enterContext(patch.object(service, "_load_failed", False))
        self.enterContext(patch.object(torch.cuda, "is_available", return_value=False))
        self.image = Image.linear_gradient("L").resize((300, 480))

    def test_preprocessing_scores_and_reuse(self):
        logits = torch.tensor([[0., 1., 2., 3., 6., 4., 5., 8., 7.]])
        expected = training.WEIGHTS.transforms()(self.image.convert("RGB"))

        def forward(batch):
            self.assertTrue(torch.is_inference_mode_enabled())
            self.assertEqual(batch.shape, (1, 3, 224, 224))
            self.assertTrue(torch.equal(batch[0], expected))
            return logits

        with patch.object(service, "_load_model", return_value=forward) as load:
            result = service.predict(self.image)
            self.assertEqual(service.predict(self.image), result)
            load.assert_called_once_with(torch.device("cpu"))
        self.assertEqual([r["class_id"] for r in result], [7, 8, 4])
        self.assertEqual([r["label"] for r in result], ["Sarees", "Sweatshirts", "Jeans"])
        for row in result:
            self.assertAlmostEqual(row["score"], logits.softmax(1)[0, row["class_id"]].item())

    def test_cuda_selected_when_available(self):
        with patch.object(torch.cuda, "is_available", return_value=True), \
                patch.object(service, "_load_model") as load:
            service._get_runtime()
            load.assert_called_once_with(torch.device("cuda"))

    def test_invalid_outputs(self):
        for output in (torch.zeros(1, 8), torch.full((1, 9), float("nan"))):
            with self.subTest(shape=output.shape), patch.object(
                service, "_runtime", (Mock(return_value=output), torch.device("cpu"))
            ):
                with self.assertRaisesRegex(service.ClassifierUnavailable, "output"):
                    service.predict(self.image)

    def test_runtime_failure_allows_retry_without_reloading(self):
        model = Mock(side_effect=[RuntimeError("device failure"), torch.zeros(1, 9)])
        with patch.object(service, "_load_model", return_value=model) as load:
            with self.assertRaises(service.ClassifierUnavailable):
                service.predict(self.image)
            self.assertEqual(len(service.predict(self.image)), 3)
            load.assert_called_once()

    def test_missing_and_corrupt_files_never_deserialized(self):
        with patch.object(Path, "read_bytes", side_effect=[FileNotFoundError(), b"bad"]), \
                patch.object(torch, "load") as load:
            for message in ("Missing", "Checksum"):
                with self.assertRaisesRegex(service.ClassifierUnavailable, message):
                    service.predict(self.image)
            load.assert_not_called()

    def test_mismatched_metadata(self):
        for change in ({"epoch": 7}, {"labels": {}}, {"weights": "other"}):
            checkpoint = dict(epoch=8, labels=training.LABEL_TO_ID, weights="IMAGENET1K_V1")
            with self.subTest(change=change), patch.object(
                service, "_read_verified", return_value=checkpoint | change
            ):
                with self.assertRaisesRegex(service.ClassifierUnavailable, "metadata"):
                    service.predict(self.image)

    def test_missing_backbone_does_not_download(self):
        checkpoint = dict(epoch=8, labels=training.LABEL_TO_ID, weights="IMAGENET1K_V1")
        with patch.object(service, "_read_verified", side_effect=[
            checkpoint, service.ClassifierUnavailable("Missing backbone")
        ]), patch.object(service, "mobilenet_v3_small") as build:
            with self.assertRaisesRegex(service.ClassifierUnavailable, "Missing backbone"):
                service.predict(self.image)
            build.assert_not_called()

    def test_offline_construction_and_eval_mode(self):
        checkpoint = dict(epoch=8, labels=training.LABEL_TO_ID, weights="IMAGENET1K_V1",
                          head=torch.nn.Linear(2, 9).state_dict())
        model = torch.nn.Module()
        model.classifier = torch.nn.Sequential(torch.nn.Dropout(), torch.nn.Linear(2, 5))
        with patch.object(service, "_read_verified", side_effect=[checkpoint, model.state_dict()]), \
                patch.object(service, "mobilenet_v3_small", return_value=model) as build:
            loaded, _ = service._get_runtime()
            build.assert_called_once_with(weights=None)
        self.assertFalse(any(layer.training for layer in loaded.modules()))
        self.assertTrue(torch.equal(loaded.classifier[-1].weight, checkpoint["head"]["weight"]))
