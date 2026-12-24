"""Exercise the wardrobe API using only generated images and temporary storage."""

import sqlite3
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx
from PIL import Image

from backend.app.database import transaction
from backend.app.main import app
from backend.app.repositories import garments
from backend.app.routes.garments import get_wardrobe
from backend.app.services import classifier
from backend.app.services.wardrobe import Wardrobe


ENTRY = {"category": "Jeans", "ownership_status": "owned", "confirmed": True}


def picture(fmt="PNG"):
    stream = BytesIO()
    Image.new("RGB", (40, 60), "blue").save(stream, fmt)
    return stream.getvalue()


class WardrobeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.db = root / "test.db"
        self.uploads = root / "uploads"
        self.store = Wardrobe(self.db, self.uploads)
        self.enterContext(patch.dict(app.dependency_overrides, {get_wardrobe: lambda: self.store}))
        self.predict = self.enterContext(patch.object(
            classifier, "predict", side_effect=classifier.ClassifierUnavailable("offline")
        ))
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://local"
        ))

    async def upload(self, content, **changes):
        fields = ENTRY | {"confirmed": "true", "entry_method": "photo"} | changes
        return await self.client.post("/garments", data=fields, files={
            "file": ("../../private.jpg", content, "image/jpeg")
        })

    def assert_empty(self):
        self.assertEqual(self.store.list_all(), [])
        self.assertEqual(list(self.uploads.glob("*")), [])

    async def test_manual_persistence_without_classifier(self):
        fields = ENTRY | {"price": "1250.50", "color": "Blue", "size": "M",
                          "material": "Cotton", "pattern": "Solid", "fit": "Relaxed",
                          "sleeve": "None", "length": "Full", "occasion": "College",
                          "comfort": "Soft", "season": "Summer"}
        result = await self.client.post("/garments", json=fields)
        self.assertEqual(result.status_code, 201, result.text)
        record = result.json()
        self.assertEqual(record["entry_method"], "manual")
        self.assertIsNone(record["image_url"])
        self.assertEqual(record["price"], 1250.5)
        self.assertNotIn("confirmed", record)
        self.store = Wardrobe(self.db, self.uploads)
        self.assertEqual((await self.client.get("/garments/1")).json(), record)
        self.assertEqual((await self.client.get("/garments")).json(), [record])
        self.assertEqual((await self.client.get("/garments/1/image")).status_code, 404)
        self.assertFalse(self.uploads.exists())
        self.predict.assert_not_called()

    async def test_all_model_categories_and_documented_inputs(self):
        schema = (await self.client.get("/openapi.json")).json()
        inputs = schema["paths"]["/garments"]["post"]["requestBody"]["content"]
        self.assertEqual(set(inputs), {"application/json", "multipart/form-data"})
        for label in classifier.LABELS:
            result = await self.client.post("/garments", json=ENTRY | {"category": label})
            self.assertEqual(result.status_code, 201)
            self.assertEqual(result.json()["category"], label)
        self.assertEqual(len(self.store.list_all()), 9)
        self.predict.assert_not_called()

    async def test_classification_then_corrected_screenshot(self):
        self.predict.side_effect = None
        self.predict.return_value = [
            {"class_id": i, "label": classifier.LABELS[i], "score": score}
            for i, score in enumerate([0.5, 0.3, 0.15])
        ]
        image = picture()
        response = await self.client.post("/classify", files={"file": ("x.png", image)})
        self.assertEqual(response.status_code, 200)
        self.assert_empty()
        result = await self.upload(image, entry_method="screenshot",
                                   ownership_status="considering_purchase")
        self.assertEqual(result.status_code, 201, result.text)
        record = result.json()
        self.assertEqual(record["category"], "Jeans")
        self.assertEqual(record["ownership_status"], "considering_purchase")
        for key in ("color", "size", "material", "price"):
            self.assertIsNone(record[key])
        self.predict.assert_called_once()
        self.assertNotIn("image_path", record)
        files = list(self.uploads.iterdir())
        self.assertEqual(len(files), 1)
        self.assertRegex(files[0].name, r"^[0-9a-f]{32}\.png$")
        self.store = Wardrobe(self.db, self.uploads)
        response = await self.client.get(record["image_url"])
        self.assertEqual(response.headers["content-type"], "image/png")
        self.assertEqual(response.content, image)

    async def test_confirmation_and_invalid_fields(self):
        invalid = [
            {"category": "Jeans", "ownership_status": "owned"},
            ENTRY | {"confirmed": False}, ENTRY | {"confirmed": 1},
            ENTRY | {"category": "Other"}, ENTRY | {"category": "Other", "custom_category": "  "},
            ENTRY | {"custom_category": "Joggers"}, ENTRY | {"category": "Joggers"},
            ENTRY | {"ownership_status": "sold"}, ENTRY | {"entry_method": "unknown"},
            ENTRY | {"price": -1}, ENTRY | {"price": "5.999"}, ENTRY | {"image_path": "../x"},
        ]
        for fields in invalid:
            with self.subTest(fields=fields):
                self.assertEqual((await self.client.post("/garments", json=fields)).status_code, 422)
        self.assertEqual((await self.upload(picture(), confirmed="false")).status_code, 422)
        self.assertEqual((await self.upload(b"fake")).status_code, 415)
        self.assertEqual((await self.upload(picture()[:-20])).status_code, 400)
        self.assert_empty()

    async def test_other_and_partial_edits(self):
        response = await self.client.post("/garments", json=ENTRY | {
            "category": "Other", "custom_category": "Joggers"
        })
        self.assertEqual(response.json()["custom_category"], "Joggers")
        for changes in ({}, {"custom_category": ""}, {"id": 3}, {"category": None},
                        {"image_path": "../x"}, {"confirmed": True}):
            self.assertEqual((await self.client.patch("/garments/1", json=changes)).status_code, 422)
        text = "O'Brien's'; DROP TABLE garments; --"
        edited = await self.client.patch("/garments/1", json={"color": text, "price": 0})
        self.assertEqual(edited.json()["custom_category"], "Joggers")
        self.assertEqual(edited.json()["color"], text)
        changed = await self.client.patch("/garments/1", json={"category": "Kurtas", "color": None})
        self.assertIsNone(changed.json()["custom_category"])
        self.assertIsNone(changed.json()["color"])
        self.assertEqual(changed.json()["price"], 0)
        self.assertEqual((await self.client.get("/garments/1")).json()["category"], "Kurtas")

    async def test_manual_image_delete_and_missing_ids(self):
        image = picture("JPEG")
        saved = await self.upload(image, entry_method="manual")
        self.assertEqual(saved.status_code, 201)
        self.assertEqual((await self.client.get("/garments/1/image")).content, image)
        self.assertEqual((await self.client.delete("/garments/1")).status_code, 204)
        self.assert_empty()
        self.assertEqual((await self.client.delete("/garments/1")).status_code, 404)
        self.assertEqual((await self.client.get("/garments/1")).status_code, 404)
        self.assertEqual((await self.client.get("/garments/1/image")).status_code, 404)
        self.assertEqual((await self.client.patch("/garments/1", json={"size": "M"})).status_code, 404)
        self.predict.assert_not_called()

    async def test_insert_failure_cleans_image(self):
        with patch.object(garments, "insert", side_effect=sqlite3.OperationalError("disk full")):
            response = await self.upload(picture())
        self.assertEqual(response.status_code, 500)
        self.assert_empty()

    async def test_file_write_failure_and_successful_retry(self):
        with patch.object(Path, "open", side_effect=PermissionError):
            response = await self.upload(picture())
        self.assertEqual(response.status_code, 500)
        self.assert_empty()
        self.assertEqual((await self.upload(picture())).status_code, 201)
        self.assertEqual(len(self.store.list_all()), 1)

    async def test_unlink_failure_rolls_back_delete(self):
        image = picture()
        await self.upload(image)
        with patch.object(Path, "unlink", side_effect=PermissionError):
            self.assertEqual((await self.client.delete("/garments/1")).status_code, 500)
        self.assertEqual((await self.client.get("/garments/1/image")).content, image)

    async def test_commit_failure_restores_deleted_image(self):
        image = picture()
        await self.upload(image)
        # An active SQLite reader prevents the writer committing after unlink.
        with transaction(self.db) as reader:
            reader.execute("BEGIN")
            reader.execute("SELECT * FROM garments").fetchall()
            connect = sqlite3.connect
            with patch("sqlite3.connect", side_effect=lambda path: connect(path, timeout=0)):
                self.assertEqual((await self.client.delete("/garments/1")).status_code, 500)
        self.assertEqual((await self.client.get("/garments/1/image")).content, image)

    async def test_tampered_path_cannot_read_or_delete_outside_uploads(self):
        await self.client.post("/garments", json=ENTRY)
        with transaction(self.db, write=True) as db:
            db.execute("UPDATE garments SET image_path = ?", ("../test.db",))
        self.assertEqual((await self.client.get("/garments/1/image")).status_code, 500)
        self.assertEqual((await self.client.delete("/garments/1")).status_code, 500)
        self.assertEqual(len(self.store.list_all()), 1)
