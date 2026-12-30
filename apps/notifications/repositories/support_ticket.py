from apps.notifications.models import SupportTicket


class SupportTicketRepository:
    def get_by_user_chat_id(self, user_chat_id: int) -> SupportTicket | None:
        return SupportTicket.objects.filter(user_chat_id=user_chat_id).first()

    def get_by_topic_id(self, topic_id: int) -> SupportTicket | None:
        return SupportTicket.objects.filter(topic_id=topic_id).first()

    def create(
        self,
        *,
        user_chat_id: int,
        topic_id: int,
        full_name: str,
        username: str,
    ) -> SupportTicket:
        return SupportTicket.objects.create(
            user_chat_id=user_chat_id,
            topic_id=topic_id,
            full_name=full_name,
            username=username,
        )

    def update_profile(
        self,
        ticket: SupportTicket,
        *,
        full_name: str,
        username: str,
    ) -> SupportTicket:
        ticket.full_name = full_name
        ticket.username = username
        ticket.save(update_fields=["full_name", "username", "updated_at"])
        return ticket

    def update_topic_id(self, ticket: SupportTicket, topic_id: int) -> SupportTicket:
        ticket.topic_id = topic_id
        ticket.save(update_fields=["topic_id", "updated_at"])
        return ticket
