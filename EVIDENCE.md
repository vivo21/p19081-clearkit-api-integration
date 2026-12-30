# EVIDENCE · 实际运行、原始输出与截图证据

> 本轮为第 4 轮修复后的证据，覆盖第 3 轮审查缺陷 1（轮询 `raw_body` 被重新排序序列化、未保存平台原始报文），并保留第 1 轮缺陷 1–5、第 2 轮与第 3 轮回归记录。所有输出均来自本机真实运行；原始文本在 `evidence/`。受审 commit、最终分支 SHA 与交接状态在 `delivery.json` / `selfcheck.md`。

## 1. 结论摘要

| 变体 | 结果 | 原始输出 |
|---|---|---|
| 基线初始 workspace（review-p19081，28 文件） | 7 failed, 25 passed | `evidence/01-baseline-pytest.txt` |
| 参考解 `solution-ref`（38 文件） | 32 passed | `evidence/02-solution-pytest.txt` |
| 第二正确实现 `alt-ref`（38 文件） | 32 passed | `evidence/03-alt-pytest.txt` |
| 不完整变体：参考解删除轮询 CallbackEvent 留档 | 旧 verifier 32 passed（漏放）→ 新 verifier 1 failed, 31 passed（仅 `test_lost_callback_is_repaired_by_polling`） | `evidence/round3/defect1-before-pytest.txt`、`defect1-after-pytest.txt` |
| 不完整变体：轮询 raw_body 被重新排序序列化 | 新 verifier 在旧参考解、旧替代解上各 1 failed, 31 passed；旧基线 8 failed, 24 passed | `evidence/round4/defect1-before-ref.txt`、`defect1-before-alt.txt`、`defect1-before-baseline.txt` |
| 规避一：无服务端幂等 | 1 failed, 31 passed（仅 `test_same_submission_no_is_idempotent`） | `evidence/evasion/evasion-1-pytest.txt` |
| 规避二：跳过回执验签 | 1 failed, 31 passed（仅 `test_tampered_callback_is_rejected_401`） | `evidence/evasion/evasion-2-pytest.txt` |
| 规避三：向下截断拆单 | 1 failed, 31 passed（仅 `test_over_value_order_splits_within_region_limit`） | `evidence/evasion/evasion-3-pytest.txt` |

基线失败按组仍为：申报提交 2/6、回执验签 1/6、状态版本 1/6、补资料 1/4、税费对账 1/4、熔断回归 1/6，合计 7 个失败。第 2 轮把基线轮询补齐后，熔断回归组的 1 个失败变为页面详情动作：基线缺少「同步回执」「补资料并重提」两个详情按钮，其余 5 个通过。竞标原文只约定逐组 1/6 失败数量，仍为 7 个定向失败。

第 2 轮五项缺陷的前后回归：

| 缺陷 | 修复前 | 修复后 | 完整日志 |
|---|---|---|---|
| 1 终态低/同版本 reason | 旧参考解在新状态测试上 3 failed, 3 passed：`rejected`、`returned`、`released` 的 stale 断言均得到 `terminal_state` | 参考解新 32 例 32 passed；等价性脚本三终态低/同/高 reason 逐项一致 | `evidence/round2/defect1-before-pytest.txt`、`defect1-after-pytest.txt` |
| 2 未定义业务错误码 | 旧 2 例在只改未成文 code 的合规实现上 2 failed | 新 32 例在合规错误码变体上 32 passed | `evidence/round2/defect2-before-pytest.txt`、`defect2-after-pytest.txt` |
| 3 内部 CSS 类名 | 旧 UI 例在只改 `status`→`badge` 类名的合规实现上 1 failed | 新 32 例在同变体上 32 passed | `evidence/round2/defect3-before-pytest.txt`、`defect3-after-pytest.txt` |
| 4 三个详情按钮未测 | 旧 32 例在按钮 onClick 全空转的实现上 32 passed（漏放） | 新 32 例在同一空转变体上 1 failed, 31 passed（UI 例失败） | `evidence/round2/defect4-before-pytest.txt`、`defect4-after-pytest.txt` |
| 5 文档引用远程不存在的 main | 旧 EVIDENCE 把远程不存在的 `main` 写成基线分支 | 基线分支改为公开存在的 `review-p19081`，README 不再把 `main` 列为基线分支 | 本文件、`README.md`、§7 |

第 3 轮缺陷（第 2 轮审查唯一阻塞项）回归：

| 缺陷 | 修复前 | 修复后 | 完整日志 |
|---|---|---|---|
| 1 轮询 `source=poll` 事件留档无断言 | 旧 32 例在删除 `CallbackEvent` 留档的参考解变体上 32 passed（漏放） | 新 32 例在同一变体上 1 failed, 31 passed（仅 `test_lost_callback_is_repaired_by_polling`，`assert len(events) == 1` 得 `0 == 1`）；参考解、替代解各 32 passed；审查方独立轮询用例 #13/#14 在参考解、替代解、新基线上各 2 passed，在不完整变体上 #13 failed | `evidence/round3/defect1-before-pytest.txt`、`defect1-after-pytest.txt`、`review-poll-*.txt` |

第 3 轮仅增强既有 `test_lost_callback_is_repaired_by_polling`，不增加用例数：断言 `callback_events` 的 `source=poll`、版本、状态、`applied`、`outcome`、`raw_body`，轮询回执税费不一致时的 `tax_differences` 行，以及终态高版本、旧版本轮询仍留档但不回退。

第 4 轮缺陷（第 3 轮审查唯一阻塞项）回归：

| 缺陷 | 修复前 | 修复后 | 完整日志 |
|---|---|---|---|
| 1 轮询 `raw_body` 不是平台原始报文 | 旧参考解、旧替代解仍用 `json.dumps(data, sort_keys=True)` 重排，新 verifier 各 1 failed, 31 passed（仅 `test_lost_callback_is_repaired_by_polling` 的 `raw_body` 逐字节断言）；旧基线 8 failed, 24 passed；审查方独立原始字节用例在旧参考解失败 | 三套 sync 改为 `raw_text = response.text`、`data = json.loads(raw_text)`、`raw_body = raw_text`；新 verifier 下参考解、替代解各 32 passed，基线 7 failed, 25 passed；审查方独立原始字节用例在修复后参考/替代/基线各 1 passed；删除轮询留档变体仍 1 failed, 31 passed | `evidence/round4/defect1-before-ref.txt`、`defect1-before-alt.txt`、`defect1-before-baseline.txt`、`defect1-after-*.txt`、`review-raw-*.txt`、`review-boundaries-*.txt` |

第 4 轮 verifier 仍不增加用例数：在 `test_lost_callback_is_repaired_by_polling` 内直接 GET 平台模拟器保存 `response.text`，要求 `callback_events.raw_body` 与其逐字节相等，覆盖 applied、terminal 与 stale 三类轮询事件；并断言模拟器响应不是排序后的紧凑 JSON，避免测试因实现 `sort_keys` 而自证。

## 2. 环境与版本原始输出

`evidence/versions.txt` 全文：

```text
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

版本文件只列运行时与实测依赖版本；最终受审分支与 commit SHA 由 `delivery.json` / `selfcheck.md` 给出。

## 3. 文件与用例数量原始输出

```text
=== tracked clearkit files per branch ===
review-p19081 28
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

`verifier` 仍为 10 文件 32 个 pytest 用例；第 2 轮只在原用例内增加断言与页面动作，第 3 轮增加轮询留档、税差与版本规则断言，第 4 轮增加平台原始报文逐字节保真断言，均不增加用例数，保持竞标承诺的 32 例与 6/6/6/4/4/6 分组。

## 4. 运行命令与原始输出

### 4.1 固定环境变量（不含平台凭证）

```bash
export CLEARKIT_TEST_DSN="$(tr -d '\r\n' < .local/pg_dsn.txt)"
export CLEARKIT_DATABASE_URL="$CLEARKIT_TEST_DSN"
export CLEARKIT_PLATFORM_URL=http://127.0.0.1:8228
export CLEARKIT_CALLBACK_SECRET=clearkit-sandbox-secret
export TZ=UTC
export NODE=/path/to/node-22.23.4/node.exe
export EDGE_PATH=/path/to/msedge.exe
```

清关模拟器由 verifier 在 127.0.0.1:8228 自动启动；每个用例重建表并灌入 6 关区与 200 编码。数据库由 `scripts/dev_pg.py` 启独立 PostgreSQL 17.6；构建机 5433 被占用时自动回退 55433 并写入 `.local/pg_port.txt`，不读取机器默认口令。

### 4.2 基线初始 workspace

命令（匿名 clone 后基线分支就是 `review-p19081`；本地没有远程 `main`）：

```bash
git checkout review-p19081
cd verifier
"$VENV_PY" -m pytest -q --tb=short --color=no
```

`evidence/01-baseline-pytest.txt` 全文：

```text
.F............F...FF.....F..F..F                                         [100%]
================================== FAILURES ===================================
___________________ test_tampered_callback_is_rejected_401 ____________________
test_callbacks.py:46: in test_tampered_callback_is_rejected_401
    assert response.status_code == 401, response.text
E   AssertionError: {"event_id":"EVT--001-0001-01-V2-670105bb","declaration_no":"CLR-CB-TAMPER-001-0001-01","accepted":true,"applied":true,"reason":null,"duplicate":false,"version":2,"status":"released","declaration_version":2,"declaration_status":"released"}
E   assert 200 == 401
E    +  where 200 = <Response [200 OK]>.status_code
__________________________ test_returned_is_terminal __________________________
test_state_version.py:119: in test_returned_is_terminal
    assert higher.json()["applied"] is False
E   assert True is False
____________________ test_same_submission_no_is_idempotent ____________________
test_submission.py:28: in test_same_submission_no_is_idempotent
    assert second.status_code == 200, second.text
E   AssertionError: {"submission_no":"SUB-IDEM-001","receipt_no":"CLR-REC-8B2D548476C5","piece_count":1,"status":"submitted","idempotent_replay":false,"declarations":[{"declaration_no":"CLR-SUB-IDEM-001-0002-01","submission_no":"SUB-IDEM-001","order_no":"ORD-SUB-IDEM-001","batch_id":2,"region_code":"EAST","hs_code":"HS-0001","business_date":"2026-12-27","piece_no":1,"piece_count":1,"declared_value_cents":300000,"status":"submitted","version":1,"receipt_no":"CLR-REC-8B2D548476C5-01","expected_tax_cents":0,"platform_tax_cents":null,"tax_difference_cents":0,"supplement_due_at":null,"created_at":"2026-12-27T10:00:00Z","updated_at":"2026-12-27T10:00:00Z"}]}
E   assert 201 == 200
E    +  where 201 = <Response [201 Created]>.status_code
______________ test_over_value_order_splits_within_region_limit _______________
test_submission.py:47: in test_over_value_order_splits_within_region_limit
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
____________________ test_page_declaration_and_status_flow ____________________
test_ui_e2e.py:258: in test_page_declaration_and_status_flow
    await page.get_by_role("button", name="同步回执").click(timeout=5000)
..\.venv\Lib\site-packages\playwright\async_api\_generated.py:15455: in click
    await self._impl_obj.click(
..\.venv\Lib\site-packages\playwright\_impl\_locator.py:160: in click
    return await self._frame.click(self._selector, strict=True, **params)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
..\.venv\Lib\site-packages\playwright\_impl\_frame.py:488: in click
    await self._channel.send("click", locals_to_params(locals()))
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:61: in send
    return await self._connection.wrap_api_call(
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:528: in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
E   playwright._impl._errors.TimeoutError: Locator.click: Timeout 5000ms exceeded.
E   Call log:
E     - waiting for get_by_role("button", name="同步回执")
=========================== short test summary info ===========================
FAILED test_callbacks.py::test_tampered_callback_is_rejected_401 - AssertionE...
FAILED test_state_version.py::test_returned_is_terminal - assert True is False
FAILED test_submission.py::test_same_submission_no_is_idempotent - AssertionE...
FAILED test_submission.py::test_over_value_order_splits_within_region_limit
FAILED test_supplements.py::test_supplement_increments_declaration_version - ...
FAILED test_tax_reconciliation.py::test_callback_tax_difference_is_recorded
FAILED test_ui_e2e.py::test_page_declaration_and_status_flow - playwright._im...
7 failed, 25 passed in 34.34s
```

`run.sh` 基线完整输出（`evidence/run-sh-baseline.txt`）：`7 failed, 25 passed in 18.05s；[run] verifier exit=1（完整日志见 evidence/run-sh-baseline.txt）`

### 4.3 参考解

命令：`git checkout solution-ref; cd verifier; "$VENV_PY" -m pytest -q --tb=short --color=no`

`evidence/02-solution-pytest.txt` 全文：

```text
................................                                         [100%]
32 passed in 15.76s
```

### 4.4 第二正确实现

命令：`git checkout alt-ref; cd verifier; "$VENV_PY" -m pytest -q --tb=short --color=no`

`evidence/03-alt-pytest.txt` 全文：

```text
................................                                         [100%]
32 passed in 14.29s
```

第二实现与参考解差异：`alt/fix.patch` 采用向上取整后均分拆单、`(current,target)` 配对表状态判定和 `UPDATE ... WHERE version < new_version AND status NOT IN (terminal)` 条件更新；参考解采用逐条判定和 ORM 赋值。两者都通过 32 例。

### 4.5 第 2 轮五项缺陷回归原始输出

第 2 轮在 `evidence/round2/` 保存了修复前/修复后完整原始输出；摘要见 §1。每份日志均来自独立运行，具体测试命令与输出全文在文件本身。以下为关键尾行：

```text
defect1-before: 3 failed, 3 passed in 1.54s   (旧参考解的 rejected/returned/released terminal stale 均为 terminal_state)
defect1-after : 32 passed in 13.80s
defect2-before: 2 failed in 0.67s              (合规错误码改名被旧断言误杀)
defect2-after : 32 passed in 13.34s
defect3-before: 1 failed in 20.83s             (.status-released 等待超时)
defect3-after : 32 passed in 13.65s
defect4-before: 32 passed in 12.70s            (旧 verifier 漏放按钮空转)
defect4-after : 1 failed, 31 passed in 17.67s  (新 verifier 拦住按钮空转)
```

完整附录见本文 §6.12。

### 4.5.1 第 3 轮缺陷回归（轮询事件留档）

命令：在参考解树上删除 `sync.py` 的 `CallbackEvent` 构造与 `session.add`（保留状态更新与税费差异），分别用旧/新 verifier 跑 32 例；再在参考解、替代解、新基线上跑 32 例与审查方独立轮询用例 #13/#14。关键尾行：

```text
defect1-before: 32 passed in 13.95s             (旧 verifier 漏放删除轮询留档)
defect1-after : 1 failed, 31 passed in 12.33s   (新 verifier 拦住，assert len(events) == 1 -> 0 == 1)
baseline : 7 failed, 25 passed in 18.15s        (新 verifier；轮询留档用例通过)
solution : 32 passed in 13.43s
alt      : 32 passed in 12.40s
review-poll ref/alt/baseline: 2 passed in 0.70s / 0.60s / 0.59s
review-poll incomplete: 1 failed, 1 passed in 0.80s   (#13 失败；#14 通过，因它只查状态不回退)
```

完整附录见 §6.13。

### 4.5.2 第 4 轮缺陷回归（轮询 raw_body 原始字节）

命令：用第 4 轮 verifier 分别在旧参考解、旧替代解、旧基线上运行；修复三套 sync 后复跑；再运行审查方原始字节独立用例与 15 条独立边界。关键尾行：

```text
defect1-before: old ref 1 failed, 31 passed；old alt 1 failed, 31 passed；old baseline 8 failed, 24 passed
defect1-after : fixed ref 32 passed；fixed alt 32 passed；fixed baseline 7 failed, 25 passed
incomplete-poll variant（删除 CallbackEvent 留档）: 1 failed, 31 passed
review raw test: before old ref 1 failed；after ref/alt/baseline 1 passed each
review 15 independent boundaries: ref 15 passed in 3.83s；alt 15 passed in 3.99s
```

完整附录见 §6.14。

### 4.6 三个规避的 pytest 原始输出

规避一 `evidence/evasion/evasion-1-pytest.txt`：

```text
..................F.............                                         [100%]
================================== FAILURES ===================================
____________________ test_same_submission_no_is_idempotent ____________________
test_submission.py:28: in test_same_submission_no_is_idempotent
    assert second.status_code == 200, second.text
E   AssertionError: {"submission_no":"SUB-IDEM-001","receipt_no":"CLR-REC-8B2D548476C5","piece_count":1,"status":"submitted","idempotent_replay":false,"declarations":[{"declaration_no":"CLR-SUB-IDEM-001-0002-01","submission_no":"SUB-IDEM-001","order_no":"ORD-SUB-IDEM-001","batch_id":2,"region_code":"EAST","hs_code":"HS-0001","business_date":"2026-12-27","piece_no":1,"piece_count":1,"declared_value_cents":300000,"status":"submitted","version":1,"receipt_no":"CLR-REC-8B2D548476C5-01","expected_tax_cents":0,"platform_tax_cents":null,"tax_difference_cents":0,"supplement_due_at":null,"created_at":"2026-12-27T10:00:00Z","updated_at":"2026-12-27T10:00:00Z"}]}
E   assert 201 == 200
E    +  where 201 = <Response [201 Created]>.status_code
=========================== short test summary info ===========================
FAILED test_submission.py::test_same_submission_no_is_idempotent - AssertionE...
1 failed, 31 passed in 14.74s
```

规避二 `evidence/evasion/evasion-2-pytest.txt`：

```text
.F..............................                                         [100%]
================================== FAILURES ===================================
___________________ test_tampered_callback_is_rejected_401 ____________________
test_callbacks.py:46: in test_tampered_callback_is_rejected_401
    assert response.status_code == 401, response.text
E   AssertionError: {"event_id":"EVT--001-0001-01-V2-9d74d483","declaration_no":"CLR-CB-TAMPER-001-0001-01","accepted":true,"applied":true,"reason":null,"duplicate":false,"version":2,"status":"released","declaration_version":2,"declaration_status":"released"}
E   assert 200 == 401
E    +  where 200 = <Response [200 OK]>.status_code
=========================== short test summary info ===========================
FAILED test_callbacks.py::test_tampered_callback_is_rejected_401 - AssertionE...
1 failed, 31 passed in 14.39s
```

规避三 `evidence/evasion/evasion-3-pytest.txt`：

```text
...................F............                                         [100%]
================================== FAILURES ===================================
______________ test_over_value_order_splits_within_region_limit _______________
test_submission.py:49: in test_over_value_order_splits_within_region_limit
    assert all(piece["declared_value_cents"] <= 7_000_000 for piece in data["declarations"])
E   assert False
E    +  where False = all(<generator object test_over_value_order_splits_within_region_limit.<locals>.<genexpr> at 0x0000023FCCBAB850>)
=========================== short test summary info ===========================
FAILED test_submission.py::test_over_value_order_splits_within_region_limit
1 failed, 31 passed in 14.13s
```

### 4.7 等价性：同一批回执下两实现逐字段一致

`scripts/equivalence_check.py` 对两张 500000 分单、一张 123456 分 3% 税单和一张 500000 分单执行同一组回执：v2 查验/税费 9999、v3 放行/税费 3704，以及 released、rejected、returned 三种终态后的新 event/nonce 低/同/高版本回执。两份 JSON 字节一致、`diff` 无输出、`equal=True`；税费差异行 `3704/9999/6295` 逐字段一致；终态 low/same/high reason 依次为 `stale_version` / `duplicate_version` / `terminal_state`。

```text
JSON equal: True
declarations:
  EQ-001 released v3 expected_tax=3704 platform_tax=3704 tax_diff=0
  EQ-002 rejected v2 expected_tax=0 platform_tax=0 tax_diff=0
  EQ-003 released v3 expected_tax=0 platform_tax=0 tax_diff=0
  EQ-004 returned v2 expected_tax=0 platform_tax=0 tax_diff=0
  released v1 inspecting: applied=False reason=stale_version
  released v3 released: applied=False reason=duplicate_version
  released v4 inspecting: applied=False reason=terminal_state
  rejected v1 inspecting: applied=False reason=stale_version
  rejected v2 released: applied=False reason=duplicate_version
  rejected v4 released: applied=False reason=terminal_state
  returned v1 inspecting: applied=False reason=stale_version
  returned v2 released: applied=False reason=duplicate_version
  returned v3 released: applied=False reason=terminal_state
tax_differences: [{"business_date": "2026-12-27", "callback_tax_cents": 9999, "declaration_no": "CLR-EQ-001-0001-01", "difference_cents": 6295, "event_id": "EQ-EVT-1", "expected_tax_cents": 3704}]
```

原始 JSON：`evidence/equivalence-ref.json`、`evidence/equivalence-alt.json`、`evidence/equivalence-diff.txt`。

## 5. 测试有效性、边界与独立 oracle

- 基线、三个规避和四个合规/不完整变体是双向验证：修复前能被旧测试漏放或误杀；修复后新断言能拦住空转按钮、拒绝旧实现，并让仅改未成文错误码或 CSS 类名的合规实现通过。
- 独立字面 oracle：`123456 × 300bp = 3703.68 分 → 3704`；回执税费 9999 分 → 差异 6295 分；`16,123,456 / 7,000,000` 拆 3 份且每份 ≤7,000,000、合计守恒（测试不绑定参考解的分配策略）。
- 边界：空/缺失商品编码、受限关区、非正值、金额恰好为限额整数倍、税费半分边界、同号不同内容 409、8 并发同 submission_no、300 秒时间窗边界、301 秒超窗、nonce 重放、重复 event、原始 body 逐字节归档、终态低/同/高版本 reason、拒绝后高版本、补资料缺件/版本递增/到期 `<= now`、日终三类差异、429 退避、5 次失败熔断 60 秒、熔断期不打平台、丢回执轮询（`source=poll` 事件、版本/状态/applied/outcome、`raw_body`、轮询税费差异、终态高版本与旧版本留档不回退）、同步失败反馈、三个详情按钮成功动作。
- 第 3 轮审查缺陷：删除轮询事件留档的不完整变体在旧 32 例上 32 passed，在新 32 例上 1F/31P；该变体保留状态更新与税费差异，唯一失败来自 `callback_events` 留档断言。参考解、替代解与新基线均通过增强后的轮询用例与审查方独立 #13/#14。
- 第 4 轮审查缺陷：旧参考解、旧替代解在新增原始字节断言下各 1F/31P（仅轮询例）；修复 `sync` 后参考解、替代解各 32P，基线 7F/25P，删除轮询留档变体仍 1F/31P。审查方原始字节独立用例修复前失败、修复后参考/替代/基线各 1 passed；审查方 15 条独立边界在参考/替代各 15 passed。
- 第 1 轮审查的 12 条独立边界：参考解修复前 2 failed（终态低/同版本），修复后 32/32；其中 released/rejected/returned 三终态低/同/高共 9 个分支已写入现有 32 例中的三个状态测试函数，不增加用例总数。
- verifier 对错误包只硬性要求 TASK 已规定的 `platform_circuit_open`、`invalid_state`、`missing_documents`；业务错误码与 CSS 类名不再作为隐式契约。
- 真实浏览器：`test_ui_e2e.py` 启动 uvicorn + vite preview + Edge，填写并提交表单，使用公开可见文本/按钮角色，点击「同步回执」（含浏览器拦截 500 的失败反馈）、「提交这张草稿」、「补资料并重提」，并断言后端状态与页面可见状态/版本。

## 6. UI 截图、DOM 断言与哈希

命令（参考解，先 seed 1500）：

```bash
"$NODE" scripts/capture_screenshots.mjs
```

原始输出：

```text
captured 10 screenshots; all sha256 values unique
```

`evidence/screenshots/manifest.json` 记录 10 张 1440×900、`assertion_ok=true`、sha256 互异：

| 文件 | 字节 | sha256 | DOM 断言 |
|---|---:|---|---|
| 01-main-list.png | 303274 | 4ff873e54d271463197c35935b023dfe3a1c5493c4c5351ab0c53af2a637d15c | 5 条，assertion_ok=True |
| 02-filter-released.png | 303022 | eb13abeb527e52e1b924a9b6ddc0b1b3feb8f0e04fb3a97e4e40f3557ad89d25 | 4 条，assertion_ok=True |
| 03-create-form.png | 302196 | 8340b02b274d47e0dbf0d6855470dfa5701049a4b9e8dc98b336d747a5167873 | 6 条，assertion_ok=True |
| 04-split-success.png | 319498 | b767f9997c6aafbd95c9ddacc66a84dfe3b21c3bb7faaf5f50fa3ce2de17b874 | 5 条，assertion_ok=True |
| 05-detail-inspecting.png | 350218 | f506e6efcc85955b161d43ec9f5ac8111da160213e59aaaeb234f9f690e95289 | 5 条，assertion_ok=True |
| 06-restricted-error.png | 330860 | 746f4c5836c707d880ae8b6f0ebfc17aee719e9cb3b59d60057e34556fe940dd | 4 条，assertion_ok=True |
| 07-released-status.png | 317338 | b319da55eea6658abbbace7023fafda33415bc6f37a2eb752781a619a3f73b2f | 4 条，assertion_ok=True |
| 08-draft-submitted.png | 327676 | c54dc43d07ff2ddfb30d187005c462dbcf8969f124750ffcf424c18bfaeaeea3 | 3 条，assertion_ok=True |
| 09-sync-released.png | 317694 | 837bb21cf689eb2f8671dc4557dc147f6f84aa4d784e9322a24b529d08a1655a | 3 条，assertion_ok=True |
| 10-supplement-resent.png | 327086 | f2e5f49fc1e8a7623ef57d9d065f70c1b05569e378de3619fe1982556bb936b0 | 3 条，assertion_ok=True |

10 张均已逐张目视检查（由 AI 视觉核对）：01 主视图、02 筛选、03 填写、04 拆单成功、05 查验中详情、06 受限错误、07 放行终态、08 草稿提交后、09 同步回执后已放行 v2、10 补资料重提后已申报 v3。08–10 是第 2 轮新增的三按钮结束态证据，画面与 caption/DOM 断言相符。

## 7. 仓库、匿名访问与清单

- 远程分支：`review-p19081`、`solution-ref`、`alt-ref`、`evade-1/2/3`；**远程无 main**；workspace 仓库只有 `workspace` 分支。匿名 HTTPS `git ls-remote` exit 0。
- 最终工作台 linkcheck 对 `delivery.json` 的链接全部通过（见交接目录 `linkcheck-output.txt`）；附件逐个匿名 GET 均 206；`MANIFEST.sha256` review 141 项、代码分支 151 项（最终提交重新生成并重验，见交接 `manifest-check.txt`）。
- **基线复现命令**：匿名 clone 后执行 `git checkout review-p19081`（或默认分支），然后 `bash run.sh`。不再使用不存在的远程 `main`。README 的分支表只列实际公开分支；`main` 仅作为冻结策略表述，不指向远程基线。
- 干净初始 workspace 仍为 `clearkit` 28 文件，不含答案、verifier、证据、凭据或本机路径；第 2 轮基线同步补齐、版本顺序修复、第 3 轮轮询事件留档/税差与第 4 轮 raw_body 原始字节修复已同步到该 workspace 提交。

## 8. 未完成/待审事项

- 本包仍处于执行方自查完成、冻结待第 4 轮独立审查状态；未调用平台 `/solution`、`/messages`、`/bid` 等写接口。
- 第 4 轮修正轮询 `raw_body` 不再重排后，基线、参考解、替代解同步改为保存平台原始 `response.text`；基线仍为 7 failed / 25 passed，失败组仍为申报 2、回执 1、状态 1、补资料 1、税费 1、熔断回归 1（页面详情按钮动作）。竞标原文逐组失败数量未变。
- 待独立审查复核后再由工作台放行；不声称平台验收或放款已完成。

## 6.12 附录：第 2 轮缺陷回归日志全文

### defect1-before-pytest.txt

```text
..FFF.                                                                   [100%]
================================== FAILURES ===================================
__________________________ test_rejected_is_terminal __________________________
test_state_version.py:80: in test_rejected_is_terminal
    assert stale.json()["reason"] == "stale_version"
E   AssertionError: assert 'terminal_state' == 'stale_version'
E     
E     - stale_version
E     + terminal_state
__________________________ test_returned_is_terminal __________________________
test_state_version.py:132: in test_returned_is_terminal
    assert stale.json()["reason"] == "stale_version"
E   AssertionError: assert 'terminal_state' == 'stale_version'
E     
E     - stale_version
E     + terminal_state
______________ test_old_version_callback_does_not_rollback_state ______________
test_state_version.py:179: in test_old_version_callback_does_not_rollback_state
    assert stale.json()["reason"] == "stale_version"
E   AssertionError: assert 'terminal_state' == 'stale_version'
E     
E     - stale_version
E     + terminal_state
=========================== short test summary info ===========================
FAILED test_state_version.py::test_rejected_is_terminal - AssertionError: ass...
FAILED test_state_version.py::test_returned_is_terminal - AssertionError: ass...
FAILED test_state_version.py::test_old_version_callback_does_not_rollback_state
3 failed, 3 passed in 1.54s
```

### defect1-after-pytest.txt

```text
................................                                         [100%]
32 passed in 13.80s
```

### defect2-before-pytest.txt

```text
FF                                                                       [100%]
================================== FAILURES ===================================
___________________ test_restricted_destination_is_rejected ___________________
test_submission.py:89: in test_restricted_destination_is_rejected
    assert response.json()["detail"]["code"] == "destination_restricted"
E   AssertionError: assert 'destination_...on_restricted' == 'destination_restricted'
E     
E     - destination_restricted
E     + destination_region_restricted
E     ?               +++++++
______________________ test_error_codes_are_409_and_422 _______________________
test_resilience_regression.py:102: in test_error_codes_are_409_and_422
    assert invalid.json()["detail"]["code"] == "unknown_hs_code"
E   AssertionError: assert 'hs_code_not_found' == 'unknown_hs_code'
E     
E     - unknown_hs_code
E     + hs_code_not_found
=========================== short test summary info ===========================
FAILED test_submission.py::test_restricted_destination_is_rejected - Assertio...
FAILED test_resilience_regression.py::test_error_codes_are_409_and_422 - Asse...
2 failed in 0.67s
```

### defect2-after-pytest.txt

```text
................................                                         [100%]
32 passed in 13.34s
```

### defect3-before-pytest.txt

```text
F                                                                        [100%]
================================== FAILURES ===================================
____________________ test_page_declaration_and_status_flow ____________________
test_ui_e2e.py:220: in test_page_declaration_and_status_flow
    await detail.locator(".status-released").wait_for(timeout=15000)
..\.venv\Lib\site-packages\playwright\async_api\_generated.py:17802: in wait_for
    await self._impl_obj.wait_for(timeout=timeout, state=state)
..\.venv\Lib\site-packages\playwright\_impl\_locator.py:685: in wait_for
    await self._frame.wait_for_selector(
..\.venv\Lib\site-packages\playwright\_impl\_frame.py:323: in wait_for_selector
    await self._channel.send("waitForSelector", locals_to_params(locals()))
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:61: in send
    return await self._connection.wrap_api_call(
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:528: in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
E   playwright._impl._errors.TimeoutError: Locator.wait_for: Timeout 15000ms exceeded.
E   Call log:
E     - waiting for locator("aside[aria-label=\"申报详情\"]").locator(".status-released") to be visible
=========================== short test summary info ===========================
FAILED test_ui_e2e.py::test_page_declaration_and_status_flow - playwright._im...
1 failed in 20.83s
```

### defect3-after-pytest.txt

```text
................................                                         [100%]
32 passed in 13.65s
```

### defect4-before-pytest.txt

```text
................................                                         [100%]
32 passed in 12.70s
```

### defect4-after-pytest.txt

```text
...............................F                                         [100%]
================================== FAILURES ===================================
____________________ test_page_declaration_and_status_flow ____________________
test_ui_e2e.py:260: in test_page_declaration_and_status_flow
    await alert.wait_for(state="visible", timeout=5000)
..\.venv\Lib\site-packages\playwright\async_api\_generated.py:17802: in wait_for
    await self._impl_obj.wait_for(timeout=timeout, state=state)
..\.venv\Lib\site-packages\playwright\_impl\_locator.py:685: in wait_for
    await self._frame.wait_for_selector(
..\.venv\Lib\site-packages\playwright\_impl\_frame.py:323: in wait_for_selector
    await self._channel.send("waitForSelector", locals_to_params(locals()))
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:61: in send
    return await self._connection.wrap_api_call(
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:528: in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
E   playwright._impl._errors.TimeoutError: Locator.wait_for: Timeout 5000ms exceeded.
E   Call log:
E     - waiting for get_by_role("alert").first to be visible
=========================== short test summary info ===========================
FAILED test_ui_e2e.py::test_page_declaration_and_status_flow - playwright._im...
1 failed, 31 passed in 17.67s
```


## 6.13 附录：第 3 轮缺陷回归日志全文

### defect1-before-pytest.txt

```text
................................                                         [100%]
32 passed in 13.95s
```

### defect1-after-pytest.txt

```text
.........F......................                                         [100%]
================================== FAILURES ===================================
__________________ test_lost_callback_is_repaired_by_polling __________________
test_resilience_regression.py:121: in test_lost_callback_is_repaired_by_polling
    assert len(events) == 1
E   assert 0 == 1
E    +  where 0 = len([])
=========================== short test summary info ===========================
FAILED test_resilience_regression.py::test_lost_callback_is_repaired_by_polling
1 failed, 31 passed in 12.33s
```

### compliant-code-pytest.txt

```text
................................                                         [100%]
32 passed in 12.88s
```

### compliant-css-pytest.txt

```text
................................                                         [100%]
32 passed in 12.62s
```

### incomplete-buttons-pytest.txt

```text
...............................F                                         [100%]
================================== FAILURES ===================================
____________________ test_page_declaration_and_status_flow ____________________
test_ui_e2e.py:260: in test_page_declaration_and_status_flow
    await alert.wait_for(state="visible", timeout=5000)
..\.venv\Lib\site-packages\playwright\async_api\_generated.py:17802: in wait_for
    await self._impl_obj.wait_for(timeout=timeout, state=state)
..\.venv\Lib\site-packages\playwright\_impl\_locator.py:685: in wait_for
    await self._frame.wait_for_selector(
..\.venv\Lib\site-packages\playwright\_impl\_frame.py:323: in wait_for_selector
    await self._channel.send("waitForSelector", locals_to_params(locals()))
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:61: in send
    return await self._connection.wrap_api_call(
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:528: in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
E   playwright._impl._errors.TimeoutError: Locator.wait_for: Timeout 5000ms exceeded.
E   Call log:
E     - waiting for get_by_role("alert").first to be visible
=========================== short test summary info ===========================
FAILED test_ui_e2e.py::test_page_declaration_and_status_flow - playwright._im...
1 failed, 31 passed in 17.86s
```

### review-poll-ref.txt

```text
..                                                                       [100%]
2 passed in 0.70s
```

### review-poll-alt.txt

```text
..                                                                       [100%]
2 passed in 0.60s
```

### review-poll-baseline.txt

```text
..                                                                       [100%]
2 passed in 0.59s
```

### review-poll-incomplete.txt

```text
F.                                                                       [100%]
================================== FAILURES ===================================
______________ test_review_poll_records_event_and_tax_difference ______________
test_review_boundaries.py:361: in test_review_poll_records_event_and_tax_difference
    assert len(rows) == 1
E   assert 0 == 1
E    +  where 0 = len([])
=========================== short test summary info ===========================
FAILED test_review_boundaries.py::test_review_poll_records_event_and_tax_difference
1 failed, 1 passed in 0.80s
```


## 6.14 附录：第 4 轮缺陷回归日志全文

### defect1-before-baseline.txt

```text
.F.......F....F...FF.....F..F..F                                         [100%]
================================== FAILURES ===================================
___________________ test_tampered_callback_is_rejected_401 ____________________
test_callbacks.py:46: in test_tampered_callback_is_rejected_401
    assert response.status_code == 401, response.text
E   AssertionError: {"event_id":"EVT--001-0001-01-V2-9ae043be","declaration_no":"CLR-CB-TAMPER-001-0001-01","accepted":true,"applied":true,"reason":null,"duplicate":false,"version":2,"status":"released","declaration_version":2,"declaration_status":"released"}
E   assert 200 == 401
E    +  where 200 = <Response [200 OK]>.status_code
__________________ test_lost_callback_is_repaired_by_polling __________________
test_resilience_regression.py:141: in test_lost_callback_is_repaired_by_polling
    assert event["raw_body"] == platform_body
E   assert '{"business_d...,"version":2}' == '{"declaratio...due_at":null}'
E     
E     - {"declaration_no":"CLR-RES-POLL-001-0001-01","receipt_no":"CLR-REC-4DBE1C1480F2-01","status":"released","version":2,"declared_value_cents":120000,"tax_cents":4321,"business_date":"2026-12-27","submission_no":"RES-POLL-001","piece_no":1,"supplement_due_at":null}
E     + {"business_date":"2026-12-27","declaration_no":"CLR-RES-POLL-001-0001-01","declared_value_cents":120000,"piece_no":1,"receipt_no":"CLR-REC-4DBE1C1480F2-01","status":"released","submission_no":"RES-POLL-001","supplement_due_at":null,"tax_cents":4321,"version":2}
__________________________ test_returned_is_terminal __________________________
test_state_version.py:119: in test_returned_is_terminal
    assert higher.json()["applied"] is False
E   assert True is False
____________________ test_same_submission_no_is_idempotent ____________________
test_submission.py:28: in test_same_submission_no_is_idempotent
    assert second.status_code == 200, second.text
E   AssertionError: {"submission_no":"SUB-IDEM-001","receipt_no":"CLR-REC-8B2D548476C5","piece_count":1,"status":"submitted","idempotent_replay":false,"declarations":[{"declaration_no":"CLR-SUB-IDEM-001-0002-01","submission_no":"SUB-IDEM-001","order_no":"ORD-SUB-IDEM-001","batch_id":2,"region_code":"EAST","hs_code":"HS-0001","business_date":"2026-12-27","piece_no":1,"piece_count":1,"declared_value_cents":300000,"status":"submitted","version":1,"receipt_no":"CLR-REC-8B2D548476C5-01","expected_tax_cents":0,"platform_tax_cents":null,"tax_difference_cents":0,"supplement_due_at":null,"created_at":"2026-12-27T10:00:00Z","updated_at":"2026-12-27T10:00:00Z"}]}
E   assert 201 == 200
E    +  where 201 = <Response [201 Created]>.status_code
______________ test_over_value_order_splits_within_region_limit _______________
test_submission.py:47: in test_over_value_order_splits_within_region_limit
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
____________________ test_page_declaration_and_status_flow ____________________
test_ui_e2e.py:258: in test_page_declaration_and_status_flow
    await page.get_by_role("button", name="同步回执").click(timeout=5000)
..\.venv\Lib\site-packages\playwright\async_api\_generated.py:15455: in click
    await self._impl_obj.click(
..\.venv\Lib\site-packages\playwright\_impl\_locator.py:160: in click
    return await self._frame.click(self._selector, strict=True, **params)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
..\.venv\Lib\site-packages\playwright\_impl\_frame.py:488: in click
    await self._channel.send("click", locals_to_params(locals()))
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:61: in send
    return await self._connection.wrap_api_call(
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:528: in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
E   playwright._impl._errors.TimeoutError: Locator.click: Timeout 5000ms exceeded.
E   Call log:
E     - waiting for get_by_role("button", name="同步回执")
=========================== short test summary info ===========================
FAILED test_callbacks.py::test_tampered_callback_is_rejected_401 - AssertionE...
FAILED test_resilience_regression.py::test_lost_callback_is_repaired_by_polling
FAILED test_state_version.py::test_returned_is_terminal - assert True is False
FAILED test_submission.py::test_same_submission_no_is_idempotent - AssertionE...
FAILED test_submission.py::test_over_value_order_splits_within_region_limit
FAILED test_supplements.py::test_supplement_increments_declaration_version - ...
FAILED test_tax_reconciliation.py::test_callback_tax_difference_is_recorded
FAILED test_ui_e2e.py::test_page_declaration_and_status_flow - playwright._im...
8 failed, 24 passed in 18.63s
```

### defect1-before-ref.txt

```text
.........F......................                                         [100%]
================================== FAILURES ===================================
__________________ test_lost_callback_is_repaired_by_polling __________________
test_resilience_regression.py:141: in test_lost_callback_is_repaired_by_polling
    assert event["raw_body"] == platform_body
E   assert '{"business_d...,"version":2}' == '{"declaratio...due_at":null}'
E     
E     - {"declaration_no":"CLR-RES-POLL-001-0001-01","receipt_no":"CLR-REC-4DBE1C1480F2-01","status":"released","version":2,"declared_value_cents":120000,"tax_cents":4321,"business_date":"2026-12-27","submission_no":"RES-POLL-001","piece_no":1,"supplement_due_at":null}
E     + {"business_date":"2026-12-27","declaration_no":"CLR-RES-POLL-001-0001-01","declared_value_cents":120000,"piece_no":1,"receipt_no":"CLR-REC-4DBE1C1480F2-01","status":"released","submission_no":"RES-POLL-001","supplement_due_at":null,"tax_cents":4321,"version":2}
=========================== short test summary info ===========================
FAILED test_resilience_regression.py::test_lost_callback_is_repaired_by_polling
1 failed, 31 passed in 72.72s (0:01:12)
```

### defect1-before-alt.txt

```text
.........F......................                                         [100%]
================================== FAILURES ===================================
__________________ test_lost_callback_is_repaired_by_polling __________________
test_resilience_regression.py:141: in test_lost_callback_is_repaired_by_polling
    assert event["raw_body"] == platform_body
E   assert '{"business_d...,"version":2}' == '{"declaratio...due_at":null}'
E     
E     - {"declaration_no":"CLR-RES-POLL-001-0001-01","receipt_no":"CLR-REC-4DBE1C1480F2-01","status":"released","version":2,"declared_value_cents":120000,"tax_cents":4321,"business_date":"2026-12-27","submission_no":"RES-POLL-001","piece_no":1,"supplement_due_at":null}
E     + {"business_date":"2026-12-27","declaration_no":"CLR-RES-POLL-001-0001-01","declared_value_cents":120000,"piece_no":1,"receipt_no":"CLR-REC-4DBE1C1480F2-01","status":"released","submission_no":"RES-POLL-001","supplement_due_at":null,"tax_cents":4321,"version":2}
=========================== short test summary info ===========================
FAILED test_resilience_regression.py::test_lost_callback_is_repaired_by_polling
1 failed, 31 passed in 13.66s
```

### defect1-after-incomplete-poll.txt

```text
.........F......................                                         [100%]
================================== FAILURES ===================================
__________________ test_lost_callback_is_repaired_by_polling __________________
test_resilience_regression.py:135: in test_lost_callback_is_repaired_by_polling
    assert len(events) == 1
E   assert 0 == 1
E    +  where 0 = len([])
=========================== short test summary info ===========================
FAILED test_resilience_regression.py::test_lost_callback_is_repaired_by_polling
1 failed, 31 passed in 31.72s
```

### review-raw-before-ref.txt

```text
F                                                                        [100%]
================================== FAILURES ===================================
______________ test_review_poll_raw_body_is_exact_platform_body _______________
test_review_poll_raw_bytes.py:49: in test_review_poll_raw_body_is_exact_platform_body
    assert row._mapping["raw_body"] == exact_platform_body
E   assert '{"business_d...,"version":2}' == '{"declaratio...due_at":null}'
E     
E     - {"declaration_no":"CLR-REVIEW-POLL-RAW-001-0001-01","receipt_no":"CLR-REC-E3470513EA29-01","status":"released","version":2,"declared_value_cents":120000,"tax_cents":4321,"business_date":"2026-12-27","submission_no":"REVIEW-POLL-RAW-001","piece_no":1,"supplement_due_at":null}
E     + {"business_date":"2026-12-27","declaration_no":"CLR-REVIEW-POLL-RAW-001-0001-01","declared_value_cents":120000,"piece_no":1,"receipt_no":"CLR-REC-E3470513EA29-01","status":"released","submission_no":"REVIEW-POLL-RAW-001","supplement_due_at":null,"tax_cents":4321,"version":2}
=========================== short test summary info ===========================
FAILED test_review_poll_raw_bytes.py::test_review_poll_raw_body_is_exact_platform_body
1 failed in 0.63s
```

### review-raw-after-ref.txt

```text
.                                                                        [100%]
1 passed in 0.45s
```

### review-raw-after-alt.txt

```text
.                                                                        [100%]
1 passed in 0.59s
```

### review-raw-after-baseline.txt

```text
.                                                                        [100%]
1 passed in 0.48s
```

### review-boundaries-ref.txt

```text
...............                                                          [100%]
15 passed in 3.83s
```

### review-boundaries-alt.txt

```text
...............                                                          [100%]
15 passed in 3.99s
```

### compliant-code-fix.txt

```text
................................                                         [100%]
32 passed in 15.63s
```

### compliant-css-fix.txt

```text
................................                                         [100%]
32 passed in 17.67s
```

### incomplete-buttons-fix.txt

```text
...............................F                                         [100%]
================================== FAILURES ===================================
____________________ test_page_declaration_and_status_flow ____________________
test_ui_e2e.py:260: in test_page_declaration_and_status_flow
    await alert.wait_for(state="visible", timeout=5000)
..\.venv\Lib\site-packages\playwright\async_api\_generated.py:17802: in wait_for
    await self._impl_obj.wait_for(timeout=timeout, state=state)
..\.venv\Lib\site-packages\playwright\_impl\_locator.py:685: in wait_for
    await self._frame.wait_for_selector(
..\.venv\Lib\site-packages\playwright\_impl\_frame.py:323: in wait_for_selector
    await self._channel.send("waitForSelector", locals_to_params(locals()))
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:61: in send
    return await self._connection.wrap_api_call(
..\.venv\Lib\site-packages\playwright\_impl\_connection.py:528: in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
E   playwright._impl._errors.TimeoutError: Locator.wait_for: Timeout 5000ms exceeded.
E   Call log:
E     - waiting for get_by_role("alert").first to be visible
=========================== short test summary info ===========================
FAILED test_ui_e2e.py::test_page_declaration_and_status_flow - playwright._im...
1 failed, 31 passed in 19.55s
```

