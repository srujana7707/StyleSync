"""Render Model V1 charts from aggregate records only. No model or image loading."""
import csv
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "ml/results"
INK, MUTED, RULE = "#162D44", "#475F73", "#DDE6ED"
TEAL, BLUE, PLUM = "#00766F", "#3059AD", "#8B4079"


def read_history():
    lines = (ROOT / "docs/DEVELOPMENT_LOG.md").read_text(encoding="utf-8").splitlines()
    start = lines.index("| Epoch | Validation accuracy | Macro F1 | Training loss | Validation loss |") + 2
    rows = [list(map(float, line.replace("*", "").strip("|").split("|")))
            for line in lines[start:start + 10]]
    if [r[0] for r in rows] != list(range(1, 11)) or any(len(r) != 5 for r in rows):
        raise ValueError("Expected ten complete Day 3 epochs")
    return rows


def read_inputs():
    history = read_history()
    val, test = [json.loads((OUTPUT / f"{split}_metrics.json").read_text(encoding="utf-8"))
                 for split in ("val", "test")]
    if val["labels"] != test["labels"] or (val["split"], test["split"]) != ("val", "test"):
        raise ValueError("Inconsistent reports")
    best = max(history, key=lambda r: r[2])
    if not (val["epoch"] == test["epoch"] == best[0] == 8):
        raise ValueError("Expected Model V1 at epoch 8")
    for i, key in [(1, "accuracy"), (2, "macro_f1"), (4, "loss")]:
        if round(val[key], 6) != best[i]:
            raise ValueError(f"Validation {key} differs from the log")
    with (ROOT / "data/myntra/manifest_with_splits.csv").open(encoding="utf-8-sig", newline="") as f:
        counts = Counter((r["label"], r["split"]) for r in csv.DictReader(f))
    for report in (val, test):
        for label, row in zip(report["labels"], report["confusion"], strict=True):
            if sum(row) != counts[label, report["split"]] or len(row) != len(report["labels"]):
                raise ValueError(f"Unexpected confusion matrix for {label}")
    return history, val, test, counts


@lru_cache
def font(size, bold):
    for name in (("segoeuib.ttf", "DejaVuSans-Bold.ttf") if bold else
                 ("segoeui.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def label(draw, x, y, text, size=24, color=INK, anchor="lm", bold=False):
    draw.text((x, y), str(text), font=font(size, bold), fill=color, anchor=anchor)


def sheet(number, title, subtitle, height=1000):
    image = Image.new("RGB", (1800, height), "white")
    draw = ImageDraw.Draw(image)
    label(draw, 70, 52, "STYLESYNC    /    MODEL V1", 22, TEAL, bold=True)
    label(draw, 1730, 52, f"DAY 4     /     0{number}", 21, MUTED, "rm")
    label(draw, 70, 116, title, 48, bold=True)
    label(draw, 70, 181, subtitle, 26, MUTED)
    draw.line((70, 225, 1730, 225), RULE, 2)
    return image, draw


def save(image, name):
    path = OUTPUT / (name + ".png")
    image.save(path)
    print(path)


def curves(history, loss):
    if loss:
        title = "Training and validation loss"
        series = [(3, "Training", BLUE), (4, "Validation", TEAL)]
        ticks = [i / 100 for i in range(20, 46, 5)]
        note = "Mean cross-entropy per image. Lower values indicate better predictions."
    else:
        title = "Validation accuracy and macro F1"
        series = [(1, "Accuracy", BLUE), (2, "Macro F1", TEAL)]
        ticks = [i / 100 for i in range(82, 93, 2)]
        note = "Accuracy counts every image equally. Macro F1 gives each of the nine categories equal weight."
    image, d = sheet(1 if loss else 2, title, note)

    def y(value):
        return 860 - 500 * (value - ticks[0]) / (ticks[-1] - ticks[0])

    def fmt(value):
        return f"{value:.4f}" if loss else f"{value:.2%}"

    xs = [190 + i * 165 for i in range(10)]
    d.rectangle((xs[7]-43, 330, xs[7]+43, 870), "#EAF4F3")
    for tick in ticks:
        d.line((175, y(tick), 1700, y(tick)), RULE, 2)
        label(d, 145, y(tick), f"{tick:.2f}" if loss else f"{tick:.0%}", 23, MUTED, "rm")
    for i, x in enumerate(xs):
        label(d, x, 902, i+1, 24, TEAL if i == 7 else INK, "mm", i == 7)
    label(d, 930, 958, "Epoch", 23, MUTED, "mm")
    label(d, xs[7], 280, "Selected epoch 8", 24, TEAL, "mm", True)
    for j, (column, name, color) in enumerate(series):
        points = [(x, y(row[column])) for x, row in zip(xs, history)]
        d.line(points, color, 6, joint="curve")
        for i, (x, py) in enumerate(points):
            d.circle((x, py), 13 if i == 7 else 9, color, "white", 2)
        label(d, 190 + j * 450, 280, f"{name} at epoch 8   {fmt(history[7][column])}", 25, color, bold=True)
    save(image, "loss_curves" if loss else "validation_curves")


def display(name):
    return "T-shirts" if name == "Tshirts" else name


def heatmap(test):
    image, d = sheet(3, "Which categories did the model confuse?",
                     "Test images by actual row and predicted column. Counts are printed in each cell.", 1240)
    names = list(map(display, test["labels"]))
    label(d, 75, 288, "Actual", 24, MUTED, bold=True)
    for i, name in enumerate(names):
        label(d, 360+i*160, 288, name, 22, INK, "mm", True)
        label(d, 75, 374+i*88, name, 24, bold=True)
    # Row shares make rare categories visible alongside the 643 T-shirts.
    def shade(share):
        return tuple(round(a+(b-a)*share) for a, b in zip((242,246,250), (0,93,99)))

    for i, row in enumerate(test["confusion"]):
        for j, count in enumerate(row):
            x, y = 360+j*160, 374+i*88
            share = count/sum(row)
            d.rounded_rectangle((x-78, y-42, x+78, y+42), 5, shade(share))
            label(d, x, y, count, 26, "white" if share > .56 else INK, "mm", bool(count))
    label(d, 75, 1172, "Colour shows the percentage of each actual category", 24, MUTED)
    for i in range(5):
        x = 875 + i*180
        d.rectangle((x, 1156, x+45, 1188), shade(i/4))
        label(d, x+57, 1172, f"{i/4:.0%}", 22)
    save(image, "test_confusion_matrix")


def bars(d, x, y, length, fraction, color):
    d.rectangle((x, y-11, x+length, y+11), "#EDF2F6")
    d.rectangle((x, y-11, x+length*fraction, y+11), color)


def scores(val, test, by_class):
    if by_class:
        image, d = sheet(4, "Test performance by category",
                         "Each bar runs from 0 to 100%. Categories are ordered by F1, which balances precision and recall.")
        columns = [("Precision", BLUE), ("Recall", PLUM), ("F1", TEAL)]
        ordered = sorted(test["per_class"].items(), key=lambda item: -item[1]["f1"])
        rows = [(display(name), [data[k.lower()] for k, _ in columns]) for name, data in ordered]
    else:
        image, d = sheet(6, "Validation and held-out test performance",
                         "Each bar runs from 0 to 100%. Top-3 counts a match anywhere among the first three guesses.")
        columns = [("Validation", BLUE), ("Test", TEAL)]
        metrics = [("Top-1 accuracy", "accuracy"), ("Top-3 accuracy", "top3_accuracy"),
                   ("Macro F1", "macro_f1"), ("Weighted F1", "weighted_f1")]
        rows = [(name, [val[key], test[key]]) for name, key in metrics]
    width = 1410 // len(columns)
    for j, (name, color) in enumerate(columns):
        label(d, 325+j*width, 280, name, 26, color, bold=True)
    for i, (name, values) in enumerate(rows):
        y = 357 + i*(71 if by_class else 119)
        label(d, 70, y, name, 25, bold=True)
        for j, value in enumerate(values):
            x = 325+j*width
            bars(d, x, y, width-155, value, columns[j][1])
            label(d, x+width-35, y, f"{value:.2%}", 23, INK, "rm")
    if not by_class:
        d.line((70, 812, 1730, 812), RULE, 2)
        label(d, 70, 892, "Cross-entropy loss  /  lower is better", 26, bold=True)
        for j, data in enumerate((val, test)):
            label(d, 810+450*j, 892, f"{columns[j][0]}   {data['loss']:.6f}", 26, columns[j][1], bold=True)
    save(image, "class_performance" if by_class else "validation_vs_test")


def distribution(counts, names):
    image, d = sheet(5, "Dataset distribution by category",
                     f"{sum(counts.values()):,} catalogue images. Bar length shows the total count across all three splits.")
    splits = ["train", "val", "test"]
    totals = {name: sum(counts[name, s] for s in splits) for name in names}
    for i, heading in enumerate(["Train", "Validation", "Test", "Total"]):
        label(d, 1240+160*i, 278, heading, 23, MUTED, "rm", True)
    for i, name in enumerate(sorted(names, key=totals.get, reverse=True)):
        y = 350+i*71
        label(d, 70, y, display(name), 25, bold=True)
        bars(d, 280, y, 800, totals[name]/max(totals.values()), TEAL)
        for j, value in enumerate([counts[name, s] for s in splits]+[totals[name]]):
            label(d, 1240+160*j, y, f"{value:,}", 24, INK, "rm", j == 3)
    save(image, "dataset_distribution")


def main():
    history, val, test, counts = read_inputs()
    curves(history, True)
    curves(history, False)
    heatmap(test)
    scores(val, test, True)
    distribution(counts, test["labels"])
    scores(val, test, False)


if __name__ == "__main__":
    main()
