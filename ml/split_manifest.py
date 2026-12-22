"""Create reproducible Myntra splits without separating identical files."""

import csv
import hashlib
import random
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SEED = 42
SPLITS = ("train", "val", "test")
LABELS = (
    "Tshirts", "Shirts", "Kurtas", "Tops", "Jeans",
    "Shorts", "Dresses", "Sarees", "Sweatshirts",
)
GENDERS = ("Men", "Women", "Unisex")


def group_images(rows, root):
    ids = Counter(row["product_id"] for row in rows)
    duplicates = [key for key, count in ids.items() if count > 1]
    if duplicates:
        raise ValueError(f"Duplicate product IDs: {duplicates[:10]}")

    # Group across the whole catalogue, even if identical files have different labels.
    by_digest = defaultdict(list)
    for row in rows:
        path = root / row["image_path"]
        with path.open("rb") as image:
            digest = hashlib.file_digest(image, "sha256").digest()
        by_digest[digest].append(row)
    return list(by_digest.values())


def assign_splits(rows, groups):
    remaining = {}
    for label, total in Counter(row["label"] for row in rows).items():
        holdout = max(1, round(total / 10))
        remaining[label] = {"train": total - 2 * holdout, "val": holdout, "test": holdout}

    # Place larger groups first. Shuffling randomizes groups of the same size.
    random.Random(SEED).shuffle(groups)
    groups.sort(key=len, reverse=True)
    for group in groups:
        # Choose the split that still needs the most rows of these labels.
        def needed(split):
            return sum(remaining[row["label"]][split] for row in group)

        split = max(SPLITS, key=needed)
        for row in group:
            row["split"] = split
            remaining[row["label"]][split] -= 1


def verify(rows, groups):
    assigned = Counter(row["product_id"] for group in groups for row in group)
    if assigned != Counter(row["product_id"] for row in rows):
        raise ValueError("Each input row must be assigned exactly once.")
    for group in groups:
        if len({row["split"] for row in group}) != 1:
            raise ValueError("Identical files span multiple splits.")
    if any(row.get("split") not in SPLITS or row["gender"] not in GENDERS for row in rows):
        raise ValueError("Unexpected split or catalogue gender.")
    for split in SPLITS:
        labels = {row["label"] for row in rows if row["split"] == split}
        if labels != set(LABELS):
            raise ValueError(f"{split} must contain all nine labels. Found {sorted(labels)}")


def print_counts(rows):
    for split in SPLITS:
        counts = Counter(
            (row["label"], row["gender"]) for row in rows if row["split"] == split
        )
        print(f"\n{split}: {sum(counts.values())}")
        print(f"{'Label':<14} {'Men':>6} {'Women':>6} {'Unisex':>6} {'Total':>6}")
        for label in LABELS:
            men, women, unisex = [counts[label, gender] for gender in GENDERS]
            print(f"{label:<14} {men:6} {women:6} {unisex:6} {men + women + unisex:6}")


def main():
    dataset = ROOT / "data" / "myntra"
    with (dataset / "manifest.csv").open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        columns = reader.fieldnames + ["split"]
        rows = list(reader)

    groups = group_images(rows, ROOT)
    assign_splits(rows, groups)
    verify(rows, groups)

    with (dataset / "manifest_with_splits.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Verified {len(rows)} unique product IDs, each assigned once.")
    print("Groups of identical files:", sum(len(group) > 1 for group in groups))
    print("Extra copies:", len(rows) - len(groups))
    print_counts(rows)


if __name__ == "__main__":
    main()
