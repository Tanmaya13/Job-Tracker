from django.core.paginator import Paginator
from rest_framework import serializers, status
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from jobtracker.constants import (DEFAULT_PAGE_SIZE, INVALID_PAGE_MESSAGE, MAX_PAGE_SIZE,
                                  PAGE_NOT_FOUND_MESSAGE)


class GenericFilterApi(GenericAPIView):
    """Shared flow of a "POST <resource>/list" endpoint: validate, filter, order, paginate.

    A subclass sets serializer_class (the filter body), read_serializer_class and model, and
    overrides get_queryset() to return owned_by(...) rows. Answers {"count", "results"}.
    """
    serializer_class = None
    read_serializer_class = None
    model = None
    control_keys = ("page", "page_size", "order_by", "order_type")

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.data

        page = data.get("page")
        page_size = data.get("page_size")
        page = 1 if page is None else page
        page_size = DEFAULT_PAGE_SIZE if page_size is None else page_size
        if page < 1 or page_size < 1:
            return Response({"message": INVALID_PAGE_MESSAGE, "error": INVALID_PAGE_MESSAGE},
                            status=status.HTTP_400_BAD_REQUEST)
        page_size = min(page_size, MAX_PAGE_SIZE)

        queryset = self.get_queryset().filter(**self.get_filter_query(data))
        queryset = self.apply_extra_filters(queryset, data)
        queryset = self.apply_ordering(queryset, data.get("order_by"), data.get("order_type"))

        paginator = Paginator(queryset, page_size)
        if page > paginator.num_pages:
            return Response({"message": PAGE_NOT_FOUND_MESSAGE, "error": PAGE_NOT_FOUND_MESSAGE},
                            status=status.HTTP_400_BAD_REQUEST)

        rows = self.read_serializer_class(paginator.page(page), many=True, context=self.get_serializer_context())
        return Response({"count": paginator.count, "results": rows.data}, status=status.HTTP_200_OK)

    def get_filter_query(self, data):
        """ORM filter kwargs: text is a case-insensitive contains, lists are "in", the rest exact."""
        fields = self.get_serializer().fields
        query = {}
        for key, value in data.items():
            if key in self.control_keys or value in (None, "", [], {}):
                continue
            if isinstance(fields.get(key), serializers.ListField):
                query[f"{key}__in"] = value
            elif isinstance(fields.get(key), serializers.CharField):
                query[f"{key}__icontains"] = value
            else:
                query[key] = value
        return query

    def apply_extra_filters(self, queryset, data):
        """Filters a plain lookup cannot express (date ranges, searches); none by default."""
        return queryset

    def apply_ordering(self, queryset, order_by, order_type):
        """Order by a model field named by the client; unknown names fall back to newest first.

        The fallback only applies when the queryset has no order, so pages stay stable.
        """
        if order_by in {field.name for field in self.model._meta.fields}:
            prefix = "-" if order_type == "desc" else ""
            return queryset.order_by(f"{prefix}{order_by}", f"{prefix}id")  # id keeps equal values in a stable order
        if not queryset.ordered:
            return queryset.order_by("-id")
        return queryset
