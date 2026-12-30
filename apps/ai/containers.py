from apps.ai.repositories import (
    AiAcademicsContextRepository,
    AiFinanceContextRepository,
    AiRoleContextRepository,
    AIUsageLogRepository,
    ParentReportRepository,
)
from apps.ai.services.assistant import AssistantChatService
from apps.ai.services.client import GeminiClient
from apps.ai.services.insights import DashboardInsightsService
from apps.ai.services.message_gen import OutreachMessageService
from apps.ai.services.parent_report import ParentReportService
from apps.ai.services.parent_report_delivery import ParentReportDeliveryService
from apps.ai.services.usage_limit import AIUsageLimitService
from apps.notifications.services.telegram_parent_service import TelegramParentService


def get_ai_usage_limit_service() -> AIUsageLimitService:
    return AIUsageLimitService(repository=AIUsageLogRepository())


def get_assistant_chat_service() -> AssistantChatService:
    return AssistantChatService(
        client=GeminiClient(),
        academics_repo=AiAcademicsContextRepository(),
        finance_repo=AiFinanceContextRepository(),
        roles_repo=AiRoleContextRepository(),
    )


def get_dashboard_insights_service() -> DashboardInsightsService:
    return DashboardInsightsService(client=GeminiClient())


def get_outreach_message_service() -> OutreachMessageService:
    return OutreachMessageService(client=GeminiClient())


def get_parent_report_service() -> ParentReportService:
    return ParentReportService(
        repository=ParentReportRepository(),
        client=GeminiClient(),
    )


def get_parent_report_delivery_service() -> ParentReportDeliveryService:
    return ParentReportDeliveryService(
        repository=AIUsageLogRepository(),
        telegram_service=TelegramParentService(),
    )
