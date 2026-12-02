"""Shared validators."""
import os

from django.core.exceptions import ValidationError
from PIL import Image

ALLOWED_IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
ALLOWED_IMAGE_FORMATS = ("JPEG", "PNG", "WEBP")
MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB


def validate_image_file(file):
    """Validate extension, size and the *real* content of an uploaded image."""
    # Files that are already stored were validated when they were uploaded.
    if getattr(file, "_committed", False):
        return

    extension = os.path.splitext(file.name)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            "Unsupported file type. Please upload a JPG, JPEG, PNG or WEBP image."
        )

    if file.size > MAX_IMAGE_SIZE:
        size_mb = file.size / (1024 * 1024)
        raise ValidationError(
            f"This image is {size_mb:.1f} MB. The maximum allowed size is 2 MB."
        )

    try:
        file.seek(0)
        image = Image.open(file)
        image.verify()
        detected_format = image.format
    except Exception:
        raise ValidationError(
            "This file is not a valid image. Its content could not be read as a picture."
        )
    finally:
        file.seek(0)

    if detected_format not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError(
            "The image content must be JPEG, PNG or WEBP, whatever the file name says."
        )
