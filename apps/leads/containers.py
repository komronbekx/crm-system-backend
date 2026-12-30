from apps.leads.repositories import LeadRepository, PublicLeadRepository
from apps.leads.repositories.webhook import LeadWebhookRepository
from apps.leads.services.lead import LeadService
from apps.leads.services.public import PublicLeadService
from apps.leads.services.webhook import LeadWebhookService


def get_lead_service() -> LeadService:
    return LeadService(repository=LeadRepository())


def get_public_lead_service() -> PublicLeadService:
    return PublicLeadService(repository=PublicLeadRepository())


def get_lead_webhook_service() -> LeadWebhookService:
    return LeadWebhookService(repository=LeadWebhookRepository())
