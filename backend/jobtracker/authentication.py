from drf_spectacular.authentication import SessionScheme
from rest_framework.authentication import SessionAuthentication


class SessionAuthenticationWith401(SessionAuthentication):
    """Session sign-in that answers 401 (not 403) when nobody is signed in."""

    def authenticate_header(self, request):
        return "Session"


class SessionAuthenticationWith401Scheme(SessionScheme):
    """Tells the API docs generator that the class above is a normal session sign-in."""
    target_class = "jobtracker.authentication.SessionAuthenticationWith401"
    name = "cookieAuth"
