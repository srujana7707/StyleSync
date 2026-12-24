"""Coordinate SQLite transactions with request-confirmed local images."""

import re
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

from ..database import initialize, transaction
from ..repositories import garments
from ..schemas import CreateGarment
from .images import decode_image


class Wardrobe:
    def __init__(self, database: Path, uploads: Path):
        self.database = database
        self.uploads = uploads
        initialize(database)

    def _path(self, name):
        if not re.fullmatch(r"[a-f0-9]{32}\.(jpg|png)", name):
            raise OSError("Invalid stored filename")
        path = self.uploads / name
        if path.is_symlink() or path.resolve().parent != self.uploads.parent.resolve() / self.uploads.name:
            raise OSError("Invalid image location")
        return path

    def create(self, garment: CreateGarment, content: bytes | None):
        name = None
        if content is not None:
            with decode_image(content) as image:
                extension = "jpg" if image.format == "JPEG" else "png"
            name = f"{uuid4().hex}.{extension}"

        # Keep the undo action until SQLite commits, including partial writes.
        with ExitStack() as undo:
            with transaction(self.database, write=True) as db:
                if name:
                    self.uploads.mkdir(exist_ok=True)
                    path = self._path(name)
                    with path.open("xb") as target:
                        undo.callback(path.unlink, missing_ok=True)
                        target.write(content)
                record = garments.insert(db, garment, name)
            undo.pop_all()
        return record

    def list_all(self):
        with transaction(self.database) as db:
            return garments.list_all(db)

    def get(self, garment_id):
        with transaction(self.database) as db:
            return garments.get(db, garment_id)

    def update(self, garment_id, changes):
        with transaction(self.database, write=True) as db:
            return garments.update(db, garment_id, changes)

    def image(self, garment_id):
        name = self.get(garment_id)["image_path"]
        if not name:
            raise garments.NotFound
        try:
            content = self._path(name).read_bytes()
        except FileNotFoundError:
            raise garments.NotFound from None
        return content, "image/png" if name.endswith(".png") else "image/jpeg"

    def delete(self, garment_id):
        with ExitStack() as undo:
            with transaction(self.database, write=True) as db:
                name = garments.get(db, garment_id)["image_path"]
                garments.delete(db, garment_id)
                if name:
                    path = self._path(name)
                    # A file is at most 10 MiB. Restore it if the SQL commit fails.
                    try:
                        content = path.read_bytes()
                        path.unlink()
                    except FileNotFoundError:
                        pass  # Allow removal of a record whose image is already gone.
                    else:
                        undo.callback(path.write_bytes, content)
            undo.pop_all()
