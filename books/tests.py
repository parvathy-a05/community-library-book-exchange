import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from core.testing import make_image

from .forms import BookForm
from .models import Book, Category
from .validators import is_valid_isbn10, is_valid_isbn13, normalize_isbn, validate_isbn

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()

VALID_13 = "978-0-306-40615-7"
VALID_10 = "0-306-40615-2"
VALID_10_X = "080442957X"


def book_data(**extra):
    data = {"title": "Linear Algebra", "author": "G. Strang", "isbn": VALID_13, "edition": 2,
            "copies": 1, "status": "available", "description": "A fine book."}
    data.update(extra)
    return data


class IsbnValidatorTests(TestCase):
    def test_valid_isbns(self):
        self.assertTrue(is_valid_isbn13(normalize_isbn(VALID_13)))
        self.assertTrue(is_valid_isbn10(normalize_isbn(VALID_10)))
        self.assertTrue(is_valid_isbn10(VALID_10_X))  # X check digit

    def test_invalid_check_digits_and_formats(self):
        from django.core.exceptions import ValidationError
        for bad in ["978-0-306-40615-8", "0-306-40615-3", "12345", "abcdefghij", "", "978030640615X"]:
            with self.assertRaises(ValidationError, msg=bad):
                validate_isbn(bad)

    def test_normalize(self):
        self.assertEqual(normalize_isbn(" 080-442-957x "), "080442957X")


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class BookTestBase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.alice = User.objects.create_user("alice", "alice@example.com", "pw12345!x", first_name="Alice")
        self.bob = User.objects.create_user("bob", "bob@example.com", "pw12345!x", first_name="Bob")

    def make_book(self, owner=None, **extra):
        data = {"title": "Sample", "author": "Author", "isbn": "9780306406157", "edition": 1,
                "copies": 1, "status": "available", "description": "d", "owner": owner or self.alice}
        data.update(extra)
        return Book.objects.create(**data)


class BookFormTests(BookTestBase):
    def test_valid_form_normalises_isbn(self):
        form = BookForm(book_data(), owner=self.alice)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["isbn"], "9780306406157")

    def test_required_fields(self):
        form = BookForm({}, owner=self.alice)
        self.assertFalse(form.is_valid())
        for field in ("title", "author", "isbn", "description", "status"):
            self.assertIn(field, form.errors)

    def test_blank_title_with_spaces_rejected(self):
        self.assertIn("title", BookForm(book_data(title="   "), owner=self.alice).errors)

    def test_bad_isbn_rejected(self):
        self.assertIn("isbn", BookForm(book_data(isbn="978-0-306-40615-8"), owner=self.alice).errors)

    def test_edition_bounds(self):
        for bad in (0, -1, 51, 999):
            self.assertIn("edition", BookForm(book_data(edition=bad), owner=self.alice).errors, bad)
        for good in (1, 50):
            self.assertNotIn("edition", BookForm(book_data(edition=good), owner=self.alice).errors)

    def test_copy_bounds(self):
        for bad in (0, -3, 101):
            self.assertIn("copies", BookForm(book_data(copies=bad), owner=self.alice).errors, bad)
        for good in (1, 100):
            self.assertNotIn("copies", BookForm(book_data(copies=good), owner=self.alice).errors)

    def test_invalid_status_rejected(self):
        self.assertIn("status", BookForm(book_data(status="stolen"), owner=self.alice).errors)

    def test_duplicate_isbn_for_same_owner_rejected_but_ok_for_another(self):
        self.make_book()
        self.assertIn("isbn", BookForm(book_data(), owner=self.alice).errors)
        self.assertTrue(BookForm(book_data(), owner=self.bob).is_valid())

    def test_database_constraints_block_bad_rows(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Book.objects.filter(pk=self.make_book().pk).update(edition=0)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Book.objects.filter(pk=self.make_book(isbn="9780306406164").pk).update(status="lost")


class BookCrudTests(BookTestBase):
    def login(self, user="alice"):
        self.client.login(username=user, password="pw12345!x")

    def test_create_requires_login(self):
        r = self.client.get(reverse("books:add"))
        self.assertEqual(r.status_code, 302)

    def test_create_persists_with_owner_and_cover(self):
        self.login()
        r = self.client.post(reverse("books:add"), book_data(cover_image=make_image("c.png")))
        book = Book.objects.get(title="Linear Algebra")
        self.assertRedirects(r, book.get_absolute_url())
        self.assertEqual(book.owner, self.alice)
        self.assertTrue(book.cover_image)

    def test_invalid_create_is_not_saved(self):
        self.login()
        r = self.client.post(reverse("books:add"), book_data(isbn="123", edition=0))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Book.objects.count(), 0)
        self.assertContains(r, "10 or 13 characters")

    def test_catalog_and_detail_are_public(self):
        book = self.make_book()
        self.assertContains(self.client.get(reverse("books:catalog")), "Sample")
        r = self.client.get(book.get_absolute_url())
        self.assertContains(r, "Sample")
        self.assertContains(r, "Available")

    def test_owner_can_update_including_status(self):
        book = self.make_book()
        self.login()
        r = self.client.post(reverse("books:edit", args=[book.pk]), book_data(title="New Title", status="borrowed"))
        self.assertRedirects(r, book.get_absolute_url())
        book.refresh_from_db()
        self.assertEqual((book.title, book.status), ("New Title", "borrowed"))
        self.assertContains(self.client.get(book.get_absolute_url()), "Borrowed")

    def test_edit_form_is_prefilled(self):
        book = self.make_book(title="Prefilled Title")
        self.login()
        self.assertContains(self.client.get(reverse("books:edit", args=[book.pk])), "Prefilled Title")

    def test_other_user_cannot_edit_or_delete(self):
        book = self.make_book()
        self.login("bob")
        for name in ("books:edit", "books:delete"):
            self.assertEqual(self.client.get(reverse(name, args=[book.pk])).status_code, 403)
            self.assertEqual(self.client.post(reverse(name, args=[book.pk]), book_data(title="Hacked")).status_code, 403)
        book.refresh_from_db()
        self.assertEqual(book.title, "Sample")
        self.assertTrue(Book.objects.filter(pk=book.pk).exists())

    def test_anonymous_cannot_edit_or_delete(self):
        book = self.make_book()
        self.assertEqual(self.client.post(reverse("books:delete", args=[book.pk])).status_code, 302)
        self.assertTrue(Book.objects.filter(pk=book.pk).exists())

    def test_delete_needs_confirmation_then_deletes(self):
        book = self.make_book()
        self.login()
        self.assertContains(self.client.get(reverse("books:delete", args=[book.pk])), "Delete this listing")
        self.assertTrue(Book.objects.filter(pk=book.pk).exists())
        self.client.post(reverse("books:delete", args=[book.pk]))
        self.assertFalse(Book.objects.filter(pk=book.pk).exists())

    def test_unknown_book_gives_custom_404(self):
        r = self.client.get(reverse("books:detail", args=[9999]))
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "isn't on our shelves", status_code=404)

    def test_my_books_only_shows_own(self):
        self.make_book(title="Alice Book")
        self.make_book(owner=self.bob, title="Bob Book")
        self.login()
        r = self.client.get(reverse("books:mine"))
        self.assertContains(r, "Alice Book")
        self.assertNotContains(r, "Bob Book")


class CatalogSearchPaginationTests(BookTestBase):
    def setUp(self):
        super().setUp()
        self.cat = Category.objects.get(slug="textbooks")
        for i in range(25):
            self.make_book(title=f"Book {i:02d}", author="Zed Writer" if i % 5 == 0 else "Ann Author",
                           isbn=f"97803064{i:04d}"[:12] + "0", status=["available", "reserved", "borrowed"][i % 3],
                           category=self.cat if i < 10 else None)

    def test_pagination_first_page_and_pages(self):
        r = self.client.get(reverse("books:catalog"))
        self.assertEqual(len(r.context["page_obj"]), 9)
        self.assertEqual(r.context["page_obj"].paginator.num_pages, 3)
        self.assertContains(r, "Next")
        r3 = self.client.get(reverse("books:catalog"), {"page": 3})
        self.assertEqual(len(r3.context["page_obj"]), 7)

    def test_invalid_and_out_of_range_pages_are_safe(self):
        self.assertEqual(self.client.get(reverse("books:catalog"), {"page": "abc"}).context["page_obj"].number, 1)
        self.assertEqual(self.client.get(reverse("books:catalog"), {"page": 999}).context["page_obj"].number, 3)
        self.assertEqual(self.client.get(reverse("books:catalog"), {"page": -4}).status_code, 200)

    def test_search_by_title_author_and_isbn(self):
        by_title = self.client.get(reverse("books:catalog"), {"q": "Book 07"})
        self.assertEqual(by_title.context["total_found"], 1)
        by_author = self.client.get(reverse("books:catalog"), {"q": "zed"})
        self.assertEqual(by_author.context["total_found"], 5)
        book = Book.objects.get(title="Book 03")
        by_isbn = self.client.get(reverse("books:catalog"), {"q": book.isbn})
        self.assertIn(book, list(by_isbn.context["page_obj"]))

    def test_filter_by_status_and_category(self):
        r = self.client.get(reverse("books:catalog"), {"status": "reserved"})
        self.assertTrue(all(b.status == "reserved" for b in r.context["page_obj"]))
        r = self.client.get(reverse("books:catalog"), {"category": "textbooks"})
        self.assertEqual(r.context["total_found"], 10)
        r = self.client.get(reverse("books:catalog"), {"status": "bogus", "category": "nope"})
        self.assertEqual(r.context["total_found"], 25)

    def test_filters_survive_pagination_links(self):
        r = self.client.get(reverse("books:catalog"), {"q": "Book", "category": "textbooks"})
        self.assertContains(r, "?q=Book&amp;category=textbooks&page=2")
        r = self.client.get(reverse("books:catalog"), {"q": "Book"})
        self.assertContains(r, "?q=Book&page=2")
        r = self.client.get(reverse("books:catalog"), {"q": "Book", "category": "textbooks", "page": 2})
        self.assertContains(r, "?q=Book&amp;category=textbooks&page=1")

    def test_no_results_and_empty_catalog(self):
        self.assertContains(self.client.get(reverse("books:catalog"), {"q": "zzzz"}), "No books match your search")
        Book.objects.all().delete()
        self.assertContains(self.client.get(reverse("books:catalog")), "The catalog is empty")
