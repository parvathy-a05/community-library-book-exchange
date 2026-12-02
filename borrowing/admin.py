from django.contrib import admin

from .models import BookRequest


@admin.register(BookRequest)
class BookRequestAdmin(admin.ModelAdmin):
    list_display = ("book_title", "requester", "owner", "request_type", "status", "created_at")
    list_filter = ("status", "request_type")
    search_fields = ("book_title", "requester__username", "owner__username")
