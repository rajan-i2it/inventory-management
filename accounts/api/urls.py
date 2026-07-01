"""
Accounts API URL routing.

All routes are mounted under /api/v1/accounts/ from config/urls.py.
"""

from django.urls import path
from accounts.api import views

app_name = "accounts-api"

urlpatterns = [
    # Authentication
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
    path("auth/token/refresh/", views.TokenRefreshView.as_view(), name="token-refresh"),

    # User management
    path("users/", views.UserListCreateView.as_view(), name="user-list-create"),
    path("users/<int:pk>/", views.UserRetrieveUpdateView.as_view(), name="user-detail"),
    path("users/<int:pk>/deactivate/", views.UserDeactivateView.as_view(), name="user-deactivate"),
    path("users/me/", views.CurrentUserView.as_view(), name="current-user"),
    path("users/me/change-password/", views.ChangePasswordView.as_view(), name="change-password"),

    # Role management
    path("roles/", views.RoleListCreateView.as_view(), name="role-list-create"),
    path("roles/<int:pk>/", views.RoleRetrieveUpdateDestroyView.as_view(), name="role-detail"),
]
