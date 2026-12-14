from apps.reports.repositories import ReportRepository
from apps.reports.services import ReportService


def get_report_service() -> ReportService:
    return ReportService(repository=ReportRepository())
