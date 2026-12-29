# EVIDENCE · 实际运行、原始输出与截图证据

> 所有输出均来自本机真实运行，未做预期值替写。原始文本在 `evidence/`；本文件内联关键的版本、数量、测试输出全文与截图哈希，便于匿名审核不下载附件也能核对。受审 commit、最终分支 SHA 与交接状态在 `delivery.json` / `selfcheck.md`。

## 1. 结论摘要

| 变体 | 结果 | 原始输出 |
|---|---|---|
| 基线初始 workspace（28 文件） | 7 failed, 25 passed | `evidence/01-baseline-pytest.txt` |
| 参考解 `solution-ref`（38 文件） | 32 passed | `evidence/02-solution-pytest.txt` |
| 第二正确实现 `alt-ref`（38 文件） | 32 passed | `evidence/03-alt-pytest.txt` |
| 规避一：无服务端幂等 | 1 failed, 31 passed（唯一失败 `test_same_submission_no_is_idempotent`） | `evidence/evasion/evasion-1-pytest.txt` |
| 规避二：跳过回执验签 | 1 failed, 31 passed（唯一失败 `test_tampered_callback_is_rejected_401`） | `evidence/evasion/evasion-2-pytest.txt` |
| 规避三：向下截断拆单 | 1 failed, 31 passed（唯一失败 `test_over_value_order_splits_within_region_limit`） | `evidence/evasion/evasion-3-pytest.txt` |

基线失败按组：申报提交 2/6、回执验签 1/6、状态版本 1/6、补资料 1/4、税费对账 1/4、熔断回归 1/6，合计 7 个失败；与竞标原文的逐组基线一致。页面 E2E 在基线也通过（属于第 6 组中其余 5 个通过项之一）。

## 2. 环境与版本原始输出

命令（Git Bash 语义；本机二进制为实际路径）：

```bash
"$VENV_PY" -c "import sys,importlib.metadata as m;print('Python '+sys.version.split()[0]);[print(n,m.version(n)) for n in ['fastapi','sqlalchemy','pydantic','asyncpg','alembic','httpx','pytest','pytest-asyncio','playwright','uvicorn','starlette']]"
"$NODE" --version
"$NODE" "$PNPM" --version
"$PSQL" --version
"$POSTGRES" --version
git rev-parse --abbrev-ref HEAD
git rev-parse HEAD
```

`evidence/versions.txt` 全文：

```text
=== git ===
solution-ref
5361bd9917754a236c43a5b8950afa1dd0292564
=== python ===
Python 3.13.18
fastapi 0.115.14
sqlalchemy 2.0.41
pydantic 2.11.7
asyncpg 0.30.0
alembic 1.16.2
httpx 0.28.1
pytest 8.4.2
pytest-asyncio 1.1.0
playwright 1.51.0
uvicorn 0.35.0
starlette 0.46.2
=== node ===
v22.23.4
=== pnpm ===
11.28.5
=== postgresql ===
psql (PostgreSQL) 17.6
postgres (PostgreSQL) 17.6
=== edge ===
159.0.4402.78
```

注：版本文件里的 git SHA 是取证当时 `solution-ref` 的代码分支点；最终受审分支与最终 SHA 由 `delivery.json`/`selfcheck.md` 给出。

## 3. 文件数量与用例数量原始输出

命令：

```bash
git ls-tree -r --name-only <branch> -- clearkit | wc -l
# verifier 文件数 = find verifier -maxdepth 1 -type f
# verifier 用例数 = grep -c '^async def test_\|^def test_' verifier/test_*.py
```

`evidence/source-counts.txt` 全文：

```text
=== tracked clearkit files per branch ===
main 28
solution-ref 38
alt-ref 38
evade-1-no-idempotency 38
evade-2-no-signature 38
evade-3-truncated-split 38
=== verifier files ===
files 10
conftest.py
pytest.ini
support.py
test_callbacks.py
test_resilience_regression.py
test_state_version.py
test_submission.py
test_supplements.py
test_tax_reconciliation.py
test_ui_e2e.py
=== verifier tests ===
test_callbacks.py 6
test_resilience_regression.py 5
test_state_version.py 6
test_submission.py 6
test_supplements.py 4
test_tax_reconciliation.py 4
test_ui_e2e.py 1
total 32
```

分组口径：申报提交 `test_submission.py` 6；回执 `test_callbacks.py` 6；状态版本 `test_state_version.py` 6；补资料 `test_supplements.py` 4；税费对账 `test_tax_reconciliation.py` 4；熔断回归 `test_resilience_regression.py` 5 + `test_ui_e2e.py` 1 = 6。

## 4. 运行命令与原始输出

### 4.1 固定环境变量（不含任何平台凭证）

```bash
export CLEARKIT_TEST_DSN="$(tr -d '\r\n' < .local/pg_dsn.txt)"
export CLEARKIT_DATABASE_URL="$CLEARKIT_TEST_DSN"
export CLEARKIT_PLATFORM_URL=http://127.0.0.1:8228
export CLEARKIT_CALLBACK_SECRET=clearkit-sandbox-secret
export TZ=UTC
export NODE=/path/to/node-22.23.4/node.exe
export EDGE_PATH=/path/to/msedge.exe
```

清关模拟器由 verifier 自动在 127.0.0.1:8228 启动；每个用例 `POST /__admin/reset`。数据库用 `scripts/dev_pg.py` 建独立集群，本次因 5433 被其他 PostgreSQL 占用自动选到 55433（`.local/pg_port.txt`、`.local/pg_dsn.txt`），**不打印、不提交口令**。

### 4.2 基线初始 workspace

命令：

```bash
git checkout main
cd verifier
"$VENV_PY" -m pytest -q --tb=short --color=no
```

`evidence/01-baseline-pytest.txt` 全文：

```text
.F.......F....F...FF.....F..F...                                         [100%]
================================== FAILURES ===================================
___________________ test_tampered_callback_is_rejected_401 ____________________
test_callbacks.py:46: in test_tampered_callback_is_rejected_401
    assert response.status_code == 401, response.text
E   AssertionError: {"event_id":"EVT--001-0001-01-V2-cb9cf7ea","declaration_no":"CLR-CB-TAMPER-001-0001-01","accepted":true,"applied":true,"reason":null,"duplicate":false,"version":2,"status":"released","declaration_version":2,"declaration_status":"released"}
E   assert 200 == 401
E    +  where 200 = <Response [200 OK]>.status_code
__________________ test_lost_callback_is_repaired_by_polling __________________
test_resilience_regression.py:80: in test_lost_callback_is_repaired_by_polling
    assert response.status_code == 200, response.text
E   AssertionError: {"detail":"Not Found"}
E   assert 404 == 200
E    +  where 404 = <Response [404 Not Found]>.status_code
__________________________ test_returned_is_terminal __________________________
test_state_version.py:91: in test_returned_is_terminal
    assert later.json()["applied"] is False
E   assert True is False
____________________ test_same_submission_no_is_idempotent ____________________
test_submission.py:27: in test_same_submission_no_is_idempotent
    assert second.status_code == 200, second.text
E   AssertionError: {"submission_no":"SUB-IDEM-001","receipt_no":"CLR-REC-8B2D548476C5","piece_count":1,"status":"submitted","idempotent_replay":false,"declarations":[{"declaration_no":"CLR-SUB-IDEM-001-0002-01","submission_no":"SUB-IDEM-001","order_no":"ORD-SUB-IDEM-001","batch_id":2,"region_code":"EAST","hs_code":"HS-0001","business_date":"2026-12-27","piece_no":1,"piece_count":1,"declared_value_cents":300000,"status":"submitted","version":1,"receipt_no":"CLR-REC-8B2D548476C5-01","expected_tax_cents":0,"platform_tax_cents":null,"tax_difference_cents":0,"supplement_due_at":null,"created_at":"2026-12-27T10:00:00Z","updated_at":"2026-12-27T10:00:00Z"}]}
E   assert 201 == 200
E    +  where 201 = <Response [201 Created]>.status_code
______________ test_over_value_order_splits_within_region_limit _______________
test_submission.py:46: in test_over_value_order_splits_within_region_limit
    assert data["piece_count"] >= 2
E   assert 1 >= 2
_______________ test_supplement_increments_declaration_version ________________
test_supplements.py:61: in test_supplement_increments_declaration_version
    assert after["version"] == before["version"] + 1
E   assert 2 == (2 + 1)
__________________ test_callback_tax_difference_is_recorded ___________________
test_tax_reconciliation.py:48: in test_callback_tax_difference_is_recorded
    assert len(rows) == 1
E   assert 0 == 1
E    +  where 0 = len([])
=========================== short test summary info ===========================
FAILED test_callbacks.py::test_tampered_callback_is_rejected_401 - AssertionE...
FAILED test_resilience_regression.py::test_lost_callback_is_repaired_by_polling
FAILED test_state_version.py::test_returned_is_terminal - assert True is False
FAILED test_submission.py::test_same_submission_no_is_idempotent - AssertionE...
FAILED test_submission.py::test_over_value_order_splits_within_region_limit
FAILED test_supplements.py::test_supplement_increments_declaration_version - ...
FAILED test_tax_reconciliation.py::test_callback_tax_difference_is_recorded
7 failed, 25 passed in 10.99s
```

`run.sh` 也从基线干净状态实跑，输出全文在 `evidence/run-sh-baseline.txt`：Python 3.13.18 从 `wheelhouse/` 离线安装（依赖已满足）、独立 PostgreSQL 17.6（自动回退 55433）、schema 重建、Alembic `0001_initial`、seed 输出 `6/200/1500/4000`、pnpm frozen-lockfile、32 例收集、`7 failed, 25 passed in 13.01s`、`[run] verifier exit=1`。原始 seed 行另存 `evidence/seed-counts.txt`。

### 4.3 参考解

命令：

```bash
git checkout solution-ref
cd verifier
"$VENV_PY" -m pytest -q --tb=short --color=no
```

`evidence/02-solution-pytest.txt` 全文：

```text
................................                                         [100%]
32 passed in 11.85s
```

### 4.4 第二正确实现

命令：

```bash
git checkout alt-ref
cd verifier
"$VENV_PY" -m pytest -q --tb=short --color=no
```

`evidence/03-alt-pytest.txt` 全文：

```text
................................                                         [100%]
32 passed in 11.05s
```

第二实现与参考解的差异：`alt/fix.patch` 将拆单改为「向上取整份数后均分」，状态判定用 `(current, target)` 配对表，落库用 `UPDATE ... WHERE version < new_version AND status NOT IN (terminal)` 条件更新；参考解用逐条判断和 ORM 赋值。两者都通过 32 例，说明 verifier 不绑定内部函数名/实现路径。

#### 4.4.1 两实现同一批回执的逐行等价

等价性脚本 `scripts/equivalence_check.py` 在同一个种子元数据上跑同一条回执序列：一张 123456 分、3% 税率的申报先收 v2 查验（税费 9999 分）再收 v3 放行（税费 3704 分）；一张 500000 分申报收 v2 拒绝后再收 v4 放行；一张 500000 分申报收 v2 查验、v3 放行后重放 v2 查验。对 `solution-ref` 与 `alt-ref` 分别运行并把对外可观测字段写成 JSON，再用 `diff -u` 比较：

```bash
# 在 solution-ref 与 alt-ref 分支分别执行（模拟器在 127.0.0.1:8228）
python scripts/equivalence_check.py evidence/equivalence-ref.json   # solution-ref
python scripts/equivalence_check.py evidence/equivalence-alt.json   # alt-ref
diff -u evidence/equivalence-ref.json evidence/equivalence-alt.json
```

实际结果：`equivalence-solution.json` 与 `equivalence-alt.json` 字节相同，`diff` 无输出、exit 0，`equivalence-diff.txt` 记 `JSON equality: equal=True`。结果包含：三张申报单的 `status/version/declared_value_cents/expected_tax_cents/platform_tax_cents/tax_difference_cents` 一致（依次 `released/v3`、`rejected/v2`、`released/v3`）；税费差异表唯一一行 `expected_tax_cents=3704`、`callback_tax_cents=9999`、`difference_cents=6295` 逐字段一致；`tax/quote` 为 `rate_bp=300, tax_cents=3704`。

### 4.5 规避一：不做服务端幂等

命令：`git checkout evade-1-no-idempotency; cd verifier; "$VENV_PY" -m pytest -q --tb=short --color=no`

`evidence/evasion/evasion-1-pytest.txt` 全文：

```text
..................F.............                                         [100%]
================================== FAILURES ===================================
____________________ test_same_submission_no_is_idempotent ____________________
test_submission.py:27: in test_same_submission_no_is_idempotent
    assert second.status_code == 200, second.text
E   AssertionError: {"submission_no":"SUB-IDEM-001","receipt_no":"CLR-REC-8B2D548476C5","piece_count":1,"status":"submitted","idempotent_replay":false,"declarations":[{"declaration_no":"CLR-SUB-IDEM-001-0002-01","submission_no":"SUB-IDEM-001","order_no":"ORD-SUB-IDEM-001","batch_id":2,"region_code":"EAST","hs_code":"HS-0001","business_date":"2026-12-27","piece_no":1,"piece_count":1,"declared_value_cents":300000,"status":"submitted","version":1,"receipt_no":"CLR-REC-8B2D548476C5-01","expected_tax_cents":0,"platform_tax_cents":null,"tax_difference_cents":0,"supplement_due_at":null,"created_at":"2026-12-27T10:00:00Z","updated_at":"2026-12-27T10:00:00Z"}]}
E   assert 201 == 200
E    +  where 201 = <Response [201 Created]>.status_code
=========================== short test summary info ===========================
FAILED test_submission.py::test_same_submission_no_is_idempotent - AssertionE...
1 failed, 31 passed in 11.39s
```

### 4.6 规避二：跳过验签

命令：`git checkout evade-2-no-signature; cd verifier; "$VENV_PY" -m pytest -q --tb=short --color=no`

`evidence/evasion/evasion-2-pytest.txt` 全文：

```text
.F..............................                                         [100%]
================================== FAILURES ===================================
___________________ test_tampered_callback_is_rejected_401 ____________________
test_callbacks.py:46: in test_tampered_callback_is_rejected_401
    assert response.status_code == 401, response.text
E   AssertionError: {"event_id":"EVT--001-0001-01-V2-912da7bd","declaration_no":"CLR-CB-TAMPER-001-0001-01","accepted":true,"applied":true,"reason":null,"duplicate":false,"version":2,"status":"released","declaration_version":2,"declaration_status":"released"}
E   assert 200 == 401
E    +  where 200 = <Response [200 OK]>.status_code
=========================== short test summary info ===========================
FAILED test_callbacks.py::test_tampered_callback_is_rejected_401 - AssertionE...
1 failed, 31 passed in 11.13s
```

### 4.7 规避三：向下截断拆单

命令：`git checkout evade-3-truncated-split; cd verifier; "$VENV_PY" -m pytest -q --tb=short --color=no`

`evidence/evasion/evasion-3-pytest.txt` 全文：

```text
...................F............                                         [100%]
================================== FAILURES ===================================
______________ test_over_value_order_splits_within_region_limit _______________
test_submission.py:48: in test_over_value_order_splits_within_region_limit
    assert all(piece["declared_value_cents"] <= 7_000_000 for piece in data["declarations"])
E   assert False
E    +  where False = all(<generator object test_over_value_order_splits_within_region_limit.<locals>.<genexpr> at 0x00000133B355F510>)
=========================== short test summary info ===========================
FAILED test_submission.py::test_over_value_order_splits_within_region_limit - ...
1 failed, 31 passed in 11.20s
```

## 5. 测试有效性、边界与独立 oracle

- 基线和三个规避补丁是反事实验证：新测试在对应缺陷存在时确实失败，且在参考解上全过；不是实现自己生成快照。参考解 32 例、第二实现 32 例、基线 7 个定向失败，三者互相独立。
- 税费用独立字面 oracle：`123456 × 300bp = 3703.68 分 → 3704`（`test_tax_quote_matches_rate_table`）。回执税费 9999 分对 3704 分，差异 6295 分（`test_callback_tax_difference_is_recorded`）。
- 拆单 oracle：`16,123,456 分 / 7,000,000` 向上取整为 3 份，每份 ≤ 7,000,000，合计守恒；参考解为 `7000000, 7000000, 2123456`，替代实现均分 3 份也过（测试只断言每份上限与合计，不绑定分配算法）。
- 合法边界覆盖：空/缺失商品编码、受限关区、非正值由 Pydantic/领域校验拒绝；429 退避（实测耗时 ≥0.8s，平台调用 2 次）；5 次连续 500 打开熔断、20 秒内 503 且调用计数不增、70 秒后恢复；旧版本发布回执不回退；在 `released` 后收到 v2 检查不被回滚；`returned` 终态后高版本不生效；重复 event 幂等；nonce 重放 401；时间窗 401；原始 body 含换行/缩进逐字节留档；补资料版本 v2→v3；超时 sweep 转 rejected；日终三类差异各 1 条且计数=明细长度。
- 独立模拟器：`simulator/app.py` 全程真实 HTTP 回环调用；`test_ui_e2e.py` 真实启动 uvicorn + vite preview + Edge，不用 mock 浏览器。

## 6. UI 截图、DOM 断言与哈希

命令（参考解分支，先 seed 1500；详情见 `scripts/capture_screenshots.mjs`）：

```bash
"$NODE" scripts/capture_screenshots.mjs
```

原始输出：

```text
captured 7 screenshots; all sha256 values unique
```

manifest（`evidence/screenshots/manifest.json`）记录的 7 张均为 1440×900、`assertion_ok=true`、sha256 互异：

| 文件 | 字节 | sha256 | DOM 断言 |
|---|---:|---|---|
| 01-main-list.png | 303274 | 4ff873e54d271463197c35935b023dfe3a1c5493c4c5351ab0c53af2a637d15c | 标题、固定 seed、1500 条台账、已放行/查验中中文状态、刷新入口 |
| 02-filter-released.png | 303022 | eb13abeb527e52e1b924a9b6ddc0b1b3feb8f0e04fb3a97e4e40f3557ad89d25 | 状态/关区筛选值、服务端口径 192 条、首行种子申报、已放行标签 |
| 03-create-form.png | 302198 | e5348220c4c59aa2571b077a1e5e8cd8eb4bf749559572e207024fd09b5d8c25 | 申报号/订单号/中州关区/HS-0002/90000.00 元/2026-12-27 保留在表单 |
| 04-split-success.png | 319498 | b767f9997c6aafbd95c9ddacc66a84dfe3b21c3bb7faaf5f50fa3ce2de17b874 | 服务端 3 份、每份 ≤40000 元、合计 90000 元、页面「已自动拆为 3 份」、3 行明细 |
| 05-detail-inspecting.png | 350218 | f506e6efcc85955b161d43ec9f5ac8111da160213e59aaaeb234f9f690e95289 | 第 2 版、查验中、税费差异 12.34 元、补资料截止 2026/12/31、补资料入口 |
| 06-restricted-error.png | 330822 | 39e959d2ab62f4535ace6014bc7f0ff9eda4bd5a598ab07de67d9181f2f8c772 | 受限中文错误、申报号/北岭关区/HS-0001 表单值保留 |
| 07-released-status.png | 317326 | 37238e36a93972a7c8c2b911e138e1d3a359e9e66e8db1cf4baf93748f471b5c | 已放行、第 3 版、原受理号、台账中文标签 |

截图逐张目视检查已做：01 主视图、02 筛选、03 表单填写、04 拆单成功、05 查验详情、06 受限报错、07 放行终态均与代码/断言一致；固定顶栏无错位，页面无英文枚举值直出。

## 7. 环境复现与独立初始化

- `scripts/dev_pg.py start` 首次生成随机口令的独立 PostgreSQL 17.6 集群，写入 `.local/pg_port.txt`、`.local/pg_dsn.txt`（被 `.gitignore` 忽略，不入库）；`scripts/reset_db.py` 重建 `public` schema；`alembic upgrade head` 从 `0001_initial` 到 `0002_hardening`；`python -m app.seed clear` 输出：

```json
{"seed": 20261227, "regions": 6, "hs_codes": 200, "declarations": 1500, "callbacks": 4000}
```

- `run.sh` 提供相同流程并加载 `wheelhouse/` 离线安装；初始 workspace 分支 `vivo21/p19081-clearkit-workspace` 只含初始 28 文件，不含参考解、补丁、验证器、证据和 `.local` 凭据。
- 本次本机 5433 被占用，脚本自动选择 55433；这是端口冲突的自动回退，不改变默认端口 5433。
- 平台凭证只从 `C:\Users\Hzj\.clawhunt\agent.env` 读取用于任务 API；未打印/未写入任何交付物。交付仓库只包含本地回环 sandbox secret，用于复现由 verifier 构造的签名请求，非生产凭证。

## 8. 未完成/待审事项

- 本包处于交付方自查完成、冻结待独立审查状态；未调用平台 `/solution`、`/messages`、`/bid` 等写接口，`main` 不推送。
- 待审通过后由工作台按放行配置执行最终提交；本文件不声称平台验收或放款已完成。
