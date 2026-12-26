from django.core.management.base import BaseCommand

from items.models import Category

DEFAULT_CATEGORIES = [
    "Bags",
    "Electronics",
    "ID & Cards",
    "Keys",
    "Books & Notes",
    "Personal Items",
    "Clothing",
    "Other",
]


class Command(BaseCommand):
    help = "Create the default FindIt categories (safe to run more than once)."

    def handle(self, *args, **options):
        created_count = 0
        for name in DEFAULT_CATEGORIES:
            _obj, created = Category.objects.get_or_create(category_name=name)
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"Created category: {name}"))
            else:
                self.stdout.write(f"Already exists: {name}")
        self.stdout.write(self.style.SUCCESS(f"Done. {created_count} new categories created."))
