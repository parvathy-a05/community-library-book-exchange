from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from borrowing.models import BookRequest

from .forms import BookForm
from .models import Book, Category
from .validators import normalize_isbn

PAGE_SIZE = 9


def get_owned_book_or_403(request, pk):
    """Return the book only if the logged-in user owns it; otherwise 403 (or 404 if missing)."""
    book = get_object_or_404(Book, pk=pk)
    if book.owner_id != request.user.id:
        raise PermissionDenied("You can only change your own listings.")
    return book


def catalog(request):
    books = Book.objects.select_related("owner", "owner__profile", "category")

    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    category = request.GET.get("category", "").strip()

    if query:
        condition = Q(title__icontains=query) | Q(author__icontains=query)
        isbn_query = normalize_isbn(query)
        if isbn_query:
            condition |= Q(isbn__icontains=isbn_query)
        books = books.filter(condition)
    if status in Book.Status.values:
        books = books.filter(status=status)
    else:
        status = ""
    if category and Category.objects.filter(slug=category).exists():
        books = books.filter(category__slug=category)
    else:
        category = ""

    paginator = Paginator(books.order_by("-created_at", "-pk"), PAGE_SIZE)
    # get_page() safely handles non-numeric and out-of-range page numbers.
    page_obj = paginator.get_page(request.GET.get("page"))
    page_range = paginator.get_elided_page_range(page_obj.number, on_each_side=1, on_ends=1)

    params = request.GET.copy()
    params.pop("page", None)

    return render(request, "books/catalog.html", {
        "page_obj": page_obj,
        "page_range": page_range,
        "total_found": paginator.count,
        "query": query,
        "selected_status": status,
        "selected_category": category,
        "categories": Category.objects.all(),
        "status_choices": Book.Status.choices,
        "query_string": params.urlencode(),
        "has_filters": bool(query or status or category),
    })


def detail(request, pk):
    book = get_object_or_404(Book.objects.select_related("owner", "owner__profile", "category"), pk=pk)
    is_owner = request.user.is_authenticated and book.owner_id == request.user.id
    existing_request = None
    if request.user.is_authenticated and not is_owner:
        existing_request = BookRequest.objects.filter(
            requester=request.user, book=book, status=BookRequest.Status.PENDING
        ).first()
    more_from_owner = Book.objects.filter(owner=book.owner).exclude(pk=book.pk)[:3]
    return render(request, "books/detail.html", {
        "book": book, "is_owner": is_owner, "existing_request": existing_request,
        "more_from_owner": more_from_owner,
        "request_count": book.requests.count() if is_owner else None,
    })


@login_required
def book_create(request):
    if request.method == "POST":
        form = BookForm(request.POST, request.FILES, owner=request.user)
        if form.is_valid():
            book = form.save()
            messages.success(request, f"“{book.title}” is now listed.")
            return redirect(book)
        messages.error(request, "The listing was not saved. Please fix the highlighted fields.")
    else:
        form = BookForm(owner=request.user)
    return render(request, "books/form.html", {"form": form, "mode": "add"})


@login_required
def book_update(request, pk):
    book = get_owned_book_or_403(request, pk)
    if request.method == "POST":
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, "Your listing has been updated.")
            return redirect(book)
        messages.error(request, "The changes were not saved. Please fix the highlighted fields.")
    else:
        form = BookForm(instance=book)
    return render(request, "books/form.html", {"form": form, "mode": "edit", "book": book})


@login_required
def book_delete(request, pk):
    book = get_owned_book_or_403(request, pk)
    if request.method == "POST":
        title = book.title
        if book.cover_image:
            book.cover_image.delete(save=False)
        book.delete()  # request history is kept: BookRequest.book is SET_NULL
        messages.success(request, f"“{title}” was deleted.")
        return redirect("books:mine")
    return render(request, "books/confirm_delete.html",
                  {"book": book, "request_count": book.requests.count()})


@login_required
def my_books(request):
    books = Book.objects.filter(owner=request.user).select_related("category")
    status = request.GET.get("status", "")
    if status in Book.Status.values:
        books = books.filter(status=status)
    else:
        status = ""
    return render(request, "books/my_books.html", {
        "books": books, "selected_status": status, "status_choices": Book.Status.choices,
        "total": Book.objects.filter(owner=request.user).count(),
    })
