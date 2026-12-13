from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("login/", views.SceneLoginView.as_view(), name="login"),
    path("register/", views.register, name="register"),
    path("logout/", views.SceneLogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("password/", views.ScenePasswordChangeView.as_view(), name="password"),
]
