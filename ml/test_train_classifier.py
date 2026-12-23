import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch
from PIL import Image
from torchvision.models import mobilenet_v3_small

from ml import train_classifier as classifier


class ClassifierTests(unittest.TestCase):
    def test_metrics_include_missed_class(self):
        matrix = torch.tensor([[3, 1, 0], [0, 2, 0], [0, 1, 0]])
        metrics = classifier.validation_metrics(matrix)
        self.assertEqual(metrics["recall"], [0.75, 1.0, 0.0])
        self.assertAlmostEqual(metrics["accuracy"], 5 / 7)
        self.assertAlmostEqual(metrics["macro_f1"], (6 / 7 + 4 / 6) / 3)

    def test_cached_features_preserve_eval_predictions(self):
        model = mobilenet_v3_small(weights=None, num_classes=9).eval()
        images = torch.randn(3, 3, 64, 64)
        labels = torch.arange(3)
        data = torch.utils.data.TensorDataset(images, labels)
        cached = classifier.cache_features(model, data, "cpu")
        features, targets = cached.tensors
        torch.testing.assert_close(targets, labels)
        torch.testing.assert_close(model.classifier[2:](features), model(images))

    def test_rgb_preprocessing_and_split_selection(self):
        with TemporaryDirectory() as folder:
            image = Path(folder) / "gray.png"
            Image.new("L", (80, 60)).save(image)
            manifest = Path(folder) / "sample.csv"
            manifest.write_text(
                "image_path,label,split\n"
                "missing.jpg,Unknown,test\n"
                "other.jpg,Tops,val\n"
                f"{image},Sarees,train\n",
                encoding="utf-8",
            )
            train = classifier.Garments("train", manifest)
            self.assertEqual(len(train), 1)
            tensor, target = train[0]
            self.assertEqual(tuple(tensor.shape), (3, 224, 224))
            self.assertEqual(target, 7)
            with self.assertRaises(ValueError):
                classifier.Garments("test", manifest)

    def test_only_new_head_is_trainable(self):
        # Use the real architecture without downloading weights in unit tests.
        backbone = mobilenet_v3_small(weights=None)
        with patch.object(classifier, "mobilenet_v3_small", return_value=backbone) as factory:
            model = classifier.build_model()
        factory.assert_called_once_with(weights=classifier.WEIGHTS)
        self.assertEqual(model.classifier[-1].out_features, 9)
        trainable = {name for name, param in model.named_parameters() if param.requires_grad}
        self.assertEqual(trainable, {"classifier.3.weight", "classifier.3.bias"})
