"""Evaluate a private, manually labelled CSV separately from the Myntra benchmark."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import torch
from PIL import Image

if __package__:
    from . import evaluate_classifier as evaluator
else:
    import evaluate_classifier as evaluator


ROOT = evaluator.training.ROOT
PRIVATE = ROOT / "data" / "real_world"
OUTPUT = ROOT / "ml" / "results" / "real_world.json"
FIELDS = ("image_path", "label", "image_type", "status")
NOTICE = "Exploratory sample only. Not statistically representative or part of the Myntra benchmark."


def local_path(path):
    if str(path).startswith(("//", "\\\\")):
        raise ValueError("Use local files, not network shares.")
    path = path.resolve()
    if path.is_relative_to(ROOT) and not path.is_relative_to(PRIVATE):
        raise ValueError("Inside this project, keep real-world inputs under data/real_world/.")
    return path


def read_samples(manifest, *, allow_unsupported=False):
    manifest = local_path(manifest)
    samples = []
    hashes = {}
    with manifest.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Expected CSV header " + ",".join(FIELDS))
        for line, row in enumerate(reader, 2):
            if None in row or not all((row[k] or "").strip() for k in FIELDS):
                raise ValueError(f"Row {line} needs exactly four non-empty fields.")
            name, label, kind, status = (row[k].strip() for k in FIELDS)
            excluded = allow_unsupported and label == "unsupported"
            if (label not in evaluator.LABELS and not excluded) or status not in ("fresh", "seen"):
                raise ValueError(f"Row {line} needs a Model V1 label and status fresh or seen.")
            path = local_path(manifest.parent / name)
            try:
                with path.open("rb") as file:
                    digest = hashlib.file_digest(file, "sha256").digest()
            except OSError:
                raise ValueError(f"Cannot read image on row {line}.") from None
            if digest in hashes:
                raise ValueError(f"Rows {hashes[digest]} and {line} contain identical files.")
            hashes[digest] = line
            samples.append((line, path, label, kind, status))
    if not samples:
        raise ValueError("Add at least one labelled photo to the CSV.")
    return samples


def summary(rows):
    count = len(rows)
    return {
        "count": count,
        "top1_accuracy": sum(r["top1_correct"] for r in rows) / count if count else None,
        "top3_accuracy": sum(r["top3_correct"] for r in rows) / count if count else None,
        "incorrect_top1_rows": [r["csv_row"] for r in rows if not r["top1_correct"]],
        "missed_top3_rows": [r["csv_row"] for r in rows if not r["top3_correct"]],
    }


def read_rgb(path, line):
    try:
        with Image.open(path) as image:
            return image.convert("RGB")
    except (OSError, Image.DecompressionBombError):
        raise ValueError(f"Invalid image on row {line}.") from None


@torch.inference_mode()
def predict(tensor, model, device, line):
    logits = model(tensor.unsqueeze(0).to(device))
    if not torch.isfinite(logits).all():
        raise ValueError(f"Non-finite model output for row {line}.")
    scores, indices = logits[0].softmax(0).topk(3)
    return [{"label": evaluator.LABELS[i], "confidence": score}
            for i, score in zip(indices.tolist(), scores.tolist())]


@torch.inference_mode()
def evaluate(samples, model, device):
    model.eval()
    transform = evaluator.training.WEIGHTS.transforms()
    rows = []
    for line, path, label, kind, status in samples:
        tensor = transform(read_rgb(path, line))
        guesses = predict(tensor, model, device, line)
        # CSV row numbers let the owner find errors without exporting private paths.
        rows.append(dict(csv_row=line, actual=label, image_type=kind, status=status,
                         predictions=guesses, top1_correct=guesses[0]["label"] == label,
                         top3_correct=any(g["label"] == label for g in guesses)))
    return {
        "notice": NOTICE, "model": "StyleSync Model V1", "epoch": 8,
        "overall": summary(rows),
        "by_status": {s: summary([r for r in rows if r["status"] == s])
                      for s in ("fresh", "seen")},
        "images": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, nargs="?", default=PRIVATE / "labels.csv")
    args = parser.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    try:
        samples = read_samples(args.manifest)
        model, _ = evaluator.load_model(device)
        report = evaluate(samples, model, device)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    report_text = json.dumps(report, indent=2, allow_nan=False)
    OUTPUT.write_text(report_text + "\n", encoding="utf-8")
    print(NOTICE, report["overall"])
    print(f"Saved {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
