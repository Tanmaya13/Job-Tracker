from django.db.models import Q
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Application, Contact
from jobtracker.scoping import owned_by

MIN_QUERY_LENGTH = 2
MAX_RESULTS_PER_TYPE = 10

SearchRequestSerializer = inline_serializer("SearchRequest", {"q": serializers.CharField(allow_blank=True)})
SearchResultSerializer = inline_serializer("SearchResult", {
    "results": inline_serializer("SearchResultRow", {
        "type": serializers.ChoiceField(choices=["application", "contact"]),
        "id": serializers.IntegerField(),
        "title": serializers.CharField(),
        "subtitle": serializers.CharField(),
    }, many=True),
})


class SearchApi(APIView):
    """Quick search over the user's own applications and contacts."""

    @extend_schema(request=SearchRequestSerializer, responses={200: SearchResultSerializer})
    def post(self, request):
        query = str(request.data.get("q") or "").strip()
        if len(query) < MIN_QUERY_LENGTH:
            return Response({"results": []})

        apps = owned_by(Application.objects.all(), request.user).select_related("company").filter(
            Q(company__name__icontains=query) | Q(role_title__icontains=query) | Q(notes__icontains=query)
        ).order_by("-id")[:MAX_RESULTS_PER_TYPE]
        contacts = owned_by(Contact.objects.all(), request.user).select_related("company").filter(
            name__icontains=query
        ).order_by("name", "id")[:MAX_RESULTS_PER_TYPE]

        results = [{"type": "application", "id": app.pk, "title": f"{app.company.name} · {app.role_title}",
                    "subtitle": app.get_status_display()} for app in apps]
        results += [{"type": "contact", "id": contact.pk, "title": contact.name,
                     "subtitle": contact.company.name if contact.company else contact.get_role_display()}
                    for contact in contacts]
        return Response({"results": results})
