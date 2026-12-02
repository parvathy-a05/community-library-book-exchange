from django.urls import path

from . import views

app_name = "borrowing"

urlpatterns = [
    path("new/<int:book_id>/", views.request_create, name="create"),
    path("mine/", views.my_requests, name="mine"),
    path("incoming/", views.incoming_requests, name="incoming"),
    path("<int:pk>/respond/", views.request_respond, name="respond"),
    path("<int:pk>/cancel/", views.request_cancel, name="cancel"),
]
