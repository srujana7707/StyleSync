"""Build a CSV of decodable Myntra images for StyleSync."""

import csv
from collections import Counter
from pathlib import Path

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]
GENDERS = ("Men", "Women", "Unisex")
LABELS = (
    "Tshirts", "Shirts", "Kurtas", "Tops", "Jeans",
    "Shorts", "Dresses", "Sarees", "Sweatshirts",
)


def matches_filters(row):
    return (
        row["masterCategory"] == "Apparel"
        and row["gender"] in GENDERS
        and row["articleType"] in LABELS
    )


def build_manifest(root):
    dataset = root / "data" / "myntra"
    labels = Counter()
    genders = Counter()
    missing = 0
    unreadable = 0

    with (
        (dataset / "styles.csv").open(encoding="utf-8-sig", newline="") as source,
        (dataset / "manifest.csv").open("w", encoding="utf-8", newline="") as output,
    ):
        writer = csv.writer(output)
        writer.writerow(["product_id", "image_path", "label", "gender"])

        for row in csv.DictReader(source):
            if not matches_filters(row):
                continue

            product_id = row["id"]
            path = dataset / "images" / f"{product_id}.jpg"
            try:
                with Image.open(path) as image:
                    # Opening reads the header. Loading also decodes the pixels.
                    image.load()
            except FileNotFoundError:
                missing += 1
                continue
            except (OSError, ValueError, Image.DecompressionBombError):
                unreadable += 1
                continue

            label = row["articleType"]
            gender = row["gender"]
            writer.writerow([product_id, path.relative_to(root).as_posix(), label, gender])
            labels[label] += 1
            genders[gender] += 1

    return labels, genders, missing, unreadable


if __name__ == "__main__":
    labels, genders, missing, unreadable = build_manifest(PROJECT_ROOT)
    print("Valid images:", sum(labels.values()))
    for label in LABELS:
        print(label, labels[label])
    for gender in GENDERS:
        print(gender, genders[gender])
    print("Missing:", missing)
    print("Unreadable:", unreadable)
