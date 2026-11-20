from django.urls import path

from applications.views import applications, auth, dashboard

urlpatterns = [
    path("", dashboard.dashboard, name="dashboard"),
    path("applications/quick-add/", applications.quick_add, name="application_quick_add"),
    path("accounts/denied/", auth.access_denied, name="access_denied"),
]
