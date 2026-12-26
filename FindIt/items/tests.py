import io
import shutil
import tempfile
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Category, Item

MEDIA_ROOT = tempfile.mkdtemp(prefix="findit-test-media-")


def make_png(name="photo.png"):
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), color="blue").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def make_fake_svg(name="evil.png"):
    return SimpleUploadedFile(
        name, b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        content_type="image/png",
    )


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ItemTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="StrongPass123!")
        self.other = User.objects.create_user(username="other", password="StrongPass123!")
        self.bags = Category.objects.create(category_name="Bags")
        self.electronics = Category.objects.create(category_name="Electronics")
        self.client.force_login(self.user)

    def report_data(self, report_type="Lost", **overrides):
        data = {
            "item_name": "Blue Backpack",
            "category": self.bags.pk,
            "location": "Main Library",
            "description": "A navy backpack with a white emblem on the front pocket.",
            "phone": "+15550198",
            "email": "owner@university.edu",
            "pickup_location": "Library Help Desk",
            "contact_consent": "on",
        }
        if report_type == "Lost":
            data["date_lost"] = date.today() - timedelta(days=1)
        else:
            data["item_name"] = "Wireless Headphones"
            data["category"] = self.electronics.pk
            data["date_found"] = date.today() - timedelta(days=1)
        data.update(overrides)
        return data

    def create_item(self, **overrides):
        data = self.report_data(**overrides)
        image = data.pop("image", None)
        category_pk = data.pop("category")
        data["contact_consent"] = bool(data.get("contact_consent"))
        return Item.objects.create(
            reported_by=self.user,
            category=Category.objects.get(pk=category_pk),
            report_type=overrides.get("report_type", "Lost"),
            image=image,
            **data,
        )

    # ---- Reports ----
    def test_create_lost_report(self):
        response = self.client.post(
            reverse("report_lost"), self.report_data("Lost", image=make_png()), follow=True
        )
        self.assertEqual(response.status_code, 200)
        item = Item.objects.get()
        self.assertEqual(item.report_type, "Lost")
        self.assertEqual(item.status, "Open")
        self.assertEqual(item.reported_by, self.user)
        self.assertEqual(item.date_lost, date.today() - timedelta(days=1))
        self.assertIsNone(item.date_found)
        self.assertTrue(item.image.name.startswith("item_images/"))

    def test_create_found_report(self):
        response = self.client.post(
            reverse("report_found"), self.report_data("Found"), follow=True
        )
        self.assertEqual(response.status_code, 200)
        item = Item.objects.get()
        self.assertEqual(item.report_type, "Found")
        self.assertEqual(item.status, "Open")
        self.assertEqual(item.date_found, date.today() - timedelta(days=1))
        self.assertIsNone(item.date_lost)

    def test_report_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("report_lost"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_required_fields_and_wrong_date_field(self):
        bad = self.report_data("Lost")
        del bad["date_lost"]
        response = self.client.post(reverse("report_lost"), bad)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Item.objects.exists())

        bad_future = self.report_data("Lost", date_lost=date.today() + timedelta(days=2))
        response = self.client.post(reverse("report_lost"), bad_future)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "future")

    def test_reject_svg_and_fake_image(self):
        response = self.client.post(
            reverse("report_lost"), self.report_data("Lost", image=make_fake_svg())
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Item.objects.exists())

        svg = SimpleUploadedFile(
            "logo.svg", b'<svg xmlns="http://www.w3.org/2000/svg"></svg>', content_type="image/svg+xml"
        )
        response = self.client.post(reverse("report_lost"), self.report_data("Lost", image=svg))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Item.objects.exists())

    # ---- Browse & Details ----
    def test_browse_search_filters_and_pagination(self):
        self.create_item(item_name="Blue Backpack", location="Main Library")
        self.create_item(item_name="Wireless Headphones", report_type="Found", status="Claimed",
                         category=self.electronics.pk, date_lost=None, date_found=date.today() - timedelta(days=1),
                         location="Engineering Hall")

        r = self.client.get(reverse("browse_items"), {"q": "Backpack"})
        self.assertContains(r, "Blue Backpack")
        self.assertNotContains(r, "Wireless Headphones")

        r = self.client.get(reverse("browse_items"), {"q": "Engineering"})
        self.assertContains(r, "Wireless Headphones")
        self.assertNotContains(r, "Blue Backpack")

        r = self.client.get(reverse("browse_items"), {"category": "Electronics"})
        self.assertContains(r, "Wireless Headphones")
        self.assertNotContains(r, "Blue Backpack")

        r = self.client.get(reverse("browse_items"), {"type": "Found"})
        self.assertContains(r, "Wireless Headphones")
        self.assertNotContains(r, "Blue Backpack")

        r = self.client.get(reverse("browse_items"), {"status": "Claimed"})
        self.assertContains(r, "Wireless Headphones")
        self.assertNotContains(r, "Blue Backpack")

        r = self.client.get(reverse("browse_items"), {"q": "nothing matches"})
        self.assertContains(r, "No matching items found")

        for i in range(9):
            self.create_item(item_name=f"Extra Item {i}")
        r = self.client.get(reverse("browse_items"))
        self.assertTrue(r.context["page_obj"].has_other_pages)
        self.assertEqual(len(r.context["items"]), 8)

    def test_home_shows_recent_items(self):
        self.create_item()
        r = self.client.get(reverse("home"))
        self.assertContains(r, "Blue Backpack")
        self.assertContains(r, reverse("item_detail", args=[Item.objects.first().pk]))

    def test_home_empty_state(self):
        r = self.client.get(reverse("home"))
        self.assertContains(r, "No reports yet")

    def test_item_detail_and_privacy(self):
        item = self.create_item(contact_consent=False)
        r = self.client.get(reverse("item_detail", args=[item.pk]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Blue Backpack")
        self.assertNotContains(r, "owner@university.edu")
        self.assertNotContains(r, "+15550198")

        item.contact_consent = True
        item.save()
        r = self.client.get(reverse("item_detail", args=[item.pk]))
        self.assertContains(r, "owner@university.edu")
        self.assertContains(r, "+15550198")
        self.assertContains(r, "Library Help Desk")

        r = self.client.get(reverse("item_detail", args=[99999]))
        self.assertEqual(r.status_code, 404)

    def test_unapproved_item_hidden(self):
        item = self.create_item(is_approved=False)
        self.assertEqual(self.client.get(reverse("item_detail", args=[item.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("browse_items")), "Blue Backpack")

    # ---- My Reports / Edit / Delete / Status ----
    def test_my_reports_only_own_items(self):
        mine = self.create_item(item_name="My Backpack")
        other_item = Item.objects.create(
            item_name="Other Item", category=self.bags, report_type="Lost",
            date_lost=date.today(), location="Union", description="Some other item",
            phone="1234567", email="other@university.edu", reported_by=self.other,
        )
        r = self.client.get(reverse("my_reports"))
        self.assertContains(r, "My Backpack")
        self.assertNotContains(r, "Other Item")
        self.assertNotContains(r, other_item.item_name)

    def test_edit_own_report_preserves_image(self):
        item = self.create_item(image=make_png())
        old_image = item.image.name
        data = self.report_data("Lost", item_name="Updated Backpack", description="Updated description text.")
        r = self.client.post(reverse("edit_item", args=[item.pk]), data)
        self.assertEqual(r.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.item_name, "Updated Backpack")
        self.assertEqual(item.image.name, old_image)

    def test_edit_found_item_uses_found_form(self):
        item = self.create_item(report_type="Found", date_lost=None,
                                date_found=date.today() - timedelta(days=1))
        r = self.client.get(reverse("edit_item", args=[item.pk]))
        self.assertContains(r, "Edit Your Found Report")

    def test_cannot_edit_or_delete_or_update_others_report(self):
        other_item = Item.objects.create(
            item_name="Other Item", category=self.bags, report_type="Lost",
            date_lost=date.today(), location="Union", description="Some other item",
            phone="1234567", email="other@university.edu", reported_by=self.other,
        )
        self.assertEqual(
            self.client.get(reverse("edit_item", args=[other_item.pk])).status_code, 403
        )
        self.assertEqual(
            self.client.get(reverse("delete_confirm", args=[other_item.pk])).status_code, 403
        )
        self.assertEqual(
            self.client.post(reverse("delete_item", args=[other_item.pk])).status_code, 403
        )
        self.assertEqual(
            self.client.post(reverse("update_item_status", args=[other_item.pk]), {"status": "Resolved"}).status_code,
            403,
        )
        other_item.refresh_from_db()
        self.assertEqual(other_item.status, "Open")

    def test_delete_requires_confirmation_and_post(self):
        item = self.create_item()
        r = self.client.get(reverse("delete_confirm", args=[item.pk]))
        self.assertContains(r, "Are you sure?")
        self.assertEqual(self.client.get(reverse("delete_item", args=[item.pk])).status_code, 405)
        r = self.client.post(reverse("delete_item", args=[item.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())

    def test_admin_can_manage_reports_and_categories(self):
        admin_user = User.objects.create_superuser(
            username="admin", email="admin@university.edu", password="AdminPass123!"
        )
        item = self.create_item()
        self.client.force_login(admin_user)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertContains(self.client.get("/admin/items/item/"), "Blue Backpack")
        self.assertContains(self.client.get("/admin/items/category/"), "Bags")
        self.assertContains(self.client.get("/admin/auth/user/"), "owner")
        r = self.client.post(
            reverse("admin:items_item_change", args=[item.pk]),
            {
                "item_name": "Blue Backpack",
                "category": self.bags.pk,
                "report_type": "Lost",
                "status": "Resolved",
                "location": "Main Library",
                "date_lost": date.today() - timedelta(days=1),
                "description": "Updated by admin",
                "phone": "+15550198",
                "email": "owner@university.edu",
                "pickup_location": "Library Help Desk",
                "reported_by": self.user.pk,
                "created_at_0": date.today(),
                "created_at_1": "12:00:00",
            },
        )
        self.assertEqual(r.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.status, "Resolved")

    def test_update_own_status(self):
        item = self.create_item()
        r = self.client.post(reverse("update_item_status", args=[item.pk]), {"status": "Claimed"})
        self.assertEqual(r.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.status, "Claimed")
        bad = self.client.post(reverse("update_item_status", args=[item.pk]), {"status": "Invalid"})
        self.assertEqual(bad.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.status, "Claimed")
