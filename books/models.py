from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils.text import slugify

from core.validators import validate_image_file

from .validators import validate_isbn

# Documented limits (also shown on the forms and in the README).
MIN_EDITION, MAX_EDITION = 1, 50
MIN_COPIES, MAX_COPIES = 1, 100


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True, blank=True)
    icon = models.CharField(max_length=40, default="bi-book", help_text="Bootstrap Icons class")

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


def cover_upload_path(instance, filename):
    return f"covers/user_{instance.owner_id}/{filename}"


class Book(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        RESERVED = "reserved", "Reserved"
        BORROWED = "borrowed", "Borrowed"

    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    isbn = models.CharField(max_length=13, validators=[validate_isbn])
    edition = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(MIN_EDITION), MaxValueValidator(MAX_EDITION)]
    )
    copies = models.PositiveSmallIntegerField(
        "copy count", default=1,
        validators=[MinValueValidator(MIN_COPIES), MaxValueValidator(MAX_COPIES)],
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.AVAILABLE)
    description = models.TextField(max_length=2000)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="books")
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="books")
    cover_image = models.ImageField(upload_to=cover_upload_path, blank=True, validators=[validate_image_file])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(edition__gte=MIN_EDITION, edition__lte=MAX_EDITION), name="book_edition_range"
            ),
            models.CheckConstraint(
                condition=Q(copies__gte=MIN_COPIES, copies__lte=MAX_COPIES), name="book_copies_range"
            ),
            models.CheckConstraint(
                condition=Q(status__in=["available", "reserved", "borrowed"]), name="book_status_valid"
            ),
            models.UniqueConstraint(fields=["owner", "isbn"], name="unique_isbn_per_owner"),
        ]

    def __str__(self):
        return f"{self.title} ({self.owner})"

    def get_absolute_url(self):
        return reverse("books:detail", kwargs={"pk": self.pk})

    @property
    def status_class(self):
        return {"available": "available", "reserved": "reserved", "borrowed": "borrowed"}[self.status]

    @property
    def cover_hue(self):
        """A stable blue-to-violet hue used for the generated cover when no image is uploaded."""
        return 215 + (sum(ord(c) for c in self.title) % 75)
