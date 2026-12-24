"""Local wardrobe API. Only a confirmed POST can store an image."""

import sqlite3
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path as PathParam, Request, Response
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from ..repositories.garments import NotFound
from ..schemas import CreateGarment
from ..services import images
from ..services.wardrobe import Wardrobe


router = APIRouter(prefix="/garments", tags=["Wardrobe"])
ROOT = Path(__file__).resolve().parents[2]
GarmentId = Annotated[int, PathParam(gt=0, le=2**63 - 1)]


@contextmanager
def api_errors():
    try:
        yield
    except NotFound:
        raise HTTPException(404, "Garment or image not found.") from None
    except images.ImageTooLarge as error:
        raise HTTPException(413, str(error)) from None
    except images.UnsupportedImage as error:
        raise HTTPException(415, str(error)) from None
    except images.InvalidImage as error:
        raise HTTPException(400, str(error)) from None
    except ValidationError as error:
        # Omit user-supplied values and file contents from errors.
        raise HTTPException(422, [
            {"field": item["loc"], "message": item["msg"]} for item in error.errors()
        ]) from None
    except (sqlite3.Error, OSError):
        raise HTTPException(500, "Wardrobe storage operation failed.") from None


@lru_cache
def get_wardrobe():
    # Initialize lazily so classification alone never creates a database.
    with api_errors():
        return Wardrobe(ROOT / "stylesync.db", ROOT / "uploads")


Store = Annotated[Wardrobe, Depends(get_wardrobe)]


def public(record):
    name = record.pop("image_path")
    record["image_url"] = f"/garments/{record['id']}/image" if name else None
    return record


async def read_entry(request):
    media_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if media_type == "application/json":
        return CreateGarment.model_validate_json(await request.body()), None
    if media_type != "multipart/form-data":
        raise HTTPException(415, "Use JSON or multipart form data.")

    async with request.form(max_files=1, max_fields=24, max_part_size=4096) as form:
        if len(form.multi_items()) != len(form):
            raise HTTPException(422, "Duplicate fields are not allowed.")
        fields = dict(form)
        file = fields.pop("file", None)
        if fields.get("confirmed") == "true":
            fields["confirmed"] = True
        garment = CreateGarment.model_validate(fields)
        if file is None:
            return garment, None
        if not isinstance(file, UploadFile):
            raise HTTPException(422, "Expected a file upload.")
        return garment, await file.read(images.MAX_BYTES + 1)


def entry_documentation():
    # Parsing both encodings by hand means FastAPI cannot infer the Swagger form.
    schema = CreateGarment.model_json_schema()
    multipart = schema | {"properties": {
        **schema["properties"], "file": {"type": "string", "format": "binary"}
    }}
    return {"requestBody": {"required": True, "content": {
        "application/json": {"schema": schema},
        "multipart/form-data": {"schema": multipart},
    }}}


@router.post("", status_code=201, max_body_size=images.MAX_BYTES + 64 * 1024,
             openapi_extra=entry_documentation())
async def create_garment(request: Request, store: Store):
    """Send JSON or multipart garment fields with confirmed=true and an optional file."""
    with api_errors():
        garment, content = await read_entry(request)
        return public(await run_in_threadpool(store.create, garment, content))


@router.get("")
def list_garments(store: Store):
    with api_errors():
        return [public(record) for record in store.list_all()]


@router.get("/{id}")
def get_garment(id: GarmentId, store: Store):
    with api_errors():
        return public(store.get(id))


@router.patch("/{id}", max_body_size=64 * 1024)
def edit_garment(id: GarmentId, changes: dict, store: Store):
    if not changes:
        raise HTTPException(422, "Provide at least one garment field.")
    with api_errors():
        return public(store.update(id, changes))


@router.delete("/{id}", status_code=204)
def delete_garment(id: GarmentId, store: Store):
    with api_errors():
        store.delete(id)
    return Response(status_code=204)


@router.get("/{id}/image")
def garment_image(id: GarmentId, store: Store):
    with api_errors():
        content, media_type = store.image(id)
    return Response(content, media_type=media_type,
                    headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
