from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from PIL import Image, UnidentifiedImageError


class Category(models.Model):
    """Item category (e.g., Bags, Electronics)."""

    category_name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["category_name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.category_name


def validate_item_image(image):
    """Validate uploaded report images.

    - Accept only real JPG/JPEG/PNG/WEBP images (checked with Pillow, not just extension).
    - Reject SVG and other unsupported files.
    - Limit size to 5 MB.
    """
    if not image:
        return

    max_size = 5 * 1024 * 1024  # 5 MB
    if image.size > max_size:
        raise ValidationError("Image file is too large. Maximum size is 5 MB.")

    allowed_formats = {"JPEG", "PNG", "WEBP"}
    allowed_content_types = {"image/jpeg", "image/png", "image/webp"}
    content_type = getattr(image, "content_type", "")

    # Check the actual image content (safer than trusting extension only).
    pos = image.tell()
    try:
        img = Image.open(image)
        img.verify()  # verifies file integrity
        image_format = (img.format or "").upper()
    except (UnidentifiedImageError, OSError, ValueError):
        raise ValidationError("Upload a valid image file (JPG, PNG, or WebP).")
    finally:
        try:
            image.seek(pos)
        except Exception:
            pass

    if image_format not in allowed_formats:
        raise ValidationError(
            "Only JPG, PNG, and WebP images are allowed. SVG files are not allowed."
        )
    if content_type and content_type.lower() not in allowed_content_types:
        raise ValidationError("Only JPG, PNG, and WebP images are allowed.")


class Item(models.Model):
    """A lost or found item report."""

    REPORT_TYPE_CHOICES = [
        ("Lost", "Lost"),
        ("Found", "Found"),
    ]
    STATUS_CHOICES = [
        ("Open", "Open"),
        ("Claimed", "Claimed"),
        ("Resolved", "Resolved"),
    ]

    item_name = models.CharField(max_length=150)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="items"
    )
    report_type = models.CharField(max_length=10, choices=REPORT_TYPE_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Open")
    location = models.CharField(max_length=200)
    # date_lost is used for Lost reports; date_found for Found reports.
    date_lost = models.DateField(null=True, blank=True)
    date_found = models.DateField(null=True, blank=True)
    description = models.TextField()
    image = models.ImageField(
        upload_to="item_images/",
        null=True,
        blank=True,
        validators=[validate_item_image],
    )
    # Contact details (private by default; shown publicly only with consent).
    phone = models.CharField(max_length=30)
    email = models.EmailField()
    pickup_location = models.CharField(max_length=200, blank=True)
    # Added for privacy: owner must agree before contact details appear publicly.
    contact_consent = models.BooleanField(
        default=False,
        help_text="Owner allows approved contact details to be shown publicly on the item page.",
    )
    # Added for admin moderation: admin can hide/unapprove a report if needed.
    is_approved = models.BooleanField(default=True)

    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reported_items",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.item_name} ({self.report_type})"

    def clean(self):
        errors = {}
        if self.report_type == "Lost" and not self.date_lost:
            errors["date_lost"] = "Please provide the date the item was lost."
        if self.report_type == "Found" and not self.date_found:
            errors["date_found"] = "Please provide the date the item was found."
        # Simple sanity check: dates should not be in the future.
        today = timezone.localdate()
        if self.date_lost and self.date_lost > today:
            errors["date_lost"] = "Date lost cannot be in the future."
        if self.date_found and self.date_found > today:
            errors["date_found"] = "Date found cannot be in the future."
        if errors:
            raise ValidationError(errors)

    @property
    def display_date(self):
        """The relevant date for display."""
        return self.date_lost if self.report_type == "Lost" else self.date_found

    @property
    def display_date_label(self):
        return "Date Lost" if self.report_type == "Lost" else "Date Found"
