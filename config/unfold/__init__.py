from django.urls import NoReverseMatch, reverse
from django.utils.functional import lazy


def _safe_reverse(viewname: str, kwargs: dict | None = None) -> str:
    try:
        return reverse(viewname, kwargs=kwargs)
    except NoReverseMatch:
        return ""


safe_reverse_lazy = lazy(_safe_reverse, str)


UNFOLD = {
    "SITE_TITLE": "Edulo Admin",
    "SITE_HEADER": "Edulo",
    "SITE_SUBHEADER": "O‘quv markazi boshqaruv paneli",
    "SITE_SYMBOL": "school",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "BORDER_RADIUS": "10px",
    "DASHBOARD_CALLBACK": "config.unfold.dashboard.dashboard_callback",
    "COLORS": {
        "primary": {
            "50": "239 246 255",
            "100": "219 234 254",
            "200": "191 219 254",
            "300": "147 197 253",
            "400": "96 165 250",
            "500": "59 130 246",
            "600": "37 99 235",
            "700": "29 78 216",
            "800": "30 64 175",
            "900": "30 58 138",
            "950": "23 37 84",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "Asosiy",
                "separator": False,
                "collapsible": False,
                "items": [
                    {
                        "title": "Bosh sahifa",
                        "icon": "dashboard",
                        "link": safe_reverse_lazy("admin:index"),
                    },
                ],
            },
            {
                "title": "Markaz va foydalanuvchilar",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "Markazlar",
                        "icon": "apartment",
                        "link": safe_reverse_lazy("admin:users_center_changelist"),
                    },
                    {
                        "title": "Filiallar",
                        "icon": "account_tree",
                        "link": safe_reverse_lazy("admin:branches_branch_changelist"),
                    },
                    {
                        "title": "Foydalanuvchilar",
                        "icon": "manage_accounts",
                        "link": safe_reverse_lazy("admin:users_customuser_changelist"),
                    },
                ],
            },
            {
                "title": "Ta’lim jarayoni",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "Kurslar",
                        "icon": "menu_book",
                        "link": safe_reverse_lazy("admin:academics_course_changelist"),
                    },
                    {
                        "title": "Guruhlar",
                        "icon": "groups",
                        "link": safe_reverse_lazy("admin:academics_group_changelist"),
                    },
                    {
                        "title": "O‘quvchilar",
                        "icon": "school",
                        "link": safe_reverse_lazy("admin:academics_student_changelist"),
                    },
                    {
                        "title": "Yozilishlar",
                        "icon": "person_add",
                        "link": safe_reverse_lazy(
                            "admin:academics_enrollment_changelist"
                        ),
                    },
                    {
                        "title": "Darslar",
                        "icon": "event_note",
                        "link": safe_reverse_lazy("admin:attendance_lesson_changelist"),
                    },
                    {
                        "title": "Davomat",
                        "icon": "fact_check",
                        "link": safe_reverse_lazy(
                            "admin:attendance_attendance_changelist"
                        ),
                    },
                ],
            },
            {
                "title": "Moliya va sotuv",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "Hisob-kitoblar",
                        "icon": "receipt_long",
                        "link": safe_reverse_lazy("admin:finance_charge_changelist"),
                    },
                    {
                        "title": "Moliya (barchasi)",
                        "icon": "payments",
                        "link": safe_reverse_lazy(
                            "admin:app_list", {"app_label": "finance"}
                        ),
                    },
                    {
                        "title": "Lidlar",
                        "icon": "filter_alt",
                        "link": safe_reverse_lazy(
                            "admin:app_list", {"app_label": "leads"}
                        ),
                    },
                ],
            },
            {
                "title": "AI va tizim",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "AI so‘rovlar",
                        "icon": "auto_awesome",
                        "link": safe_reverse_lazy(
                            "admin:app_list", {"app_label": "ai"}
                        ),
                    },
                    {
                        "title": "Xabarnomalar",
                        "icon": "notifications",
                        "link": safe_reverse_lazy(
                            "admin:app_list", {"app_label": "notifications"}
                        ),
                    },
                    {
                        "title": "Gamifikatsiya",
                        "icon": "emoji_events",
                        "link": safe_reverse_lazy(
                            "admin:app_list", {"app_label": "gamification"}
                        ),
                    },
                ],
            },
        ],
    },
}
