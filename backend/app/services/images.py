"""Validate one still image before it reaches Model V1."""

from io import BytesIO
from struct import error as StructError

from PIL import Image, UnidentifiedImageError


MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 25_000_000
PNG_END = bytes.fromhex("00000000 49454e44 ae426082")


class InvalidImage(ValueError):
    pass


class ImageTooLarge(InvalidImage):
    pass


class UnsupportedImage(InvalidImage):
    pass


def decode_image(content: bytes) -> Image.Image:
    if not content:
        raise InvalidImage("The image is empty.")
    if len(content) > MAX_BYTES:
        raise ImageTooLarge("The upload exceeds 10 MB.")

    source = BytesIO(content)
    try:
        with Image.open(source, formats=("JPEG", "PNG")) as probe:
            width, height = probe.size
            if width * height > MAX_PIXELS:
                raise ImageTooLarge("The image exceeds 25 megapixels.")
            # V1 resizes the shorter side to 256 before cropping. Bound that
            # intermediate allocation too, even for extremely narrow inputs.
            if 256 * 256 * max(width, height) > MAX_PIXELS * min(width, height):
                raise ImageTooLarge("The image is too narrow or tall to resize safely.")
            if getattr(probe, "is_animated", False):
                raise UnsupportedImage("Use a still JPEG or PNG image.")
            probe.verify()
            if probe.format == "PNG":
                # Pillow stops just before the IEND CRC. Check that exact chunk,
                # since matching bytes elsewhere cannot prove it is intact.
                offset = source.tell() - 8
                if not content.startswith(PNG_END, offset):
                    raise InvalidImage("The PNG end marker is damaged.")

        # verify() checks file structure. Reopen and decode to catch truncated pixels.
        source.seek(0)
        image = Image.open(source, formats=("JPEG", "PNG"))
        image.load()
        return image
    except Image.DecompressionBombError:
        raise ImageTooLarge("The image exceeds 25 megapixels.") from None
    except UnidentifiedImageError:
        if not content.startswith((b"\xff\xd8", b"\x89PNG")):
            raise UnsupportedImage("Only JPEG and PNG files are supported.") from None
        raise InvalidImage("The image is damaged.") from None
    except InvalidImage:
        raise
    except (OSError, SyntaxError, ValueError, OverflowError, StructError, IndexError):
        raise InvalidImage("The image is damaged.") from None
