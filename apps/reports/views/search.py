from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reports.containers import get_search_service
from apps.reports.views.base import get_actor
from apps.users.models import UserRole


class GlobalSearchView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        if actor.role == UserRole.STUDENT:
            raise PermissionDenied("Bu amalga ruxsatingiz yo'q.")

        results = get_search_service().search(
            actor=actor,
            query=request.query_params.get("q") or "",
            raw_branch_id=request.query_params.get("branch_id"),
        )
        return Response(results, status=status.HTTP_200_OK)
