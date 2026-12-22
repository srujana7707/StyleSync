"""Train the StyleSync classification head or check one batch per split."""

import argparse
import csv
from pathlib import Path

import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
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


def run_batches(model, loader, device, smoke_test, optimizer=None):
    training = optimizer is not None
    # Keep frozen batch normalization statistics fixed during training.
    model.eval()
    if training:
        model.classifier.train()

    total_loss = 0.0
    count = 0
    phase = "train" if training else "val"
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

        total_loss += loss.item() * len(images)
        count += len(images)
        if smoke_test:
            print(f"{phase} input {tuple(images.shape)}, output {tuple(logits.shape)}")
            break
    print(f"{phase} loss {total_loss / count:.6f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke-test", action="store_true", help="One CUDA batch each, no save")
    mode.add_argument("--epochs", type=int, help="Train for this many full epochs and save the head")
    args = parser.parse_args()
    if args.epochs is not None and args.epochs < 1:
        parser.error("--epochs must be positive")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required. Check the NVIDIA driver and PyTorch installation.")

    torch.manual_seed(42)
    device = torch.device("cuda")
    print("GPU:", torch.cuda.get_device_name(device))
    train = DataLoader(Garments("train"), batch_size=8, shuffle=True, num_workers=0)
    val = DataLoader(Garments("val"), batch_size=8, shuffle=False, num_workers=0)
    model = build_model().to(device)
    optimizer = torch.optim.Adam(model.classifier[-1].parameters(), lr=0.001)
    for _ in range(args.epochs or 1):
        run_batches(model, train, device, args.smoke_test, optimizer)
        run_batches(model, val, device, args.smoke_test)

    if not args.smoke_test:
        torch.save(
            {"head": model.classifier[-1].state_dict(), "labels": LABEL_TO_ID, "weights": WEIGHTS.name},
            ROOT / "ml" / "models" / "classifier_head.pt",
        )


if __name__ == "__main__":
    main()
