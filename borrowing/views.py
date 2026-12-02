from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from books.models import Book

from .forms import BookRequestForm
from .models import BookRequest


@login_required
def request_create(request, book_id):
    book = get_object_or_404(Book.objects.select_related("owner"), pk=book_id)
    if book.owner_id == request.user.id:
        messages.error(request, "You cannot send a request for your own book.")
        return redirect(book)
    if request.method == "POST":
        form = BookRequestForm(request.POST, book=book, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your request was sent. The owner will review it.")
            return redirect("borrowing:mine")
        messages.error(request, "Your request was not sent. Please fix the problems below.")
    else:
        form = BookRequestForm(book=book, user=request.user)
    return render(request, "borrowing/request_form.html", {"form": form, "book": book})


@login_required
def my_requests(request):
    requests_qs = BookRequest.objects.filter(requester=request.user).select_related("book", "owner")
    return render(request, "borrowing/my_requests.html", {"requests": requests_qs})


@login_required
def incoming_requests(request):
    requests_qs = BookRequest.objects.filter(owner=request.user).select_related("book", "requester", "requester__profile")
    return render(request, "borrowing/incoming.html", {
        "pending": requests_qs.filter(status=BookRequest.Status.PENDING),
        "reviewed": requests_qs.exclude(status=BookRequest.Status.PENDING),
    })


@login_required
@require_POST
def request_respond(request, pk):
    """The owner approves or rejects a request addressed to them."""
    book_request = get_object_or_404(BookRequest, pk=pk)
    if book_request.owner_id != request.user.id:
        raise PermissionDenied("This request is not addressed to you.")
    action = request.POST.get("action")
    new_status = {"approve": BookRequest.Status.APPROVED, "reject": BookRequest.Status.REJECTED}.get(action)
    if new_status is None:
        messages.error(request, "Unknown action.")
    elif not book_request.is_pending:
        messages.error(request, "This request has already been reviewed.")
    else:
        book_request.status = new_status
        book_request.responded_at = timezone.now()
        book_request.save(update_fields=["status", "responded_at"])
        messages.success(request, f"Request {book_request.get_status_display().lower()}.")
    return redirect("borrowing:incoming")


@login_required
@require_POST
def request_cancel(request, pk):
    book_request = get_object_or_404(BookRequest, pk=pk)
    if book_request.requester_id != request.user.id:
        raise PermissionDenied("You can only cancel your own requests.")
    if book_request.is_pending:
        book_request.status = BookRequest.Status.CANCELLED
        book_request.responded_at = timezone.now()
        book_request.save(update_fields=["status", "responded_at"])
        messages.success(request, "Your request was cancelled.")
    else:
        messages.error(request, "Only pending requests can be cancelled.")
    return redirect("borrowing:mine")
