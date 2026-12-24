"""Local, single-image inference for StyleSync Model V1."""

import hashlib
from io import BytesIO
from pathlib import Path
from threading import Lock

import torch
from PIL import Image
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

from ml.train_classifier import LABEL_TO_ID


WEIGHTS = MobileNet_V3_Small_Weights.IMAGENET1K_V1
TRANSFORM = WEIGHTS.transforms()
LABELS = tuple(sorted(LABEL_TO_ID, key=LABEL_TO_ID.get))
HEAD = Path(__file__).resolve().parents[3] / "ml" / "models" / "classifier_head.pt"
HEAD_SHA256 = "17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac"
BACKBONE_SHA256 = "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"


class ClassifierUnavailable(RuntimeError):
    """The caller can offer manual entry when V1 cannot provide suggestions."""


def _read_verified(path, expected_hash):
    try:
        content = path.read_bytes()
    except OSError as error:
        raise ClassifierUnavailable(f"Missing or unreadable {path.name}") from error
    if hashlib.sha256(content).hexdigest() != expected_hash:
        raise ClassifierUnavailable(f"Checksum mismatch for {path.name}")
    return torch.load(BytesIO(content), map_location="cpu", weights_only=True)


def _load_model(device):
    checkpoint = _read_verified(HEAD, HEAD_SHA256)
    if (checkpoint["epoch"] != 8 or checkpoint["labels"] != LABEL_TO_ID
            or checkpoint["weights"] != WEIGHTS.name):
        raise ClassifierUnavailable("Checkpoint metadata does not match Model V1")

    filename = WEIGHTS.url.rsplit("/", 1)[-1]
    cached = Path(torch.hub.get_dir()) / "checkpoints" / filename
    backbone = _read_verified(cached, BACKBONE_SHA256)
    # Never ask torchvision to fetch weights, even if the cache disappears.
    model = mobilenet_v3_small(weights=None)
    model.load_state_dict(backbone)
    model.classifier[-1] = torch.nn.Linear(model.classifier[-1].in_features, len(LABELS))
    model.classifier[-1].load_state_dict(checkpoint["head"])
    return model.requires_grad_(False).to(device).eval()


_runtime = None
_load_failed = False
_load_lock = Lock()


def load_status():
    """Report the last load outcome without reading weights or waiting on the lock."""
    if _runtime is not None:
        return "loaded"
    return "unavailable" if _load_failed else "not_loaded"


def _get_runtime():
    global _runtime, _load_failed
    # Concurrent first calls must share one model. A failed load can be retried.
    with _load_lock:
        if _runtime is None:
            device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            try:
                _runtime = (_load_model(device), device)
            except ClassifierUnavailable:
                _load_failed = True
                raise
            except (RuntimeError, ValueError, KeyError, TypeError) as error:
                _load_failed = True
                raise ClassifierUnavailable("Could not initialise Model V1") from error
        return _runtime


@torch.inference_mode()
def predict(image: Image.Image) -> list[dict]:
    """Return the three highest softmax scores for one decoded image."""
    model, device = _get_runtime()
    try:
        tensor = TRANSFORM(image.convert("RGB")).unsqueeze(0)
        logits = model(tensor.to(device))
        if logits.shape != (1, len(LABELS)) or not torch.isfinite(logits).all():
            raise ClassifierUnavailable("Invalid Model V1 output")
        scores, indices = logits[0].softmax(0).topk(3)
        return [
            {"class_id": index, "label": LABELS[index], "score": score}
            for index, score in zip(indices.tolist(), scores.tolist())
        ]
    except ClassifierUnavailable:
        raise
    except RuntimeError as error:
        # A device can fail after a successful load. Keep the service retryable.
        raise ClassifierUnavailable("Model V1 prediction failed") from error
