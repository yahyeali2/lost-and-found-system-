from django import forms
from django.utils import timezone

from .models import Category, Item, validate_item_image


class ItemReportForm(forms.ModelForm):
    """Form used for both Report Lost and Report Found (fields differ by report_type)."""

    contact_consent = forms.BooleanField(
        required=False,
        label="I agree to show my contact details on this item page so people can contact me.",
        widget=forms.CheckboxInput(attrs={"id": "contact-consent"}),
    )

    class Meta:
        model = Item
        fields = [
            "item_name",
            "category",
            "location",
            "description",
            "image",
            "phone",
            "email",
            "pickup_location",
            "contact_consent",
        ]
        widgets = {
            "item_name": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-control"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "type": "tel", "autocomplete": "tel"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "autocomplete": "email"}),
            "pickup_location": forms.TextInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, report_type="Lost", **kwargs):
        super().__init__(*args, **kwargs)
        self.report_type = report_type
        self.fields["category"].queryset = Category.objects.all().order_by("category_name")
        self.fields["category"].empty_label = "Select a category"

        # Common placeholders/ids matching the original frontend.
        self.fields["item_name"].widget.attrs.update({
            "id": "item-name",
            "placeholder": "e.g. Blue backpack" if report_type == "Lost" else "e.g. Black wireless headphones",
        })
        self.fields["category"].widget.attrs["id"] = "category"
        self.fields["location"].widget.attrs["id"] = "location"
        self.fields["description"].widget.attrs.update({
            "id": "description",
            "placeholder": (
                "Describe the item: color, brand, size, special marks, and anything that can help identify it."
                if report_type == "Lost" else
                "Describe the item: color, brand, size, and any detail that can help the owner confirm it."
            ),
        })
        self.fields["image"].widget.attrs["id"] = "item-image"
        self.fields["phone"].widget.attrs.update({"id": "contact-phone", "placeholder": "e.g. +1 555 0123"})
        self.fields["email"].widget.attrs.update({"id": "contact-email", "placeholder": "e.g. yourname@university.edu"})
        self.fields["pickup_location"].widget.attrs.update({
            "id": "pickup-location",
            "placeholder": "e.g. Main Library front desk or Security Office",
        })

        if report_type == "Lost":
            self.fields["location"].widget.attrs["placeholder"] = "e.g. Main Library, 2nd Floor"
        else:
            self.fields["location"].widget.attrs["placeholder"] = "e.g. Engineering Hall B, Room 105"

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image:
            validate_item_image(image)
        return image

    def clean(self):
        cleaned = super().clean()
        # Ensure the relevant date is not in future (model also checks).
        today = timezone.localdate()
        if self.report_type == "Lost":
            d = cleaned.get("date_lost")
            if d and d > today:
                self.add_error("date_lost", "Date lost cannot be in the future.")
        else:
            d = cleaned.get("date_found")
            if d and d > today:
                self.add_error("date_found", "Date found cannot be in the future.")
        return cleaned


class LostItemForm(ItemReportForm):
    date_lost = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date", "id": "date-lost"}),
        label="Date Lost",
    )

    class Meta(ItemReportForm.Meta):
        fields = [
            "item_name", "category", "location", "date_lost", "description",
            "image", "phone", "email", "pickup_location", "contact_consent",
        ]


class FoundItemForm(ItemReportForm):
    date_found = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date", "id": "date-found"}),
        label="Date Found",
    )

    class Meta(ItemReportForm.Meta):
        fields = [
            "item_name", "category", "location", "date_found", "description",
            "image", "phone", "email", "pickup_location", "contact_consent",
        ]


class ItemStatusForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ["status"]
        widgets = {
            "status": forms.Select(attrs={"class": "form-control status-select"}),
        }
