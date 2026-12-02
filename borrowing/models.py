from django.conf import settings
from django.db import models
from django.db.models import Q


class BookRequest(models.Model):
    """A borrowing / swap / inquiry request. It is kept separate from the Book.

    Submitting a request never changes the book's availability. Only the owner
    changes the status of a listing.
    """

    class RequestType(models.TextChoices):
        BORROW = "borrow", "Borrow"
        SWAP = "swap", "Swap"
        INQUIRY = "inquiry", "Inquiry"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_requests"
    )
    # SET_NULL keeps the request history if a listing is deleted.
    book = models.ForeignKey(
        "books.Book", null=True, on_delete=models.SET_NULL, related_name="requests"
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="received_requests"
    )
    book_title = models.CharField(max_length=200)  # snapshot, survives book deletion
    request_type = models.CharField(max_length=10, choices=RequestType.choices, default=RequestType.BORROW)
    message = models.TextField(max_length=1000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["requester", "book"],
                condition=Q(status="pending"),
                name="one_pending_request_per_user_and_book",
            ),
            models.CheckConstraint(
                condition=Q(status__in=["pending", "approved", "rejected", "cancelled"]),
                name="request_status_valid",
            ),
        ]

    def __str__(self):
        return f"{self.requester} → {self.book_title} ({self.status})"

    @property
    def is_pending(self):
        return self.status == self.Status.PENDING

    @property
    def status_class(self):
        return {"pending": "reserved", "approved": "available",
                "rejected": "borrowed", "cancelled": "neutral"}[self.status]
