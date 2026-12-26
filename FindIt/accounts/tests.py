from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AccountTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="ayesha",
            email="ayesha@university.edu",
            password="StrongPass123!",
            first_name="Ayesha",
            last_name="Rahman",
        )

    def valid_registration_data(self, **overrides):
        data = {
            "full_name": "New Student",
            "username": "newstudent",
            "email": "newstudent@university.edu",
            "password": "GoodPass123!",
            "confirm_password": "GoodPass123!",
            "terms": "on",
        }
        data.update(overrides)
        return data

    def test_registration_success(self):
        response = self.client.post(reverse("register"), self.valid_registration_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("login"))
        user = User.objects.get(username="newstudent")
        self.assertEqual(user.first_name, "New")
        self.assertEqual(user.last_name, "Student")
        self.assertTrue(user.check_password("GoodPass123!"))

    def test_registration_duplicate_username(self):
        response = self.client.post(
            reverse("register"), self.valid_registration_data(username="ayesha")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already taken")
        self.assertFalse(User.objects.filter(email="newstudent@university.edu").exists())

    def test_registration_duplicate_email(self):
        response = self.client.post(
            reverse("register"), self.valid_registration_data(email="AYESHA@university.edu")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "email address already exists")

    def test_registration_password_mismatch(self):
        response = self.client.post(
            reverse("register"), self.valid_registration_data(confirm_password="DifferentPass123!")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "didn’t match")

    def test_registration_terms_required(self):
        data = self.valid_registration_data()
        del data["terms"]
        response = self.client.post(reverse("register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "must accept the terms")
        self.assertFalse(User.objects.filter(username="newstudent").exists())

    def test_login_with_username(self):
        response = self.client.post(
            reverse("login"), {"identity": "ayesha", "password": "StrongPass123!"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_login_with_email(self):
        response = self.client.post(
            reverse("login"),
            {"identity": "AYESHA@university.edu", "password": "StrongPass123!"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_login_wrong_password(self):
        response = self.client.post(
            reverse("login"), {"identity": "ayesha", "password": "WrongPass123!"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Incorrect username/email or password")

    def test_remember_me_sets_longer_session(self):
        response = self.client.post(
            reverse("login"),
            {"identity": "ayesha", "password": "StrongPass123!", "remember": "on"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session.get_expiry_age(), 1209600)

    def test_without_remember_me_session_expires_on_browser_close(self):
        response = self.client.post(
            reverse("login"), {"identity": "ayesha", "password": "StrongPass123!"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)
