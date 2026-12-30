"""申报提交服务端幂等查询。"""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import SubmissionBatch


async def find_existing(
    session: AsyncSession, submission_no: str, fingerprint: str
) -> SubmissionBatch | None:
    result = await session.execute(
        select(SubmissionBatch)
        .where(SubmissionBatch.submission_no == submission_no)
        .order_by(SubmissionBatch.id)
    )
    batch = result.scalars().first()
    if batch is None:
        return None
    if batch.request_fingerprint != fingerprint:
        raise HTTPException(
            status_code=409,
            detail={"code": "submission_payload_conflict", "message": "申报号已存在且内容不一致"},
        )
    return batch
