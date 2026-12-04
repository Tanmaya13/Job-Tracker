from django.conf import settings
from django.http import HttpResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.services.reminders import overdue_reminders

MessageSerializer = inline_serializer("Message", {"message": serializers.CharField()})
MeSerializer = inline_serializer("Me", {
    "id": serializers.IntegerField(),
    "email": serializers.EmailField(),
    "name": serializers.CharField(),
    "is_staff": serializers.BooleanField(),
    "overdue_reminders": serializers.IntegerField(),
})


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfApi(APIView):
    # AllowAny: the frontend calls this before sign-in to receive the CSRF cookie.
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={200: MessageSerializer})
    def get(self, request):
        return Response({"message": "ok"})


class MeApi(APIView):
    """Who is signed in, for the frontend header."""

    @extend_schema(request=None, responses={200: MeSerializer})
    def get(self, request):
        user = request.user
        name = user.get_full_name() or user.email.split("@")[0] or user.username
        return Response({"id": user.id, "email": user.email, "name": name, "is_staff": user.is_staff,
                         "overdue_reminders": overdue_reminders(user).count()})


class FrontendAppView(View):
    """Serves the built React app's index.html for every page address (the app does its own routing)."""

    def get(self, request, *args, **kwargs):
        index = settings.FRONTEND_DIST / "index.html"
        if not index.is_file():
            return HttpResponse('Frontend not built. Run "npm run build" in frontend/.', status=404, content_type="text/plain")
        response = HttpResponse(index.read_text(encoding="utf-8"), content_type="text/html")
        # Always revalidate so a new build is picked up. WhiteNoise only caches long for names like name.<hash>.ext; Vite's name-<hash>.js gets a short max-age, which is fine.
        response["Cache-Control"] = "no-cache"
        return response
