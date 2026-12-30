from .repositories import HealthRepository
from .services import DemoService, HealthService


def get_health_service() -> HealthService:
    return HealthService(health_repo=HealthRepository())


def get_demo_service() -> DemoService:
    return DemoService()
