from apps.users.repositories import UserRepository
from apps.users.services import UserService


def get_user_service() -> UserService:
    return UserService(repository=UserRepository())
