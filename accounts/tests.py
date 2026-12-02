import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from core.testing import make_image

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class AccountTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def signup_data(self, **extra):
        data = {"full_name": "Test Student", "username": "tester", "email": "t@example.com",
                "password1": "Str0ng!Pass#99", "password2": "Str0ng!Pass#99"}
        data.update(extra)
        return data

    def test_signup_creates_user_and_profile_and_logs_in(self):
        response = self.client.post(reverse("accounts:signup"), self.signup_data())
        self.assertRedirects(response, reverse("core:dashboard"))
        user = User.objects.get(username="tester")
        self.assertEqual(user.first_name, "Test")
        self.assertTrue(hasattr(user, "profile"))
        self.assertNotEqual(user.password, "Str0ng!Pass#99")  # hashed, not plain text

    def test_signup_with_avatar(self):
        data = self.signup_data(avatar=make_image())
        self.client.post(reverse("accounts:signup"), data)
        self.assertTrue(User.objects.get(username="tester").profile.avatar)

    def test_signup_rejects_mismatched_passwords_and_duplicate_email(self):
        r = self.client.post(reverse("accounts:signup"), self.signup_data(password2="different"))
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(r, "didn")
        User.objects.create_user("other", "t@example.com", "x")
        r = self.client.post(reverse("accounts:signup"), self.signup_data())
        self.assertContains(r, "already exists")

    def test_avatar_rejects_bad_extension(self):
        bad = SimpleUploadedFile("note.txt", b"hello", content_type="text/plain")
        r = self.client.post(reverse("accounts:signup"), self.signup_data(avatar=bad))
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(r, "Upload a valid image")

    def test_avatar_rejects_unsupported_image_extension_gif(self):
        gif = make_image("anim.gif", "GIF", content_type="image/gif")
        r = self.client.post(reverse("accounts:signup"), self.signup_data(avatar=gif))
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(r, "Unsupported file type")

    def test_avatar_rejects_fake_image_content(self):
        fake = SimpleUploadedFile("fake.png", b"this is not an image", content_type="image/png")
        r = self.client.post(reverse("accounts:signup"), self.signup_data(avatar=fake))
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(r, "valid image")

    def test_avatar_rejects_over_2mb(self):
        big = make_image("big.png", size=(1800, 1800))
        # random-ish noise would be larger; pad the PNG to exceed 2 MB
        big = SimpleUploadedFile("big.png", big.read() + b"\0" * (2 * 1024 * 1024), content_type="image/png")
        r = self.client.post(reverse("accounts:signup"), self.signup_data(avatar=big))
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(r, "maximum allowed size is 2 MB")

    def test_accepts_jpg_jpeg_png_webp(self):
        for i, (name, fmt) in enumerate([("a.jpg", "JPEG"), ("a.jpeg", "JPEG"), ("a.png", "PNG"), ("a.webp", "WEBP")]):
            data = self.signup_data(username=f"u{i}", email=f"u{i}@example.com", avatar=make_image(name, fmt))
            self.client.post(reverse("accounts:signup"), data)
            self.client.logout()
            self.assertTrue(User.objects.get(username=f"u{i}").profile.avatar, name)

    def test_login_with_username_and_email_and_wrong_password(self):
        User.objects.create_user("mia", "mia@example.com", "Str0ng!Pass#99")
        for identifier in ("mia", "MIA@example.com"):
            self.client.logout()
            r = self.client.post(reverse("accounts:login"), {"username": identifier, "password": "Str0ng!Pass#99"})
            self.assertRedirects(r, reverse("core:dashboard"))
        self.client.logout()
        r = self.client.post(reverse("accounts:login"), {"username": "mia", "password": "wrong"})
        self.assertContains(r, "couldn")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post_and_logs_out(self):
        User.objects.create_user("mia", "mia@example.com", "pw12345!x")
        self.client.login(username="mia", password="pw12345!x")
        self.client.post(reverse("accounts:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_requires_login(self):
        r = self.client.get(reverse("accounts:profile"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/accounts/login/", r.url)

    def test_profile_edit_and_avatar_replacement_deletes_old_file(self):
        user = User.objects.create_user("mia", "mia@example.com", "pw12345!x", first_name="Mia")
        self.client.login(username="mia", password="pw12345!x")
        url = reverse("accounts:profile_edit")
        self.client.post(url, {"full_name": "Mia Roy", "email": "mia@example.com", "department": "Stats",
                               "bio": "hi", "avatar": make_image("first.png")})
        user.refresh_from_db()
        old_path = user.profile.avatar.path
        import os
        self.assertTrue(os.path.exists(old_path))
        self.client.post(url, {"full_name": "Mia Roy", "email": "mia@example.com", "department": "Stats",
                               "bio": "hi", "avatar": make_image("second.png")})
        user.profile.refresh_from_db()
        self.assertNotEqual(user.profile.avatar.path, old_path)
        self.assertFalse(os.path.exists(old_path))
        self.assertEqual(User.objects.get(pk=user.pk).last_name, "Roy")

    def test_profile_edit_rejects_email_used_by_someone_else(self):
        User.objects.create_user("bob", "bob@example.com", "pw12345!x")
        User.objects.create_user("mia", "mia@example.com", "pw12345!x")
        self.client.login(username="mia", password="pw12345!x")
        r = self.client.post(reverse("accounts:profile_edit"),
                             {"full_name": "Mia", "email": "bob@example.com", "department": "", "bio": ""})
        self.assertContains(r, "already uses this email")

    def test_public_member_profile_hides_email(self):
        User.objects.create_user("bob", "secret@example.com", "pw12345!x")
        r = self.client.get(reverse("accounts:member", args=["bob"]))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "secret@example.com")
