from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .container import get_demo_service, get_health_service
from .schemas import get_health_schema
from .serializers import DemoRequestSerializer


class HealthResponseView(APIView):
    permission_classes = [AllowAny]

    @get_health_schema
    def get(self, request: Request) -> Response:
        data, status_code = get_health_service().get_system_health()
        return Response(data, status=status_code)


class DemoRequestView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "demo_request"

    def post(self, request: Request) -> Response:
        serializer = DemoRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        get_demo_service().submit_demo_request(
            name=data["name"],
            center_name=data["center_name"],
            phone_number=data["phone_number"],
            plan=data["plan"],
            comment=data.get("comment", ""),
        )
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


class DemoLoginView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "demo_login"

    def post(self, request: Request) -> Response:
        tokens = get_demo_service().create_demo_tokens()
        return Response(tokens, status=status.HTTP_200_OK)
