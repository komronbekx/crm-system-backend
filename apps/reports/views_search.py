from uuid import UUID

from django.db.models import Q
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Group, Student
from apps.leads.models import Lead
from apps.users.models import CustomUser, UserRole


class GlobalSearchView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = request.user
        if not isinstance(actor, CustomUser):
            raise PermissionDenied("Autentifikatsiya talab qilinadi.")
        if actor.role == UserRole.STUDENT:
            raise PermissionDenied("Bu amalga ruxsatingiz yo'q.")

        query = (request.query_params.get("q") or "").strip()
        if len(query) < 2:
            return Response(
                {"students": [], "groups": [], "leads": [], "staff": []},
                status=status.HTTP_200_OK,
            )

        raw_branch_id = request.query_params.get("branch_id")
        branch_id: UUID | None = None
        if actor.role == UserRole.DIRECTOR:
            if raw_branch_id:
                try:
                    branch_id = UUID(raw_branch_id)
                except ValueError:
                    branch_id = None
        else:
            branch_id = actor.branch_id

        center = actor.center
        can_manage = actor.role in (UserRole.DIRECTOR, UserRole.ADMIN)

        # 1. O'quvchilar
        students_qs = Student.objects.filter(center=center).filter(
            Q(full_name__icontains=query) | Q(phone_number__icontains=query),
        )
        if branch_id is not None:
            students_qs = students_qs.filter(branch_id=branch_id)
        students = [
            {
                "id": str(s.id),
                "title": s.full_name,
                "subtitle": s.phone_number,
                "url": f"/students/{s.id}",
            }
            for s in students_qs.order_by("full_name")[:5]
        ]

        # 2. Guruhlar
        groups_qs = (
            Group.objects.filter(center=center)
            .select_related("course", "teacher")
            .filter(Q(title__icontains=query) | Q(course__title__icontains=query))
        )
        if branch_id is not None:
            groups_qs = groups_qs.filter(branch_id=branch_id)
        groups = [
            {
                "id": str(g.id),
                "title": g.title,
                "subtitle": f"{g.course.title} • {g.teacher.full_name}",
                "url": f"/groups/{g.id}",
            }
            for g in groups_qs.order_by("title")[:5]
        ]

        # 3. Lidlar (faqat Direktor va Admin)
        leads = []
        if can_manage:
            leads_qs = Lead.objects.filter(center=center).filter(
                Q(full_name__icontains=query) | Q(phone_number__icontains=query),
            )
            if branch_id is not None:
                leads_qs = leads_qs.filter(branch_id=branch_id)
            leads = [
                {
                    "id": str(l.id),
                    "title": l.full_name,
                    "subtitle": f"{l.phone_number} • {l.get_status_display()}",
                    "url": "/leads",
                }
                for l in leads_qs.order_by("-created_at")[:5]
            ]

        # 4. Xodimlar (faqat Direktor va Admin)
        staff = []
        if can_manage:
            staff_qs = (
                CustomUser.objects.filter(center=center)
                .exclude(role=UserRole.STUDENT)
                .filter(
                    Q(full_name__icontains=query) | Q(phone_number__icontains=query),
                )
            )
            if branch_id is not None:
                staff_qs = staff_qs.filter(branch_id=branch_id)
            staff = [
                {
                    "id": str(u.id),
                    "title": u.full_name,
                    "subtitle": f"{u.phone_number} • {u.get_role_display()}",
                    "url": "/staff",
                }
                for u in staff_qs.order_by("full_name")[:5]
            ]

        return Response(
            {
                "students": students,
                "groups": groups,
                "leads": leads,
                "staff": staff,
            },
            status=status.HTTP_200_OK,
        )
