from __future__ import annotations

import pytest
from sqlalchemy import func, select


def test_group_template_seed_catalog_covers_eight_required_groups() -> None:
    from app.infrastructure.db.seeds.group_templates import GROUP_TEMPLATE_SEEDS

    assert len(GROUP_TEMPLATE_SEEDS) == 8
    assert {seed.group_code for seed in GROUP_TEMPLATE_SEEDS} == {
        "policy_regulators",
        "macro_fast_money",
        "long_only_allocators",
        "cta_quant_trend",
        "market_makers",
        "corporate_hedgers",
        "media_sellside",
        "retail_social",
    }


@pytest.mark.asyncio
async def test_seed_group_templates_is_idempotent(db_session) -> None:
    from app.infrastructure.db.models import GroupTemplate
    from app.infrastructure.db.repositories.group_templates import GroupTemplateRepository
    from app.infrastructure.db.seeds.group_templates import GROUP_TEMPLATE_SEEDS, seed_group_templates

    repository = GroupTemplateRepository(db_session)

    first = await seed_group_templates(repository, GROUP_TEMPLATE_SEEDS)
    await db_session.commit()
    second = await seed_group_templates(repository, GROUP_TEMPLATE_SEEDS)
    await db_session.commit()

    count = await db_session.scalar(select(func.count()).select_from(GroupTemplate))

    assert first.created == 8
    assert second.updated == 8
    assert count == 8
