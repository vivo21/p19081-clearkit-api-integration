"""AC: 页面申报与状态流转正常（真实 uvicorn + vite preview + Edge/Playwright）。"""
from __future__ import annotations

import asyncio
import os
import shutil
import socket
import subprocess
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from playwright.async_api import async_playwright

from support import (
    BUSINESS_DATE,
    HS_ZERO,
    NOW_TEXT,
    callback_payload,
    encode_payload,
    sign_bytes,
)

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "clearkit" / "web"
API_DIR = ROOT / "clearkit" / "api"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _node() -> str:
    node = os.environ.get("NODE") or shutil.which("node")
    if not node:
        raise RuntimeError("node 未找到；设置 NODE 或把 Node 22.23.4 放到 PATH")
    return node


def _edge() -> str:
    candidates = [
        os.environ.get("EDGE_PATH", ""),
        "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
        "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise RuntimeError("Microsoft Edge 未找到；设置 EDGE_PATH")


async def _wait_http(url: str, timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    last_error: Exception | None = None
    async with httpx.AsyncClient(timeout=2) as client:
        while time.time() < deadline:
            try:
                response = await client.get(url)
                if response.status_code < 500:
                    return
            except Exception as exc:  # noqa: BLE001
                last_error = exc
            await asyncio.sleep(0.2)
    raise RuntimeError(f"{url} did not become ready: {last_error}")


def _terminate(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=6)
    except subprocess.TimeoutExpired:
        process.kill()


@asynccontextmanager
async def _servers():
    api_port = _free_port()
    web_port = _free_port()
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    backend = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(api_port),
        ],
        cwd=str(API_DIR),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    node = _node()
    build_env = dict(env)
    build_env["VITE_API_URL"] = f"http://127.0.0.1:{api_port}"
    try:
        tsc = subprocess.run(
            [node, "node_modules/typescript/bin/tsc", "--noEmit"],
            cwd=str(WEB),
            env=build_env,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        if tsc.returncode != 0:
            raise RuntimeError("前端类型检查失败:\n" + tsc.stdout)
        build = subprocess.run(
            [node, "node_modules/vite/bin/vite.js", "build"],
            cwd=str(WEB),
            env=build_env,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        if build.returncode != 0:
            raise RuntimeError("前端构建失败:\n" + build.stdout)
        preview = subprocess.Popen(
            [
                node,
                "node_modules/vite/bin/vite.js",
                "preview",
                "--host",
                "127.0.0.1",
                "--port",
                str(web_port),
                "--strictPort",
            ],
            cwd=str(WEB),
            env=build_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            await _wait_http(f"http://127.0.0.1:{api_port}/healthz")
            await _wait_http(f"http://127.0.0.1:{web_port}/")
            yield api_port, web_port
        finally:
            _terminate(preview)
    finally:
        _terminate(backend)


async def test_page_declaration_and_status_flow(client):
    async with _servers() as (api_port, web_port):
        api_url = f"http://127.0.0.1:{api_port}"
        web_url = f"http://127.0.0.1:{web_port}"
        declaration_no: str | None = None
        receipt_no: str | None = None
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=_edge(), headless=True)
            try:
                context = await browser.new_context(
                    viewport={"width": 1440, "height": 900}, locale="zh-CN"
                )
                page = await context.new_page()
                await page.goto(web_url, wait_until="domcontentloaded")
                await page.get_by_role("heading", name="ClearKit 清关申报联调台").wait_for()
                await page.get_by_label("申报号").fill("UI-E2E-001")
                await page.get_by_label("订单号").fill("ORD-UI-E2E-001")
                await page.get_by_label("目的关区").select_option(value="EAST")
                await page.get_by_label("商品编码").select_option(value=HS_ZERO)
                await page.get_by_label("申报金额（元）").fill("2345.67")
                await page.get_by_label("业务日期").fill(BUSINESS_DATE)
                await page.get_by_role("button", name="提交申报").click()
                await page.locator(".result-title", has_text="申报已提交").wait_for(timeout=15000)

                async with httpx.AsyncClient(base_url=api_url, timeout=10) as api:
                    listed = await api.get("/api/v1/declarations", params={"limit": 50})
                    assert listed.status_code == 200
                    found = next(
                        item
                        for item in listed.json()["items"]
                        if item["submission_no"] == "UI-E2E-001"
                    )
                    declaration_no = found["declaration_no"]
                    receipt_no = found["receipt_no"]
                    assert found["status"] == "submitted"
                    assert found["declared_value_cents"] == 234_567

                    payload = callback_payload(
                        declaration_no,
                        version=2,
                        status="released",
                        declared_value_cents=found["declared_value_cents"],
                        tax_cents=found["expected_tax_cents"],
                    )
                    raw = encode_payload(payload)
                    callback = await api.post(
                        "/api/v1/callbacks/customs",
                        content=raw,
                        headers={
                            "Content-Type": "application/json",
                            "X-ClearKit-Signature": sign_bytes(raw),
                            "X-ClearKit-Now": NOW_TEXT,
                        },
                    )
                    assert callback.status_code == 200, callback.text
                    assert callback.json()["applied"] is True

                await page.get_by_role("button", name="刷新列表").click()
                detail = page.locator('aside[aria-label="申报详情"]')
                await detail.locator(".status-released").wait_for(timeout=15000)
                assert await detail.get_by_text("已放行", exact=True).count() >= 1
                assert await page.get_by_text(declaration_no, exact=True).count() >= 1
                assert receipt_no and await page.get_by_text(receipt_no, exact=True).count() >= 1
            finally:
                await browser.close()
