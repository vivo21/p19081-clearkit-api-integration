"""补资料重提：校验必交单证、版本递增并落一条补件记录。"""
from __future__ import annotations

import datetime as dt

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Declaration, SupplementRecord
from app.schemas import SupplementCreate


async def apply_supplement(
    session: AsyncSession,
    declaration: Declaration,
    payload: SupplementCreate,
    now: dt.datetime,
) -> None:
    documents = [item.strip() for item in payload.documents if item.strip()]
    missing = [name for name in settings.required_documents if name not in documents]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={"code": "missing_documents", "message": "缺少补件：" + "、".join(missing)},
        )
    new_version = declaration.version + 1
    session.add(
        SupplementRecord(
            declaration_no=declaration.declaration_no,
            version=new_version,
            documents=documents,
            note=payload.note,
            created_at=now,
        )
    )
    declaration.status = "submitted"
    declaration.version = new_version
    declaration.updated_at = now
