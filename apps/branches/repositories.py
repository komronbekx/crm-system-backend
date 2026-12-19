from uuid import UUID

from django.db.models import QuerySet

from apps.branches.models import Branch


class BranchRepository:
    def list_by_center(
        self,
        *,
        center_id: UUID,
        is_active: bool | None = None,
    ) -> QuerySet[Branch]:
        queryset = Branch.objects.filter(center_id=center_id)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active)
        return queryset

    def get_by_id_in_center(
        self,
        *,
        branch_id: UUID,
        center_id: UUID,
    ) -> Branch | None:
        return Branch.objects.filter(id=branch_id, center_id=center_id).first()

    def exists_by_name_in_center(
        self,
        *,
        center_id: UUID,
        name: str,
        exclude_id: UUID | None = None,
    ) -> bool:
        queryset = Branch.objects.filter(center_id=center_id, name__iexact=name)
        if exclude_id is not None:
            queryset = queryset.exclude(id=exclude_id)
        return queryset.exists()

    def create(
        self,
        *,
        center_id: UUID,
        name: str,
        address: str,
        phone_number: str,
    ) -> Branch:
        return Branch.objects.create(
            center_id=center_id,
            name=name,
            address=address,
            phone_number=phone_number,
        )

    def update(
        self,
        *,
        branch: Branch,
        name: str | None = None,
        address: str | None = None,
        phone_number: str | None = None,
        is_active: bool | None = None,
    ) -> Branch:
        update_fields: list[str] = []
        if name is not None:
            branch.name = name
            update_fields.append("name")
        if address is not None:
            branch.address = address
            update_fields.append("address")
        if phone_number is not None:
            branch.phone_number = phone_number
            update_fields.append("phone_number")
        if is_active is not None:
            branch.is_active = is_active
            update_fields.append("is_active")

        if update_fields:
            branch.save(update_fields=update_fields)
        return branch
