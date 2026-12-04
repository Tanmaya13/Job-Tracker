from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from jobtracker.views import CsrfApi, FrontendAppView, MeApi

urlpatterns = [
    path('admin/', admin.site.urls),
    # allauth headless API for the React app (sign-in, sign-up, verify, reset, Google).
    path('_allauth/', include('allauth.headless.urls')),
    # With HEADLESS_ONLY this serves only the provider callback (/accounts/google/login/callback/).
    path('accounts/', include('allauth.urls')),
    path('api/v1/', include('applications.urls')),
    path('api/v1/', include('accounts.urls')),
    path('api/v1/csrf', CsrfApi.as_view(), name='csrf'),
    path('api/v1/me', MeApi.as_view(), name='me'),
]

if settings.DEBUG:
    urlpatterns += [
        path('api/schema', SpectacularAPIView.as_view(), name='schema'),
        path('api/docs', SpectacularSwaggerView.as_view(url_name='schema'), name='docs'),
    ]

# Last: every other address is a page of the React app (it handles its own routes).
urlpatterns += [
    re_path(r"^(?!api/|_allauth/|admin|accounts/|static/|media/).*$", FrontendAppView.as_view(), name="frontend_app"),
]
