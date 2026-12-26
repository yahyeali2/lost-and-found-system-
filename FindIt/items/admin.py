from django.contrib import admin
from .models import Category, Item


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("category_name",)
    search_fields = ("category_name",)


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("item_name", "report_type", "status", "category", "location", "reported_by", "is_approved", "created_at")
    list_filter = ("report_type", "status", "category", "is_approved")
    search_fields = ("item_name", "location", "description", "reported_by__username", "reported_by__email")
    list_editable = ("status", "is_approved")
    readonly_fields = ("created_at",)
    list_select_related = ("category", "reported_by")
