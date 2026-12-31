from django.apps import apps
from django.urls import NoReverseMatch, reverse


def _find_model(model_name: str, app_label: str | None = None):
    if app_label:
        try:
            return apps.get_model(app_label, model_name)
        except LookupError:
            return None
    for model in apps.get_models():
        if model.__name__.lower() == model_name.lower():
            return model
    return None


def _safe_count(model_name: str, app_label: str | None = None) -> int:
    model = _find_model(model_name, app_label)
    if model is None:
        return 0
    return model.objects.count()


def _safe_model_url(
    model_name: str, action: str = "changelist", app_label: str | None = None
) -> str:
    model = _find_model(model_name, app_label)
    if model is None:
        return ""
    try:
        return reverse(
            f"admin:{model._meta.app_label}_{model._meta.model_name}_{action}"
        )
    except NoReverseMatch:
        return ""


def _safe_reverse(viewname: str, kwargs: dict | None = None) -> str:
    try:
        return reverse(viewname, kwargs=kwargs)
    except NoReverseMatch:
        return ""


def dashboard_callback(request, context):
    kpis = [
        {
            "title": "Markazlar",
            "value": _safe_count("Center"),
            "icon": "apartment",
            "link": _safe_model_url("Center"),
        },
        {
            "title": "Filiallar",
            "value": _safe_count("Branch", "branches"),
            "icon": "account_tree",
            "link": _safe_model_url("Branch", "changelist", "branches"),
        },
        {
            "title": "Foydalanuvchilar",
            "value": _safe_count("CustomUser", "users"),
            "icon": "manage_accounts",
            "link": _safe_model_url("CustomUser", "changelist", "users"),
        },
        {
            "title": "O‘quvchilar",
            "value": _safe_count("Student", "academics"),
            "icon": "school",
            "link": _safe_model_url("Student", "changelist", "academics"),
        },
        {
            "title": "Guruhlar",
            "value": _safe_count("Group", "academics"),
            "icon": "groups",
            "link": _safe_model_url("Group", "changelist", "academics"),
        },
        {
            "title": "Kurslar",
            "value": _safe_count("Course", "academics"),
            "icon": "menu_book",
            "link": _safe_model_url("Course", "changelist", "academics"),
        },
    ]

    quick_links = [
        {
            "title": "Yangi markaz qo‘shish",
            "subtitle": "Tizimga yangi o‘quv markaz kiritish",
            "icon": "add_business",
            "link": _safe_model_url("Center", "add"),
        },
        {
            "title": "Yangi foydalanuvchi",
            "subtitle": "Xodim yoki admin yaratish",
            "icon": "person_add",
            "link": _safe_model_url("CustomUser", "add", "users"),
        },
        {
            "title": "Hisob-kitoblar",
            "subtitle": "To‘lov va qarzdorliklarni ko‘rish",
            "icon": "receipt_long",
            "link": _safe_model_url("Charge", "changelist", "finance"),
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
