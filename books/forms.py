from django import forms
from django.core.files.storage import default_storage

from core.forms import BootstrapFormMixin

from .models import MAX_COPIES, MAX_EDITION, MIN_COPIES, MIN_EDITION, Book
from .validators import normalize_isbn, validate_isbn


class BookForm(BootstrapFormMixin, forms.ModelForm):
    isbn = forms.CharField(
        max_length=20,
        label="ISBN",
        help_text="ISBN-10 or ISBN-13. Hyphens and spaces are allowed.",
        widget=forms.TextInput(attrs={"data-isbn": "1", "placeholder": "e.g. 978-0-306-40615-7"}),
    )
    cover_image = forms.ImageField(
        required=False,
        label="Book cover image",
        widget=forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp", "data-avatar-input": "1"}),
        help_text="Optional. JPG, JPEG, PNG or WEBP, max 2 MB. A cover is generated if you skip it.",
    )

    class Meta:
        model = Book
        fields = ("title", "author", "isbn", "edition", "copies", "status",
                  "category", "description", "cover_image")
        labels = {"copies": "Copy count", "category": "Category"}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5, "maxlength": 2000}),
            "edition": forms.NumberInput(attrs={"min": MIN_EDITION, "max": MAX_EDITION}),
            "copies": forms.NumberInput(attrs={"min": MIN_COPIES, "max": MAX_COPIES}),
        }
        help_texts = {
            "edition": f"A whole number from {MIN_EDITION} to {MAX_EDITION}.",
            "copies": f"A whole number from {MIN_COPIES} to {MAX_COPIES}.",
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner or (self.instance.owner if self.instance.pk else None)
        self._old_cover = self.instance.cover_image.name if self.instance.pk and self.instance.cover_image else None
        self.fields["category"].empty_label = "Choose a category"
        self.fields["category"].required = False
        self._style_fields()

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if not title:
            raise forms.ValidationError("The book title cannot be empty.")
        return title

    def clean_author(self):
        author = " ".join(self.cleaned_data["author"].split())
        if not author:
            raise forms.ValidationError("The author name cannot be empty.")
        return author

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if not description:
            raise forms.ValidationError("Please add a short description.")
        return description

    def clean_isbn(self):
        raw = self.cleaned_data["isbn"]
        validate_isbn(raw)
        return normalize_isbn(raw)

    def clean_edition(self):
        value = self.cleaned_data["edition"]
        if value is None or not (MIN_EDITION <= value <= MAX_EDITION):
            raise forms.ValidationError(f"Edition must be between {MIN_EDITION} and {MAX_EDITION}.")
        return value

    def clean_copies(self):
        value = self.cleaned_data["copies"]
        if value is None or not (MIN_COPIES <= value <= MAX_COPIES):
            raise forms.ValidationError(f"Copy count must be between {MIN_COPIES} and {MAX_COPIES}.")
        return value

    def clean(self):
        cleaned = super().clean()
        isbn = cleaned.get("isbn")
        if isbn and self.owner is not None:
            duplicate = Book.objects.filter(owner=self.owner, isbn=isbn).exclude(pk=self.instance.pk)
            if duplicate.exists():
                self.add_error("isbn", "You have already listed a book with this ISBN.")
        return cleaned

    def save(self, commit=True):
        book = super().save(commit=False)
        if self.owner is not None and not book.pk:
            book.owner = self.owner
        if commit:
            book.save()
            if self._old_cover and book.cover_image.name != self._old_cover:
                default_storage.delete(self._old_cover)
        return book
