from apps.reports.repositories import (
    AnalyticsRepository,
    ReportRepository,
    SearchRepository,
)
from apps.reports.services.analytics import AnalyticsService
from apps.reports.services.report import ReportService
from apps.reports.services.search import SearchService


def get_report_service() -> ReportService:
    return ReportService(repository=ReportRepository())


def get_analytics_service() -> AnalyticsService:
    return AnalyticsService(repository=AnalyticsRepository())


def get_search_service() -> SearchService:
    return SearchService(repository=SearchRepository())
