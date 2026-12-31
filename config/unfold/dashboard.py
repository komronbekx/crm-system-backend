from django.apps import apps
from django.urls import reverse_lazy


def _safe_count(app_label: str, model_name: str) -> int:
    try:
        model = apps.get_model(app_label, model_name)
    except LookupError:
        return 0
    return model.objects.count()


def dashboard_callback(request, context):
    kpis = [
        {
            "title": "Markazlar",
            "value": _safe_count("core", "Center"),
            "icon": "apartment",
            "link": reverse_lazy("admin:core_center_changelist"),
        },
        {
            "title": "Filiallar",
            "value": _safe_count("branches", "Branch"),
            "icon": "account_tree",
            "link": reverse_lazy("admin:branches_branch_changelist"),
        },
        {
            "title": "Foydalanuvchilar",
            "value": _safe_count("users", "CustomUser"),
            "icon": "manage_accounts",
            "link": reverse_lazy("admin:users_customuser_changelist"),
        },
        {
            "title": "O‘quvchilar",
            "value": _safe_count("academics", "Student"),
            "icon": "school",
            "link": reverse_lazy("admin:academics_student_changelist"),
        },
        {
            "title": "Guruhlar",
            "value": _safe_count("academics", "Group"),
            "icon": "groups",
            "link": reverse_lazy("admin:academics_group_changelist"),
        },
        {
            "title": "Kurslar",
            "value": _safe_count("academics", "Course"),
            "icon": "menu_book",
            "link": reverse_lazy("admin:academics_course_changelist"),
        },
    ]

    quick_links = [
        {
            "title": "Yangi markaz qo‘shish",
            "subtitle": "Tizimga yangi o‘quv markaz kiritish",
            "icon": "add_business",
            "link": reverse_lazy("admin:core_center_add"),
        },
        {
            "title": "Yangi foydalanuvchi",
            "subtitle": "Xodim yoki admin yaratish",
            "icon": "person_add",
            "link": reverse_lazy("admin:users_customuser_add"),
        },
        {
            "title": "Hisob-kitoblar",
            "subtitle": "To‘lov va qarzdorliklarni ko‘rish",
            "icon": "receipt_long",
            "link": reverse_lazy("admin:finance_charge_changelist"),
        },
        {
            "title": "AI so‘rovlar",
            "subtitle": "Tizimdagi AI tarixini tekshirish",
            "icon": "auto_awesome",
            "link": reverse_lazy("admin:app_list", kwargs={"app_label": "ai"}),
        },
    ]

    context.update(
        {
            "edulo_kpis": kpis,
            "edulo_quick_links": quick_links,
        }
    )
    return context
