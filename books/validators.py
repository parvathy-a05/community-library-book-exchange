"""ISBN-10 and ISBN-13 validation, including the check digits."""
import re

from django.core.exceptions import ValidationError


def normalize_isbn(value):
    """Remove spaces and hyphens and upper-case a trailing 'x'."""
    return re.sub(r"[\s-]", "", value or "").upper()


def is_valid_isbn10(isbn):
    if not re.fullmatch(r"\d{9}[\dX]", isbn):
        return False
    total = 0
    for position, char in enumerate(isbn):
        digit = 10 if char == "X" else int(char)
        total += (10 - position) * digit
    return total % 11 == 0


def is_valid_isbn13(isbn):
    if not re.fullmatch(r"\d{13}", isbn):
        return False
    total = sum(int(char) * (1 if index % 2 == 0 else 3) for index, char in enumerate(isbn))
    return total % 10 == 0


def validate_isbn(value):
    isbn = normalize_isbn(value)
    if not isbn:
        raise ValidationError("Please enter an ISBN.")
    if len(isbn) == 10:
        if not is_valid_isbn10(isbn):
            raise ValidationError("This is not a valid ISBN-10. Check the digits and the last (check) digit.")
    elif len(isbn) == 13:
        if not is_valid_isbn13(isbn):
            raise ValidationError("This is not a valid ISBN-13. Check the digits and the last (check) digit.")
    else:
        raise ValidationError("An ISBN must have 10 or 13 characters (hyphens and spaces are ignored).")
