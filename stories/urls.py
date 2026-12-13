from django.urls import path

from . import views

app_name = "stories"
urlpatterns = [
    path("", views.index, name="index"),
    path("new/<int:character_id>/", views.start, name="start"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/settings/", views.settings, name="settings"),
    path("<int:pk>/memory/", views.memory, name="memory"),
    path("<int:pk>/memory/<int:fact_id>/edit/", views.edit_memory, name="edit_memory"),
    path("<int:pk>/memory/<int:fact_id>/delete/", views.delete_memory, name="delete_memory"),
    path("<int:pk>/relationships/", views.relationships, name="relationships"),
    path("<int:pk>/delete/", views.delete_story, name="delete_story"),
    path("<int:pk>/rename/", views.rename, name="rename"),
    path("<int:pk>/send/", views.send, name="send"),
    path("<int:pk>/retry/<int:message_id>/", views.retry, name="retry"),
]
