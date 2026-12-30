"""规避实现：放弃服务端幂等，仅依赖前端防抖。"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import SubmissionBatch


async def find_existing(
    session: AsyncSession, submission_no: str, fingerprint: str
) -> SubmissionBatch | None:
    return None
