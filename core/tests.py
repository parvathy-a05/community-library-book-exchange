from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from books.models import Book
from borrowing.models import BookRequest

User = get_user_model()


class CorePageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("dana", "d@example.com", "pw12345!x", first_name="Dana")
        self.peer = User.objects.create_user("peer", "p@example.com", "pw12345!x")
        for i, status in enumerate(["available", "available", "reserved", "borrowed"]):
            Book.objects.create(title=f"T{i}", author="A", isbn=f"97803064061{i}7"[:13], edition=1, copies=1,
                                status=status, description="d", owner=self.user)
        # make ISBNs unique and valid is not needed for ORM-created rows
        Book.objects.create(title="Peer book", author="A", isbn="9780306406157", edition=1, copies=1,
                            status="available", description="d", owner=self.peer)

    def test_public_pages_render(self):
        for name in ("core:home", "core:about", "books:catalog", "accounts:login", "accounts:signup"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_home_stats_come_from_database(self):
        r = self.client.get(reverse("core:home"))
        self.assertEqual(r.context["stats"]["books"], 5)
        self.assertEqual(r.context["stats"]["available"], 3)
        self.assertEqual(r.context["stats"]["members"], 2)
        self.assertContains(r, "Share Knowledge.")

    def test_dashboard_requires_login(self):
        self.assertEqual(self.client.get(reverse("core:dashboard")).status_code, 302)

    def test_dashboard_numbers_are_calculated(self):
        peer_book = Book.objects.get(title="Peer book")
        BookRequest.objects.create(requester=self.peer, book=Book.objects.get(title="T0"), owner=self.user,
                                   book_title="T0", message="Please lend it to me")
        BookRequest.objects.create(requester=self.user, book=peer_book, owner=self.peer,
                                   book_title="Peer book", message="May I borrow this?")
        self.client.login(username="dana", password="pw12345!x")
        r = self.client.get(reverse("core:dashboard"))
        self.assertEqual(r.context["book_stats"], {"total": 4, "available": 2, "reserved": 1, "borrowed": 1})
        self.assertEqual(r.context["incoming_pending"], 1)
        self.assertEqual(r.context["sent_total"], 1)
        self.assertTrue(r.context["activity"])

    def test_custom_404_template(self):
        r = self.client.get("/no/such/page/")
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "404", status_code=404)
