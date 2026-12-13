from django.urls import path

from . import views

app_name = "characters"
urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("new/", views.create, name="create"),
    path("mine/", views.mine, name="mine"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/photo/", views.photo, name="photo"),
    path("<int:pk>/edit/", views.edit, name="edit"),
    path("<int:pk>/relationships/", views.initial_relationships, name="initial_relationships"),
    path("<int:pk>/delete/", views.delete, name="delete"),
]
