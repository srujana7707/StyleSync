"""Compare V1 centre cropping with mean padding on previously seen local images."""

import argparse
import json
from pathlib import Path

import torch
from PIL import Image, ImageDraw, ImageFont
from torchvision.transforms import functional as F

if __package__:
    from . import evaluate_real_world as real
else:
    import evaluate_real_world as real


OUTPUT = real.OUTPUT.parent / "preprocessing" / "replay"


def padded(image, transform):
    width, height = image.size
    size = transform.crop_size[0]
    scale = size / max(width, height)
    w, h = max(1, round(width * scale)), max(1, round(height * scale))
    resized = F.resize(image, [h, w], interpolation=transform.interpolation,
                       antialias=transform.antialias)
    pixels = F.normalize(F.to_tensor(resized), transform.mean, transform.std)
    # Zero in normalised space equals the pretrained weights' per-channel mean.
    canvas = torch.zeros(3, size, size)
    x, y = (size - w) // 2, (size - h) // 2
    canvas[:, y:y+h, x:x+w] = pixels
    return canvas


def preview(sheet, row, tensors, transform):
    mean = torch.tensor(transform.mean)[:, None, None]
    std = torch.tensor(transform.std)[:, None, None]
    for column, tensor in enumerate(tensors):
        rgb = ((tensor * std + mean) * 255).round().clamp(0, 255).byte()
        sheet.paste(F.to_pil_image(rgb), (16 + 240 * column, 68 + 264 * row))


def scores(records, method):
    rows = []
    for record in records:
        labels = [p["label"] for p in record[method]]
        rows.append(dict(csv_row=record["csv_row"], top1_correct=record["actual"] == labels[0],
                         top3_correct=record["actual"] in labels))
    return real.summary(rows)


def read_cases(manifest):
    samples = real.read_samples(manifest, allow_unsupported=True)
    if any(status != "seen" for _, _, _, _, status in samples):
        raise ValueError("This comparison requires previously seen examples only.")
    if all(label == "unsupported" for _, _, label, _, _ in samples):
        raise ValueError("Include at least one supported category.")
    return samples


@torch.inference_mode()
def compare(samples, model, device):
    model.eval()
    transform = real.evaluator.training.WEIGHTS.transforms()
    sheet = Image.new("RGB", (496, 40 + 264 * len(samples)), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=15)
    for x, title in [(16, "A   Centre crop"), (256, "B   Full frame + padding")]:
        draw.text((x, 8), title, fill="#15645e", font=font)
    supported, unsupported = [], []
    for row, (line, path, label, kind, status) in enumerate(samples):
        image = real.read_rgb(path, line)
        tensors = (transform(image), padded(image, transform))
        record = dict(csv_row=line, actual=label, image_type=kind, status=status)
        for method, tensor in zip(("A", "B"), tensors):
            record[method] = real.predict(tensor, model, device, line)
        group = unsupported if label == "unsupported" else supported
        group.append(record)
        draw.text((16, 42 + 264 * row), f"Row {line}   {label}", fill="#172e42", font=font)
        preview(sheet, row, tensors, transform)
    report = dict(model="StyleSync Model V1", epoch=8, device=str(device), notice=real.NOTICE,
                  A="Original centre crop", B="Full frame with mean padding",
                  scores={key: scores(supported, key) for key in ("A", "B")},
                  supported=supported, unsupported=unsupported)
    return report, sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    try:
        cases = read_cases(args.manifest)
        model, _ = real.evaluator.load_model(device)
        report, sheet = compare(cases, model, device)
        OUTPUT.mkdir(parents=True, exist_ok=True)
        sheet.save(OUTPUT / "inputs.png")
        (OUTPUT / "comparison.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(real.NOTICE, report["scores"])


if __name__ == "__main__":
    main()
