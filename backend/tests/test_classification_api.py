"""Exercise the ASGI app in memory with generated files and controlled predictions."""

import threading
import unittest
from io import BytesIO
from unittest.mock import patch

import httpx
from PIL import Image

from backend.app.main import app
from backend.app.services import classifier
from backend.app.services.images import MAX_BYTES


def encoded(fmt="PNG", size=(32, 48)):
    stream = BytesIO()
    with Image.new("L", size, 123) as image:
        image.save(stream, fmt)
    return stream.getvalue()


class ClassificationApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://local"
        ))
        self.enterContext(patch.object(classifier, "_runtime", None))
        self.enterContext(patch.object(classifier, "_load_failed", False))
        self.load = self.enterContext(patch.object(classifier, "_load_model"))
        self.results = [
            {"class_id": 4, "label": "Jeans", "score": 0.6},
            {"class_id": 5, "label": "Shorts", "score": 0.2},
            {"class_id": 7, "label": "Sarees", "score": 0.1},
        ]
        self.predict = self.enterContext(patch.object(classifier, "predict", return_value=self.results))

    async def upload(self, content, name="test.png", mime="image/png"):
        return await self.client.post("/classify", files={"file": (name, content, mime)})

    async def test_jpeg_png_and_worker_thread(self):
        loop_thread = threading.get_ident()

        def predict(image):
            self.assertNotEqual(threading.get_ident(), loop_thread)
            self.assertEqual(image.size, (32, 48))
            self.assertEqual(image.getpixel((0, 0)), 123)
            return self.results

        self.predict.side_effect = predict
        for fmt in ("JPEG", "PNG"):
            with self.subTest(fmt=fmt):
                response = await self.upload(encoded(fmt), "unknown.bin", "application/octet-stream")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {
                    "model_version": "v1", "requires_confirmation": True, "predictions": self.results
                })

    async def test_bad_uploads_never_reach_predict(self):
        for payload, status in [
            (b"", 400), (b"fake image", 415), (encoded("GIF"), 415),
            (encoded("JPEG")[:-16], 400), (encoded()[:-20], 400), (encoded()[:-1], 400),
            (encoded(size=(1, 1000)), 413),
        ]:
            with self.subTest(length=len(payload)):
                response = await self.upload(payload)
                self.assertEqual(response.status_code, status)
        self.assertEqual((await self.client.post("/classify")).status_code, 422)
        self.predict.assert_not_called()

    async def test_file_and_request_limits(self):
        at_limit = encoded().ljust(MAX_BYTES, b"\0")
        self.assertEqual((await self.upload(at_limit)).status_code, 200)
        self.assertEqual((await self.upload(at_limit + b"x")).status_code, 413)
        self.assertEqual((await self.upload(at_limit + bytes(65536))).status_code, 413)
        self.predict.assert_called_once()

    async def test_damaged_png_end_is_not_masked_by_trailing_bytes(self):
        png = encoded()
        # The real IEND checksum is damaged, but another marker follows it.
        response = await self.upload(png[:-1] + b"X" + png[-12:])
        self.assertEqual(response.status_code, 400)
        self.predict.assert_not_called()

    async def test_pixel_limit_before_decoding(self):
        self.assertEqual((await self.upload(encoded(size=(5000, 5000)))).status_code, 200)
        oversized = encoded(size=(5001, 5000))
        with patch("PIL.PngImagePlugin.PngImageFile.load", side_effect=AssertionError):
            self.assertEqual((await self.upload(oversized)).status_code, 413)
        self.predict.assert_called_once()

    async def test_unavailable_is_sanitized(self):
        self.predict.side_effect = classifier.ClassifierUnavailable("private file path")
        response = await self.upload(encoded())
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private", response.text)

    async def test_status_and_categories_do_not_load(self):
        for state, runtime, failed in [
            ("not_loaded", None, False), ("unavailable", None, True), ("loaded", object(), False)
        ]:
            classifier._runtime = runtime
            classifier._load_failed = failed
            response = await self.client.get("/model/status")
            self.assertEqual(response.json(), {"model_version": "v1", "status": state})
        response = await self.client.get("/categories")
        labels = "Tshirts Shirts Kurtas Tops Jeans Shorts Dresses Sarees Sweatshirts".split()
        self.assertEqual(response.json()["categories"], [
            {"class_id": i, "label": label} for i, label in enumerate(labels)
        ])
        self.assertEqual(response.json()["manual_categories"], ["Other"])
        self.load.assert_not_called()

    async def test_existing_routes(self):
        for path, expected in [
            ("/", {"message": "Welcome to StyleSync!"}), ("/health", {"status": "healthy"})
        ]:
            response = await self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), expected)
        self.load.assert_not_called()
