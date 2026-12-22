import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from ml.build_manifest import build_manifest


class ManifestTests(unittest.TestCase):
    def test_only_matching_decodable_images_are_written(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            dataset = root / "data" / "myntra"
            images = dataset / "images"
            images.mkdir(parents=True)
            (dataset / "styles.csv").write_text(
                "id,gender,masterCategory,articleType\n"
                "1,Unisex,Apparel,Shirts\n"
                "2,Women,Apparel,Kurtas\n"
                "3,Men,Apparel,Jeans\n"
                "4,Women,Accessories,Tops\n"
                "5,Boys,Apparel,Shorts\n"
                "6,Men,Apparel,Jackets\n"
                "7,Women,Apparel,Dresses\n",
                encoding="utf-8",
            )
            Image.new("RGB", (64, 64)).save(images / "1.jpg")
            # Leave 2 missing and keep the header but truncate the pixels of 3.
            (images / "3.jpg").write_bytes((images / "1.jpg").read_bytes()[:-20])
            (images / "7.jpg").write_bytes(b"invalid")

            counts = build_manifest(root)
            self.assertEqual(counts, ({"Shirts": 1}, {"Unisex": 1}, 1, 2))
            with (dataset / "manifest.csv").open(encoding="utf-8", newline="") as file:
                self.assertEqual(list(csv.reader(file)), [
                    ["product_id", "image_path", "label", "gender"],
                    ["1", "data/myntra/images/1.jpg", "Shirts", "Unisex"],
                ])
