from __future__ import annotations

from typing import NoReturn

from fastapi import HTTPException, status


def not_implemented(operation_id: str) -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"{operation_id} is scaffolded but not implemented yet.",
    )
