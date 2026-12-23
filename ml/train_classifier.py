"""Train the StyleSync classification head or check one batch per split."""

import argparse
import csv
from pathlib import Path

import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset, TensorDataset
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "myntra" / "manifest_with_splits.csv"
WEIGHTS = MobileNet_V3_Small_Weights.DEFAULT
# Keep IDs independent of CSV order and of which labels appear in a batch.
LABEL_TO_ID = {
    "Tshirts": 0, "Shirts": 1, "Kurtas": 2, "Tops": 3, "Jeans": 4,
    "Shorts": 5, "Dresses": 6, "Sarees": 7, "Sweatshirts": 8,
}


class Garments(Dataset):
    def __init__(self, split, manifest=MANIFEST):
        if split not in ("train", "val"):
            raise ValueError("Only train and val are allowed.")
        with manifest.open(encoding="utf-8-sig", newline="") as source:
            self.samples = [
                (ROOT / row["image_path"], LABEL_TO_ID[row["label"]])
                for row in csv.DictReader(source) if row["split"] == split
            ]
        if not self.samples:
            raise ValueError(f"No samples for {split}")
        self.transform = WEIGHTS.transforms()

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        path, target = self.samples[index]
        with Image.open(path) as image:
            return self.transform(image.convert("RGB")), target


def build_model():
    model = mobilenet_v3_small(weights=WEIGHTS)
    model.requires_grad_(False)
    features = model.classifier[-1].in_features
    model.classifier[-1] = nn.Linear(features, len(LABEL_TO_ID))
    return model


@torch.no_grad()
def cache_features(model, dataset, device):
    # The transforms and frozen layers are deterministic. Keep dropout live.
    model.eval()
    encoder = nn.Sequential(model.features, model.avgpool, nn.Flatten(), model.classifier[:2])
    features, labels = [], []
    for images, targets in DataLoader(dataset, batch_size=64):
        features.append(encoder(images.to(device)).cpu())
        labels.append(targets)
    print(f"Encoded {len(dataset)} photos")
    return TensorDataset(torch.cat(features), torch.cat(labels))


def validation_metrics(matrix):
    correct = matrix.diag().double()
    actual = matrix.sum(1)
    recall = correct / actual.clamp_min(1)
    f1 = 2 * correct / (actual + matrix.sum(0)).clamp_min(1)
    return dict(accuracy=(correct.sum() / matrix.sum()).item(),
                macro_f1=f1.mean().item(), recall=recall.tolist(),
                confusion=matrix.tolist())


def run_batches(model, loader, device, smoke_test, optimizer=None):
    training = optimizer is not None
    # Keep frozen batch normalization statistics fixed during training.
    model.eval()
    if training:
        if smoke_test:
            model.classifier.train()
        else:
            model.train()

    total_loss = 0.0
    count = 0
    phase = "train" if training else "val"
    classes = len(LABEL_TO_ID)
    matrix = torch.zeros(classes, classes, dtype=torch.long)
    for images, targets in loader:
        images, targets = images.to(device), targets.to(device)
        with torch.set_grad_enabled(training):
            logits = model(images)
            loss = nn.functional.cross_entropy(logits, targets)
            if not torch.isfinite(loss):
                raise RuntimeError(f"Non-finite {phase} loss")
            if training:
                optimizer.zero_grad()
                if smoke_test:
                    before = model.classifier[-1].weight.detach().clone()
                loss.backward()
                optimizer.step()
                if smoke_test:
                    after = model.classifier[-1].weight
                    if not torch.isfinite(after).all() or torch.equal(before, after):
                        raise RuntimeError("Expected a finite change in classifier weights")
                    print("Backward pass and optimizer update verified")

        if not training:
            pairs = targets * classes + logits.argmax(1)
            matrix += torch.bincount(pairs.cpu(), minlength=classes**2).reshape_as(matrix)
        total_loss += loss.item() * len(images)
        count += len(images)
        if smoke_test:
            print(f"{phase} input {tuple(images.shape)}, output {tuple(logits.shape)}")
            break
    print(f"{phase} loss {total_loss / count:.6f}")
    if not training and not smoke_test:
        return validation_metrics(matrix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke-test", action="store_true", help="One CUDA batch each, no save")
    mode.add_argument("--epochs", type=int, help="Full epochs, saving the best head by validation macro F1")
    args = parser.parse_args()
    if args.epochs is not None and args.epochs < 1:
        parser.error("--epochs must be positive")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required. Check the NVIDIA driver and PyTorch installation.")

    torch.manual_seed(42)
    device = torch.device("cuda")
    print("GPU:", torch.cuda.get_device_name(device))
    torch.set_num_threads(1)
    train, val = Garments("train"), Garments("val")
    model = build_model().to(device)
    head = model.classifier[-1]
    optimizer = torch.optim.Adam(head.parameters(), lr=0.001)
    if not args.smoke_test:
        train = cache_features(model, train, device)
        val = cache_features(model, val, device)
        model = model.classifier[2:]
    train = DataLoader(train, batch_size=8, shuffle=True)
    val = DataLoader(val, batch_size=8)
    best = -1
    for epoch in range(1, (args.epochs or 1) + 1):
        print(f"Epoch {epoch}")
        run_batches(model, train, device, args.smoke_test, optimizer)
        metrics = run_batches(model, val, device, args.smoke_test)
        if args.smoke_test:
            return
        print(f"Accuracy {metrics['accuracy']:.6f} macro F1 {metrics['macro_f1']:.6f}")
        if metrics["macro_f1"] > best:
            best = metrics["macro_f1"]
            torch.save(
                {"head": head.state_dict(), "labels": LABEL_TO_ID, "weights": WEIGHTS.name,
                 "epoch": epoch, **metrics},
                ROOT / "ml" / "models" / "classifier_head.pt",
            )
            print("Saved best head", metrics)


if __name__ == "__main__":
    main()
