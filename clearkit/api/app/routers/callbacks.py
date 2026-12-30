from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.clock import logical_now
from app.db import get_session
from app.schemas import CallbackAck, CallbackEventOut
from app.services import core, signing

router = APIRouter(prefix="/api/v1", tags=["回执"])


@router.post("/callbacks/customs", response_model=CallbackAck)
async def customs_callback(
    request: Request, session: AsyncSession = Depends(get_session)
) -> CallbackAck:
    raw_body = await request.body()
    signature = request.headers.get("X-ClearKit-Signature", "")
    if not signing.verify_signature(raw_body, signature):
        raise HTTPException(
            status_code=401,
            detail={"code": "callback_signature_invalid", "message": "回执签名无效"},
        )
    return await core.process_callback(session, raw_body, signature, logical_now(request))


@router.get("/callbacks/events/{event_id}", response_model=CallbackEventOut)
async def callback_event(
    event_id: str, session: AsyncSession = Depends(get_session)
) -> CallbackEventOut:
    return await core.get_callback_event(session, event_id)
