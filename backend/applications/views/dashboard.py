from django.utils import timezone
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.services.dashboard import build_dashboard


class DashboardApi(APIView):
    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response(build_dashboard(request.user, today=timezone.localdate(), now=timezone.now()))
