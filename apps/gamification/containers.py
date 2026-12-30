from apps.gamification.repositories import GamificationRepository
from apps.gamification.services.gamification import GamificationService


def get_gamification_service() -> GamificationService:
    return GamificationService(repository=GamificationRepository())
