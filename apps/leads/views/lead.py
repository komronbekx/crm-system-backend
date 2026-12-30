from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.permissions import IsDirectorOrAdminOrReadOnly
from apps.core.limits import ensure_center_limit
from apps.leads.containers import get_lead_service
from apps.leads.serializers import (
    LeadConvertSerializer,
    LeadFilterSerializer,
    LeadReadSerializer,
    LeadWriteSerializer,
)
from apps.users.models import CustomUser


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


class LeadListCreateView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @extend_schema(tags=["Leads"], responses={200: LeadReadSerializer(many=True)})
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = LeadFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        qs = get_lead_service().list_leads(
            actor=actor,
            branch_id=filters.get("branch_id"),
            status=filters.get("status"),
            search=filters.get("search") or None,
        )
        return Response(LeadReadSerializer(qs, many=True).data)

    @extend_schema(
        tags=["Leads"],
        request=LeadWriteSerializer,
        responses={201: LeadReadSerializer},
    )
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = LeadWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead = get_lead_service().create_lead(
            actor=actor, data=serializer.validated_data
        )
        return Response(LeadReadSerializer(lead).data, status=status.HTTP_201_CREATED)


class LeadDetailView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @extend_schema(tags=["Leads"], responses={200: LeadReadSerializer})
    def get(self, request: Request, lead_id: UUID) -> Response:
        actor = _get_actor(request)
        lead = get_lead_service().get_lead(actor=actor, lead_id=lead_id)
        return Response(LeadReadSerializer(lead).data)

    @extend_schema(
        tags=["Leads"],
        request=LeadWriteSerializer,
        responses={200: LeadReadSerializer},
    )
    def patch(self, request: Request, lead_id: UUID) -> Response:
        actor = _get_actor(request)
        serializer = LeadWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        lead = get_lead_service().update_lead(
            actor=actor,
            lead_id=lead_id,
            data=serializer.validated_data,
        )
        return Response(LeadReadSerializer(lead).data)

    @extend_schema(tags=["Leads"], responses={204: None})
    def delete(self, request: Request, lead_id: UUID) -> Response:
        actor = _get_actor(request)
        lead = get_lead_service().get_lead(actor=actor, lead_id=lead_id)
        lead.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class LeadConvertView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @extend_schema(
        tags=["Leads"],
        request=LeadConvertSerializer,
        responses={200: LeadReadSerializer},
    )
    def post(self, request: Request, lead_id: UUID) -> Response:
        actor = _get_actor(request)
        if actor.center is None:
            raise PermissionDenied("Foydalanuvchi o'quv markazga biriktirilmagan.")

        serializer = LeadConvertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        ensure_center_limit(actor.center, "students")
        lead = get_lead_service().convert_to_student(
            actor=actor,
            lead_id=lead_id,
            group_id=data.get("group_id"),
            discount=data["discount"],
            discount_note=data["discount_note"],
            start_date=data.get("start_date"),
        )
        return Response(LeadReadSerializer(lead).data)
