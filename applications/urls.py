from django.urls import path

from applications.views import auth, dashboard

urlpatterns = [
    path("", dashboard.dashboard, name="dashboard"),
    path("accounts/denied/", auth.access_denied, name="access_denied"),
]
