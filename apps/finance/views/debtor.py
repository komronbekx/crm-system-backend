from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response

from apps.academics.models import Enrollment
from apps.finance.containers import get_debtor_service
from apps.finance.permissions import IsFinanceStaff
from apps.finance.schemas import debtor_list_schema
from apps.finance.serializers import DebtorFilterSerializer, DebtorReadSerializer
from apps.finance.views.base import get_actor


class DebtorListView(GenericAPIView[Enrollment]):
    permission_classes = (IsFinanceStaff,)
    serializer_class = DebtorReadSerializer

    @debtor_list_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        filter_serializer = DebtorFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        queryset = get_debtor_service().list_debtors(
            actor=actor,
            group_id=filters.get("group_id"),
            search=filters.get("search"),
            branch_id=filters.get("branch_id"),
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                DebtorReadSerializer(page, many=True).data,
            )
        return Response(DebtorReadSerializer(queryset, many=True).data)
