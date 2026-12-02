from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from books.models import Book

from .models import BookRequest

User = get_user_model()


class RequestTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "o@example.com", "pw12345!x", first_name="Olga")
        self.asker = User.objects.create_user("asker", "a@example.com", "pw12345!x", first_name="Abe")
        self.other = User.objects.create_user("other", "x@example.com", "pw12345!x")
        self.book = Book.objects.create(title="Stats", author="Au", isbn="9780306406157", edition=1,
                                        copies=1, status="available", description="d", owner=self.owner)

    def login(self, name):
        self.client.login(username=name, password="pw12345!x")

    def send(self, **extra):
        data = {"request_type": "borrow", "message": "Could I borrow this for two weeks please?"}
        data.update(extra)
        return self.client.post(reverse("borrowing:create", args=[self.book.pk]), data)

    def test_login_required(self):
        self.assertEqual(self.client.get(reverse("borrowing:create", args=[self.book.pk])).status_code, 302)
        self.assertEqual(self.client.get(reverse("borrowing:mine")).status_code, 302)

    def test_submit_saves_request_without_changing_book_status(self):
        self.login("asker")
        r = self.send()
        self.assertRedirects(r, reverse("borrowing:mine"))
        req = BookRequest.objects.get()
        self.assertEqual((req.requester, req.owner, req.book, req.status), (self.asker, self.owner, self.book, "pending"))
        self.assertEqual(req.book_title, "Stats")
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, "available")  # an inquiry never marks a book borrowed

    def test_validation_short_message_and_bad_type(self):
        self.login("asker")
        self.assertContains(self.send(message="hi"), "at least 10 characters")
        self.assertContains(self.send(request_type="steal"), "valid choice")
        self.assertEqual(BookRequest.objects.count(), 0)

    def test_cannot_request_own_book(self):
        self.login("owner")
        r = self.send()
        self.assertEqual(BookRequest.objects.count(), 0)
        r = self.client.get(reverse("borrowing:create", args=[self.book.pk]))
        self.assertRedirects(r, self.book.get_absolute_url())

    def test_duplicate_pending_blocked(self):
        self.login("asker")
        self.send()
        self.assertContains(self.send(), "already have a pending request")
        self.assertEqual(BookRequest.objects.count(), 1)

    def test_borrowed_book_allows_inquiry_only(self):
        self.book.status = "borrowed"
        self.book.save()
        self.login("asker")
        self.assertContains(self.send(), "currently borrowed")
        self.send(request_type="inquiry")
        self.assertEqual(BookRequest.objects.count(), 1)

    def make_request(self):
        return BookRequest.objects.create(requester=self.asker, book=self.book, owner=self.owner,
                                          book_title="Stats", message="Please lend me this book")

    def test_lists_are_private(self):
        self.make_request()
        self.login("other")
        self.assertNotContains(self.client.get(reverse("borrowing:mine")), "Stats")
        self.assertNotContains(self.client.get(reverse("borrowing:incoming")), "Please lend me")
        self.client.logout()
        self.login("owner")
        self.assertContains(self.client.get(reverse("borrowing:incoming")), "Please lend me")

    def test_owner_approves_and_rejects(self):
        req = self.make_request()
        self.login("owner")
        self.client.post(reverse("borrowing:respond", args=[req.pk]), {"action": "approve"})
        req.refresh_from_db()
        self.assertEqual(req.status, "approved")
        self.assertIsNotNone(req.responded_at)
        self.client.post(reverse("borrowing:respond", args=[req.pk]), {"action": "reject"})
        req.refresh_from_db()
        self.assertEqual(req.status, "approved")  # already reviewed, cannot flip
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, "available")

    def test_non_owner_cannot_respond_and_get_is_not_allowed(self):
        req = self.make_request()
        self.login("other")
        self.assertEqual(self.client.post(reverse("borrowing:respond", args=[req.pk]), {"action": "approve"}).status_code, 403)
        self.login("asker")
        self.assertEqual(self.client.post(reverse("borrowing:respond", args=[req.pk]), {"action": "approve"}).status_code, 403)
        self.assertEqual(self.client.get(reverse("borrowing:respond", args=[req.pk])).status_code, 405)
        req.refresh_from_db()
        self.assertEqual(req.status, "pending")

    def test_requester_can_cancel_only_own(self):
        req = self.make_request()
        self.login("other")
        self.assertEqual(self.client.post(reverse("borrowing:cancel", args=[req.pk])).status_code, 403)
        self.login("asker")
        self.client.post(reverse("borrowing:cancel", args=[req.pk]))
        req.refresh_from_db()
        self.assertEqual(req.status, "cancelled")

    def test_request_history_survives_book_deletion(self):
        req = self.make_request()
        self.book.delete()
        req.refresh_from_db()
        self.assertIsNone(req.book)
        self.assertEqual(req.book_title, "Stats")
        self.login("asker")
        self.assertContains(self.client.get(reverse("borrowing:mine")), "listing removed")
