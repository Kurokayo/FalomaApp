from django.contrib.auth import views as auth_views
from django.urls import path

from . import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("memories/", views.memories, name="memories"),
    path("register/", views.register, name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="auth/login.html"
        ),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(
            next_page="login"
        ),
        name="logout",
    ),
    path(
        "schedules/<int:schedule_id>/toggle/",
        views.toggle_schedule,
        name="toggle_schedule",
    ),
    path(
        "schedules/<int:schedule_id>/delete/",
        views.delete_schedule,
        name="delete_schedule",
    ),
    path(
        "notifications/subscribe/",
        views.save_push_subscription,
        name="save_push_subscription",
    ),
    path(
        "notifications/unsubscribe/",
        views.delete_push_subscription,
        name="delete_push_subscription",
    ),
    path(
        "memories/<int:memory_id>/delete/",
        views.delete_memory,
        name="delete_memory",
    ),
]