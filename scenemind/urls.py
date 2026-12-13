from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from characters import views as character_views

urlpatterns = [
    path("", character_views.home, name="home"),
    path("accounts/", include("accounts.urls")),
    path("characters/", include("characters.urls")),
    path("stories/", include("stories.urls")),
    path("help/", TemplateView.as_view(template_name="help.html"), name="help"),
    path("admin/", admin.site.urls),
]
