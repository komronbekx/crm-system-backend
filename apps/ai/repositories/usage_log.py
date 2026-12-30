from datetime import datetime
from uuid import UUID

from django.shortcuts import get_object_or_404

from apps.academics.models import Student
from apps.ai.models import AIRequestType, AIUsageLog
from apps.users.models import Center, CustomUser


class AIUsageLogRepository:
    def count_since(self, center: Center, since: datetime) -> int:
        return AIUsageLog.objects.filter(
            center=center,
            created_at__gte=since,
        ).count()

    def create(
        self,
        center: Center,
        user: CustomUser | None,
        request_type: AIRequestType,
    ) -> AIUsageLog:
        return AIUsageLog.objects.create(
            center=center,
            user=user,
            request_type=request_type,
        )

    def get_student_for_center(self, student_id: UUID, center: Center) -> Student:
        return get_object_or_404(Student, id=student_id, center=center)
