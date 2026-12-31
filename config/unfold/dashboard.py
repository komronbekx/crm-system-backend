from django.apps import apps
from django.urls import NoReverseMatch, reverse


def _safe_count(app_label: str, model_name: str) -> int:
    try:
        model = apps.get_model(app_label, model_name)
    except LookupError:
        return 0
    return model.objects.count()


def _safe_reverse(viewname: str, kwargs: dict | None = None) -> str:
    try:
        return reverse(viewname, kwargs=kwargs)
    except NoReverseMatch:
        return ""


def dashboard_callback(request, context):
    kpis = [
        {
            "title": "Markazlar",
            "value": _safe_count("users", "Center"),
            "icon": "apartment",
            "link": _safe_reverse("admin:users_center_changelist"),
        },
        {
            "title": "Filiallar",
            "value": _safe_count("branches", "Branch"),
            "icon": "account_tree",
            "link": _safe_reverse("admin:branches_branch_changelist"),
        },
        {
            "title": "Foydalanuvchilar",
            "value": _safe_count("users", "CustomUser"),
            "icon": "manage_accounts",
            "link": _safe_reverse("admin:users_customuser_changelist"),
        },
        {
            "title": "O‘quvchilar",
            "value": _safe_count("academics", "Student"),
            "icon": "school",
            "link": _safe_reverse("admin:academics_student_changelist"),
        },
        {
            "title": "Guruhlar",
            "value": _safe_count("academics", "Group"),
            "icon": "groups",
            "link": _safe_reverse("admin:academics_group_changelist"),
        },
        {
            "title": "Kurslar",
            "value": _safe_count("academics", "Course"),
            "icon": "menu_book",
            "link": _safe_reverse("admin:academics_course_changelist"),
        },
    ]

    quick_links = [
        {
            "title": "Yangi markaz qo‘shish",
            "subtitle": "Tizimga yangi o‘quv markaz kiritish",
            "icon": "add_business",
            "link": _safe_reverse("admin:users_center_add"),
        },
        {
            "title": "Yangi foydalanuvchi",
            "subtitle": "Xodim yoki admin yaratish",
            "icon": "person_add",
            "link": _safe_reverse("admin:users_customuser_add"),
        },
        {
            "title": "Hisob-kitoblar",
            "subtitle": "To‘lov va qarzdorliklarni ko‘rish",
            "icon": "receipt_long",
            "link": _safe_reverse("admin:finance_charge_changelist"),
        },
        {
            "title": "AI so‘rovlar",
            "subtitle": "Tizimdagi AI tarixini tekshirish",
            "icon": "auto_awesome",
            "link": _safe_reverse("admin:app_list", {"app_label": "ai"}),
        },
    ]

    context.update(
        {
            "edulo_kpis": [k for k in kpis if k["link"]],
            "edulo_quick_links": [q for q in quick_links if q["link"]],
        }
    )
    return context
