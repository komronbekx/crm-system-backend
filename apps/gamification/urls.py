from django.urls import path

from apps.gamification.views import (
    AwardPointsView,
    LeaderboardView,
    MyGamificationStatsView,
    PointTransactionDeleteView,
    StudentPointHistoryView,
)

urlpatterns = [
    path("award/", AwardPointsView.as_view(), name="gamification-award"),
    path(
        "leaderboard/",
        LeaderboardView.as_view(),
        name="gamification-leaderboard",
    ),
    path(
        "students/<uuid:student_id>/history/",
        StudentPointHistoryView.as_view(),
        name="gamification-student-history",
    ),
    path(
        "transactions/<uuid:pk>/",
        PointTransactionDeleteView.as_view(),
        name="gamification-transaction-delete",
    ),
    path(
        "my-stats/",
        MyGamificationStatsView.as_view(),
        name="gamification-my-stats",
    ),
]
