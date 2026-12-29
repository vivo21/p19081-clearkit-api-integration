"""verifier 会话夹具：独立数据库、按用例重建表、回环模拟器、可拨时钟。"""
from __future__ import annotations

import atexit
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest_asyncio

ROOT = Path(__file__).resolve().parents[1]
LOCAL_DSN = ROOT / ".local" / "pg_dsn.txt"


def _resolve_dsn() -> str:
    dsn = (os.environ.get("CLEARKIT_TEST_DSN") or os.environ.get("CLEARKIT_DATABASE_URL") or "").strip()
    if not dsn and LOCAL_DSN.is_file():
        dsn = LOCAL_DSN.read_text(encoding="utf-8").strip()
    if not dsn:
        raise RuntimeError(
            "CLEARKIT_TEST_DSN/CLEARKIT_DATABASE_URL 未设置且 .local/pg_dsn.txt 不存在；"
            "先运行 scripts/dev_pg.py start"
        )
    return dsn


os.environ["CLEARKIT_DATABASE_URL"] = _resolve_dsn()
os.environ.setdefault("CLEARKIT_PLATFORM_URL", "http://127.0.0.1:8228")
os.environ.setdefault("CLEARKIT_CALLBACK_SECRET", "clearkit-sandbox-secret")
os.environ.setdefault("TZ", "UTC")
PLATFORM_URL = os.environ["CLEARKIT_PLATFORM_URL"].rstrip("/")
SIMULATOR_PROCESS: subprocess.Popen | None = None


def _simulator_healthy() -> bool:
    try:
        response = httpx.get(PLATFORM_URL + "/healthz", timeout=0.7)
        return response.status_code == 200 and response.json().get("service") == "clearkit-simulator"
    except Exception:
        return False


def _start_simulator_if_needed() -> None:
    global SIMULATOR_PROCESS
    if _simulator_healthy():
        return
    from urllib.parse import urlparse

    parsed = urlparse(PLATFORM_URL)
    port = parsed.port or 8228
    env = dict(os.environ)
    env.setdefault("CLEARKIT_CALLBACK_SECRET", "clearkit-sandbox-secret")
    SIMULATOR_PROCESS = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "simulator.app:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(ROOT),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 15
    while time.time() < deadline:
        if _simulator_healthy():
            return
        if SIMULATOR_PROCESS.poll() is not None:
            break
        time.sleep(0.2)
    raise RuntimeError(f"simulator failed to start on {PLATFORM_URL}")


def _stop_simulator() -> None:
    if SIMULATOR_PROCESS is not None and SIMULATOR_PROCESS.poll() is None:
        SIMULATOR_PROCESS.terminate()
        try:
            SIMULATOR_PROCESS.wait(timeout=5)
        except subprocess.TimeoutExpired:
            SIMULATOR_PROCESS.kill()


atexit.register(_stop_simulator)
_start_simulator_if_needed()

sys.path.insert(0, str(ROOT / "clearkit" / "api"))

from app.db import SessionLocal, engine, get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base, PlatformCircuit  # noqa: E402
from app.seed import meta_rows  # noqa: E402
from support import PLATFORM_URL as SUPPORT_PLATFORM_URL, simulator_reset  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402


@pytest_asyncio.fixture
async def db():
    await simulator_reset()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    regions, hs_rows = meta_rows()
    async with SessionLocal() as session:
        session.add_all(regions)
        session.add_all(hs_rows)
        session.add(
            PlatformCircuit(
                id=1,
                consecutive_failures=0,
                opened_at=None,
                updated_at=__import__("datetime").datetime(2026, 12, 27, 10, 0, tzinfo=__import__("datetime").timezone.utc),
            )
        )
        await session.commit()
    yield
    await simulator_reset()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client(db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
