"""Read-only Model V1 endpoints. Classification never saves a garment."""

from fastapi import APIRouter, HTTPException, UploadFile

from ..services import classifier, images


router = APIRouter()
MODEL_VERSION = "v1"


@router.get("/model/status")
def model_status():
    return {"model_version": MODEL_VERSION, "status": classifier.load_status()}


@router.get("/categories")
def categories():
    return {
        "categories": [
            {"class_id": index, "label": label}
            for index, label in enumerate(classifier.LABELS)
        ],
        "manual_categories": ["Other"],
    }


@router.post(
    "/classify",
    # Allow multipart framing in addition to the exact file limit below.
    max_body_size=images.MAX_BYTES + 64 * 1024,
    form_limits={"max_files": 1, "max_fields": 0},
)
def classify(file: UploadFile):
    """FastAPI runs this synchronous handler in a worker thread."""
    try:
        with images.decode_image(file.file.read(images.MAX_BYTES + 1)) as image:
            predictions = classifier.predict(image)
    except images.ImageTooLarge as error:
        raise HTTPException(413, str(error)) from None
    except images.UnsupportedImage as error:
        raise HTTPException(415, str(error)) from None
    except images.InvalidImage as error:
        raise HTTPException(400, str(error)) from None
    except classifier.ClassifierUnavailable:
        raise HTTPException(503, "Classification unavailable. Please enter the category manually.") from None
    return {
        "model_version": MODEL_VERSION,
        "predictions": predictions,
        "requires_confirmation": True,
    }
