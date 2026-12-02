"""Helpers shared by the test suites."""
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image


def make_image(name="pic.png", fmt="PNG", size=(40, 40), content_type="image/png"):
    buffer = io.BytesIO()
    Image.new("RGB", size, (60, 90, 200)).save(buffer, format=fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)
