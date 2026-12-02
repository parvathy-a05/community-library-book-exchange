from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import render

from books.models import Book, Category
from borrowing.models import BookRequest

User = get_user_model()


def home(request):
    books = Book.objects.select_related("owner", "owner__profile", "category")

    # Featured: available books that have attracted the most requests.
    featured = (
        books.filter(status=Book.Status.AVAILABLE)
        .annotate(request_count=Count("requests"))
        .order_by("-request_count", "-created_at")[:4]
    )
    recent = books.order_by("-created_at", "-pk")[:6]
    categories = Category.objects.annotate(book_count=Count("books")).order_by("name")

    stats = {
        "books": Book.objects.count(),
        "available": Book.objects.filter(status=Book.Status.AVAILABLE).count(),
        "members": User.objects.filter(is_active=True).count(),
        "exchanges": BookRequest.objects.filter(status=BookRequest.Status.APPROVED).count(),
    }
    return render(
        request,
        "core/home.html",
        {"featured": featured, "recent": recent, "categories": categories, "stats": stats},
    )


def about(request):
    return render(request, "core/about.html")


@login_required
def dashboard(request):
    user = request.user
    my_books = Book.objects.filter(owner=user)
    book_stats = my_books.aggregate(
        total=Count("id"),
        available=Count("id", filter=Q(status=Book.Status.AVAILABLE)),
        reserved=Count("id", filter=Q(status=Book.Status.RESERVED)),
        borrowed=Count("id", filter=Q(status=Book.Status.BORROWED)),
    )
    incoming = BookRequest.objects.filter(owner=user).select_related("requester", "book")
    sent = BookRequest.objects.filter(requester=user).select_related("book", "owner")

    # Recent activity: merge the user's latest listings and requests by time.
    activity = []
    for book in my_books.order_by("-created_at")[:5]:
        activity.append({"when": book.created_at, "icon": "bi-journal-plus",
                         "text": f"You listed “{book.title}”", "url": book.get_absolute_url()})
    for req in sent.order_by("-created_at")[:5]:
        activity.append({"when": req.created_at, "icon": "bi-send",
                         "text": f"You sent a {req.get_request_type_display().lower()} request for “{req.book_title}”",
                         "url": None})
    for req in incoming.order_by("-created_at")[:5]:
        activity.append({"when": req.created_at, "icon": "bi-inbox",
                         "text": f"{req.requester.get_full_name() or req.requester.username} sent a request for “{req.book_title}”",
                         "url": None})
    activity.sort(key=lambda item: item["when"], reverse=True)

    context = {
        "book_stats": book_stats,
        "incoming_total": incoming.count(),
        "incoming_pending": incoming.filter(status=BookRequest.Status.PENDING).count(),
        "sent_total": sent.count(),
        "recent_books": my_books.select_related("category").order_by("-created_at")[:5],
        "recent_sent": sent.order_by("-created_at")[:5],
        "recent_incoming": incoming.filter(status=BookRequest.Status.PENDING).order_by("-created_at")[:5],
        "activity": activity[:8],
    }
    return render(request, "core/dashboard.html", context)


def page_not_found(request, exception=None):
    return render(request, "404.html", status=404)


def permission_denied(request, exception=None):
    return render(request, "403.html", status=403)
