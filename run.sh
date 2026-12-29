#!/usr/bin/env bash
# ClearKit 一键复现：离线 Python 依赖、独立 PostgreSQL 17.6、迁移、seed、32 例 verifier。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [[ ! -x ".venv/Scripts/python.exe" && ! -x ".venv/bin/python" ]]; then
  PY_BOOT="${PYTHON_BIN:-python}"
  echo "[run] create venv with $($PY_BOOT --version 2>&1)"
  "$PY_BOOT" -m venv .venv
fi
if [[ -x ".venv/Scripts/python.exe" ]]; then
  VENV_PY="$ROOT/.venv/Scripts/python.exe"
else
  VENV_PY="$ROOT/.venv/bin/python"
fi
echo "[run] python: $("$VENV_PY" --version)"

echo "[run] install backend/test dependencies from offline wheelhouse"
"$VENV_PY" -m pip install --disable-pip-version-check --no-input --no-index \
  --find-links wheelhouse -r clearkit/api/requirements.txt

export PG_BIN="${PG_BIN:-}"
if [[ -z "${PG_BIN}" ]]; then
  if ! command -v psql >/dev/null 2>&1; then
    echo "[run] PG_BIN is required: set it to PostgreSQL 17.6 bin directory" >&2
    exit 2
  fi
fi

echo "[run] start isolated PostgreSQL 17.6"
"$VENV_PY" scripts/dev_pg.py start
DSN="$(tr -d '\r\n' < .local/pg_dsn.txt)"
export CLEARKIT_DATABASE_URL="$DSN"
export CLEARKIT_TEST_DSN="$DSN"
export CLEARKIT_PLATFORM_URL="${CLEARKIT_PLATFORM_URL:-http://127.0.0.1:8228}"
export CLEARKIT_CALLBACK_SECRET="${CLEARKIT_CALLBACK_SECRET:-clearkit-sandbox-secret}"
export CLEARKIT_SEED="${CLEARKIT_SEED:-20261227}"
export TZ=UTC
export PYTHONIOENCODING=utf-8
export PYTHONDONTWRITEBYTECODE=1

echo "[run] reset schema, migrate and seed"
"$VENV_PY" scripts/reset_db.py
(
  cd clearkit/api
  "$VENV_PY" -m alembic upgrade head
  "$VENV_PY" -m app.seed clear
)

NODE_BIN="${NODE:-$(command -v node || true)}"
if [[ -z "$NODE_BIN" ]]; then
  echo "[run] Node 22.23.4 not found: set NODE or add node to PATH" >&2
  exit 2
fi
echo "[run] node: $("$NODE_BIN" --version)"
PNPM_BIN="${PNPM:-$(command -v pnpm || true)}"
if [[ -z "$PNPM_BIN" ]]; then
  echo "[run] pnpm not found: set PNPM or add pnpm to PATH" >&2
  exit 2
fi
echo "[run] install frontend lockfile (lifecycle scripts disabled; esbuild binary comes from the lockfile)"
(
  cd clearkit/web
  if [[ "$PNPM_BIN" == *.cjs || "$PNPM_BIN" == *.mjs || "$PNPM_BIN" == *.js ]]; then
    "$NODE_BIN" "$PNPM_BIN" install --ignore-scripts --frozen-lockfile
  else
    "$PNPM_BIN" install --ignore-scripts --frozen-lockfile
  fi
)

export NODE="$NODE_BIN"
echo "[run] run verifier (32 cases; simulator is started on loopback by verifier/conftest.py if absent)"
set +e
(
  cd verifier
  "$VENV_PY" -m pytest "$@"
)
STATUS=$?
set -e
echo "[run] verifier exit=$STATUS"
exit "$STATUS"
