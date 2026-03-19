from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed the canonical group template catalog.")
    parser.add_argument(
        "--scope",
        choices=("global",),
        default="global",
        help="Template scope. P0 stores the catalog globally.",
    )
    parser.add_argument(
        "--workspace-id",
        default=None,
        help="Accepted for forward compatibility. Current P0 seed remains global.",
    )
    return parser.parse_args()


async def main() -> None:
    from app.infrastructure.db.repositories.group_templates import GroupTemplateRepository
    from app.infrastructure.db.seeds.group_templates import GROUP_TEMPLATE_SEEDS, seed_group_templates
    from app.infrastructure.db.session import SessionLocal

    args = parse_args()
    async with SessionLocal() as session:
        repository = GroupTemplateRepository(session)
        result = await seed_group_templates(repository, GROUP_TEMPLATE_SEEDS)
        await session.commit()

    scope = args.scope
    workspace_hint = f" workspace_id={args.workspace_id}" if args.workspace_id else ""
    print(
        f"group template seed applied scope={scope}{workspace_hint} "
        f"created={result.created} updated={result.updated}"
    )


if __name__ == "__main__":
    asyncio.run(main())
