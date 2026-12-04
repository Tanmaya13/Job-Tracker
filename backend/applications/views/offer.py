from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Offer
from applications.serializers.offer import OfferCompareSerializer, OfferCreateUpdateSerializer, OfferReadSerializer
from applications.services.offers import best_offer_ids, deadline_state
from jobtracker.constants import OFFER_CREATED_MESSAGE, OFFER_DELETED_MESSAGE, OFFER_UPDATED_MESSAGE
from jobtracker.views import MessageSerializer

OfferSavedSerializer = inline_serializer("OfferSaved", {
    "message": serializers.CharField(),
    "data": OfferReadSerializer(),
})
OfferCompareListSerializer = inline_serializer("OfferCompareList", {
    "results": OfferCompareSerializer(many=True),
})


def own_offers(user):
    """Offers have no owner of their own: they belong to the owner of their application."""
    return Offer.objects.filter(application__owner=user).select_related("application__company")


class OfferCreateApi(CreateAPIView):
    serializer_class = OfferCreateUpdateSerializer

    def get_queryset(self):
        return own_offers(self.request.user)

    @extend_schema(request=OfferCreateUpdateSerializer, responses={201: OfferSavedSerializer})
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        offer = serializer.save()
        return Response({"message": OFFER_CREATED_MESSAGE, "data": OfferReadSerializer(offer).data},
                        status=status.HTTP_201_CREATED)


class OfferDetailApi(RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return own_offers(self.request.user)

    def get_serializer_class(self):
        if self.request.method == "GET":
            return OfferReadSerializer
        return OfferCreateUpdateSerializer

    @extend_schema(request=None, responses={200: OfferReadSerializer})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(request=OfferCreateUpdateSerializer, responses={200: OfferSavedSerializer})
    def put(self, request, *args, **kwargs):
        offer = self.get_object()
        serializer = self.get_serializer(offer, data=request.data)
        serializer.is_valid(raise_exception=True)
        offer = serializer.save()
        return Response({"message": OFFER_UPDATED_MESSAGE, "data": OfferReadSerializer(offer).data})

    @extend_schema(exclude=True)
    def patch(self, request, *args, **kwargs):
        return self.http_method_not_allowed(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, *args, **kwargs):
        self.get_object().delete()
        return Response({"message": OFFER_DELETED_MESSAGE})


class OfferCompareApi(APIView):
    @extend_schema(request=None, responses={200: OfferCompareListSerializer})
    def get(self, request):
        offers = list(own_offers(request.user).order_by("id"))
        best_ids = best_offer_ids(offers)
        today = timezone.localdate()
        for offer in offers:
            offer.is_best = offer.pk in best_ids
            offer.deadline_state = deadline_state(offer.decision_deadline, today)
        return Response({"results": OfferCompareSerializer(offers, many=True).data})
