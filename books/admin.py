from django.contrib import admin

from .models import Book, Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "isbn", "edition", "copies", "status", "owner", "created_at")
    list_filter = ("status", "category")
    search_fields = ("title", "author", "isbn", "owner__username")
