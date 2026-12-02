from django.urls import path

from . import views

app_name = "books"

urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("add/", views.book_create, name="add"),
    path("mine/", views.my_books, name="mine"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/edit/", views.book_update, name="edit"),
    path("<int:pk>/delete/", views.book_delete, name="delete"),
]
