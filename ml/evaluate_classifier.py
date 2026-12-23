"""Evaluate the frozen Day 3 checkpoint locally. Defaults to validation."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import torch
from torch.utils.data import DataLoader

if __package__:
    from . import train_classifier as training
else:
    import train_classifier as training


ML_DIR = Path(__file__).resolve().parent
LABELS = sorted(training.LABEL_TO_ID, key=training.LABEL_TO_ID.get)


def check_split(split, confirm_test):
    if split not in ("val", "test"):
        raise ValueError("Choose val or test.")
    if split == "test" and not confirm_test:
        raise ValueError("Held-out evaluation requires --split test and --confirm-test.")
    if split != "test" and confirm_test:
        raise ValueError("--confirm-test requires --split test.")


class EvaluationGarments(training.Garments):
    """Reuse the training loader's RGB conversion and pretrained transforms."""

    def __init__(self, split="val", *, confirm_test=False, manifest=training.MANIFEST):
        check_split(split, confirm_test)
        if split == "val":
            super().__init__(split, manifest)
            return

        # Only this evaluator may select held-out rows.
        with manifest.open(encoding="utf-8-sig", newline="") as source:
            self.samples = [
                (training.ROOT / row["image_path"], training.LABEL_TO_ID[row["label"]])
                for row in csv.DictReader(source) if row["split"] == "test"
            ]
        if not self.samples:
            raise ValueError("No samples for test")
        self.transform = training.WEIGHTS.transforms()


def check_checkpoint(checkpoint):
    if checkpoint["epoch"] != 8:
        raise ValueError("Expected the Day 3 epoch 8 checkpoint.")
    if checkpoint["labels"] != training.LABEL_TO_ID:
        raise ValueError("Checkpoint class mapping differs from training.")
    if checkpoint["weights"] != training.WEIGHTS.name:
        raise ValueError("Pretrained weights version differs from training.")


def load_model(device):
    checkpoint = torch.load(ML_DIR / "models" / "classifier_head.pt",
                            map_location="cpu", weights_only=True)
    check_checkpoint(checkpoint)
    # Verify the local cache before calling torchvision, which otherwise downloads weights.
    filename = training.WEIGHTS.url.rsplit("/", 1)[-1]
    cached = Path(torch.hub.get_dir()) / "checkpoints" / filename
    with cached.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if not digest.startswith(cached.stem.split("-")[-1]):
        raise ValueError("Cached pretrained weights failed verification.")
    model = training.build_model()
    model.classifier[-1].load_state_dict(checkpoint["head"])
    return model.to(device).eval(), checkpoint


def summarize(matrix, loss_sum, top3_hits, labels):
    actual = matrix.sum(1)
    predicted = matrix.sum(0)
    correct = matrix.diag().double()
    total = actual.sum().item()
    if not total:
        raise ValueError("Cannot evaluate an empty dataset.")
    # A class with no predictions gets zero precision, and likewise for missing examples.
    precision = correct / predicted.clamp_min(1)
    recall = correct / actual.clamp_min(1)
    f1 = 2 * correct / (actual + predicted).clamp_min(1)
    return {
        "count": total,
        "accuracy": correct.sum().item() / total,
        "loss": loss_sum / total,
        "macro_f1": f1.mean().item(),
        "weighted_f1": (f1 * actual).sum().item() / total,
        "top3_accuracy": top3_hits / total,
        "labels": labels,
        "per_class": {
            name: {"support": actual[i].item(), "precision": precision[i].item(),
                   "recall": recall[i].item(), "f1": f1[i].item()}
            for i, name in enumerate(labels)
        },
        "confusion": matrix.tolist(),
    }


@torch.inference_mode()
def evaluate(model, loader, device, labels=LABELS):
    model.eval()
    size = len(labels)
    matrix = torch.zeros(size, size, dtype=torch.long)
    loss_sum = 0.0
    top3_hits = 0
    for images, targets in loader:
        logits = model(images.to(device))
        targets = targets.to(device)
        loss = torch.nn.functional.cross_entropy(logits, targets, reduction="sum")
        if not torch.isfinite(loss):
            raise ValueError("Non-finite evaluation loss.")
        loss_sum += loss.item()
        top3 = logits.topk(3, dim=1).indices
        top3_hits += (top3 == targets[:, None]).any(1).sum().item()
        # Rows are actual classes and columns are predictions, matching Day 3.
        pairs = targets * size + logits.argmax(1)
        matrix += torch.bincount(pairs.cpu(), minlength=size**2).reshape_as(matrix)
    return summarize(matrix, loss_sum, top3_hits, labels)


def verify_validation(results, checkpoint):
    for metric in ("accuracy", "macro_f1"):
        if not math.isclose(results[metric], checkpoint[metric], abs_tol=1e-9):
            raise ValueError(f"{metric} differs: {results[metric]} vs {checkpoint[metric]}")
    if results["confusion"] != checkpoint["confusion"]:
        raise ValueError("Validation confusion matrix differs from the checkpoint.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--confirm-test", action="store_true",
                        help="Explicitly allow evaluation on the held-out test split")
    args = parser.parse_args()
    try:
        check_split(args.split, args.confirm_test)
    except ValueError as error:
        parser.error(str(error))

    output = ML_DIR / "results" / f"{args.split}_metrics.json"
    if args.split == "test" and output.exists():
        parser.error("The final Model V1 test report already exists. Read the saved report.")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        torch.set_num_threads(1)
    dataset = EvaluationGarments(args.split, confirm_test=args.confirm_test)
    model, checkpoint = load_model(device)
    print(f"Evaluating {len(dataset)} {args.split} images on {device}")
    results = evaluate(model, DataLoader(dataset, batch_size=64), device)
    results.update(split=args.split, epoch=checkpoint["epoch"], device=str(device))
    if args.split == "val":
        verify_validation(results, checkpoint)
        print("Accuracy, macro F1 and confusion matrix match epoch 8.")
    output.parent.mkdir(exist_ok=True)
    report = json.dumps(results, indent=2, allow_nan=False)
    with output.open("x" if args.split == "test" else "w", encoding="utf-8") as target:
        target.write(report + "\n")
    print(report)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
