from django import forms

from core.forms import BootstrapFormMixin

from .models import BookRequest

MIN_MESSAGE, MAX_MESSAGE = 10, 1000


class BookRequestForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = BookRequest
        fields = ("request_type", "message")
        labels = {"request_type": "Request type", "message": "Your message"}
        widgets = {
            "message": forms.Textarea(attrs={
                "rows": 5, "minlength": MIN_MESSAGE, "maxlength": MAX_MESSAGE,
                "placeholder": "Say when you need the book and for how long, or ask your question.",
            }),
        }

    def __init__(self, *args, book, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.book = book
        self.user = user
        self._style_fields()

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < MIN_MESSAGE:
            raise forms.ValidationError(f"Please write at least {MIN_MESSAGE} characters.")
        if len(message) > MAX_MESSAGE:
            raise forms.ValidationError(f"Please keep your message under {MAX_MESSAGE} characters.")
        return message

    def clean(self):
        cleaned = super().clean()
        if self.book.owner_id == self.user.id:
            raise forms.ValidationError("You cannot send a request for your own book.")
        request_type = cleaned.get("request_type")
        if request_type in (BookRequest.RequestType.BORROW, BookRequest.RequestType.SWAP) \
                and self.book.status == self.book.Status.BORROWED:
            raise forms.ValidationError(
                "This book is currently borrowed. You can still send an inquiry."
            )
        if BookRequest.objects.filter(
            requester=self.user, book=self.book, status=BookRequest.Status.PENDING
        ).exists():
            raise forms.ValidationError("You already have a pending request for this book.")
        return cleaned

    def save(self, commit=True):
        req = super().save(commit=False)
        req.requester = self.user
        req.book = self.book
        req.owner = self.book.owner
        req.book_title = self.book.title
        if commit:
            req.save()
        return req
