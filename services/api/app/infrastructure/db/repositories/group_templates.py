from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import select

from app.infrastructure.db.models import GroupTemplate
from app.infrastructure.db.repositories.base import Repository


@dataclass(slots=True)
class UpsertResult:
    template: GroupTemplate
    created: bool


class GroupTemplateRepository(Repository[GroupTemplate]):
    model = GroupTemplate

    async def list_active(self) -> list[GroupTemplate]:
        stmt = select(GroupTemplate).where(GroupTemplate.is_active.is_(True)).order_by(GroupTemplate.group_code.asc())
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_group_code(self, group_code: str) -> GroupTemplate | None:
        stmt = select(GroupTemplate).where(GroupTemplate.group_code == group_code)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def upsert(
        self,
        *,
        group_code: str,
        name: str,
        objective: str,
        risk_preference: str,
        information_access: str,
        reaction_lag,
        constraints: Sequence[str],
        error_patterns: Sequence[str],
        amplifier_role: str | None,
        template_version: int = 1,
        is_active: bool = True,
    ) -> UpsertResult:
        existing = await self.get_by_group_code(group_code)
        if existing is None:
            template = GroupTemplate(
                group_code=group_code,
                name=name,
                objective=objective,
                risk_preference=risk_preference,
                information_access=information_access,
                reaction_lag=reaction_lag,
                constraints=list(constraints),
                error_patterns=list(error_patterns),
                amplifier_role=amplifier_role,
                template_version=template_version,
                is_active=is_active,
            )
            await self.add(template)
            return UpsertResult(template=template, created=True)

        existing.name = name
        existing.objective = objective
        existing.risk_preference = risk_preference
        existing.information_access = information_access
        existing.reaction_lag = reaction_lag
        existing.constraints = list(constraints)
        existing.error_patterns = list(error_patterns)
        existing.amplifier_role = amplifier_role
        existing.template_version = template_version
        existing.is_active = is_active
        await self.flush()
        return UpsertResult(template=existing, created=False)
