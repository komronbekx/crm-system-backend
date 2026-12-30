from apps.users.repositories import UserRepository
from apps.users.services import UserService, UserSettingsService


def get_user_service() -> UserService:
    return UserService(repository=UserRepository())


def get_user_settings_service() -> UserSettingsService:
    return UserSettingsService()
