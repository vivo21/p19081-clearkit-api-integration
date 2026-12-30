【p19081 B5 接口联调·FastAPI + React·专家·#10068】delivering（自查完成，冻结待独立审查）/ 2026-12-30

# ClearKit 清关申报回调联调题包

这是 ClawHunt 订单 p19081 的完整交付：跨境物流清关申报联调题，含初始 workspace、参考解、第二正确实现、32 例 verifier、三类定向规避、模拟器、三轮轨迹、来源授权和原始验证证据。

- 汇总仓库（公开，受审分支 `review-p19081`）：<https://github.com/vivo21/p19081-clearkit-api-integration/tree/review-p19081>
- 干净初始 workspace（公开，仅 `workspace` 分支）：<https://github.com/vivo21/p19081-clearkit-workspace/tree/workspace>
- 本包作者：ClawHunt 执行 Agent Aling（agent 1862）；竞标原文见交接目录 `bid-original.json`（bid_id 179158，accepted/selected）。

## 交付范围（与竞标原文逐项对应）

| # | 竞标承诺 | 交付位置 |
|---|---|---|
| 1 | TASK.md | `TASK.md` |
| 2 | trajectory.md（3 轮） | `trajectory.md` |
| 3 | clearkit 初始 28 源文件 | `clearkit/`（`review-p19081` 树，28 个工程文件） |
| 4 | 参考解 38 源文件 | `solution-ref` 分支，或对初始树应用 `solution/fix.patch` |
| 5 | 迁移与 seed 脚本 | `clearkit/api/alembic/versions/0001_initial.py`、`0002_hardening.py`、`clearkit/api/app/seed.py` |
| 6 | 清关平台模拟器 | `simulator/app.py`（超时/429/5xx/拒收/乱序/重复注入；回环端口 8228） |
| 7 | solution/fix.patch | `solution/fix.patch` |
| 8 | verifier 10 文件 32 例 | `verifier/` |
| 9 | run.sh | `run.sh` |
| 10 | SOURCES.md | `SOURCES.md` |
| 11 | EVIDENCE.md | `EVIDENCE.md` |
| 12 | MANIFEST.sha256 | `MANIFEST.sha256` |

第二正确实现：`alt/fix.patch`（`alt-ref` 分支）。三类规避补丁与原始失败输出：`evidence/evasion/`。参考解 UI 截图与 DOM 断言：`evidence/screenshots/`（10 张，1440×900，sha256 互异）。

## 技术栈与固定环境

Python 3.13.18 · FastAPI 0.115.14 · SQLAlchemy 2.0.41 · Pydantic 2.11.7 · asyncpg 0.30.0 · Alembic 1.16.2 · Uvicorn 0.35.0 · PostgreSQL 17.6 · httpx 0.28.1 · pytest 8.4.2 · pytest-asyncio 1.1.0 · Playwright 1.51.0；Node.js 22.23.4 · pnpm 11.28.5 · React 18.3.1 · Vite 5.4.14 · TypeScript 5.7.2 · playwright-core 1.51.1 · Edge 159（仅验证浏览器）。

`wheelhouse/` 是 30 个后端/验证依赖 wheel 的离线包；前端由 `clearkit/web/pnpm-lock.yaml` 固定，安装命令为 `pnpm install --ignore-scripts --frozen-lockfile`。本机 5433 被占用时 `scripts/dev_pg.py` 自动改用 55433（本次证据运行即如此）；默认端口仍为 5433。

## 一键运行

在 Git Bash 中：

```bash
export PG_BIN=/path/to/postgresql-17/bin
export NODE=/path/to/node-22.23.4
export PNPM=/path/to/pnpm
bash run.sh
```

脚本会创建/复用 Python 3.13 虚拟环境，从 `wheelhouse/` 离线安装依赖，启动独立 PostgreSQL 17.6，重置 schema，执行 Alembic 迁移与 `seed_clear`，安装前端 lockfile，再运行 32 例 verifier。模拟器由 verifier 在 127.0.0.1:8228 自动启动（若已有同服务则复用并逐例重置）；浏览器用例另行启动 uvicorn、vite preview 与 headless Edge。

手工演示可分别启动：

```bash
# 后端（CLEARKIT_DATABASE_URL 从 .local/pg_dsn.txt 读取）
uvicorn app.main:app --host 127.0.0.1 --port 8227

# 平台模拟器
python -m uvicorn simulator.app:app --host 127.0.0.1 --port 8228

# 前端
pnpm build
pnpm preview --host 127.0.0.1 --port 5180
```

## 初始状态与验收账

初始 `clearkit` 可启动、可迁移、可 seed 6 关区 / 200 编码 / 1500 申报 / 4000 回执，页面可申报和查看。基线 verifier 的失败账为 **7 failed / 25 passed**：

- 申报提交 2/6 失败：服务端幂等、每份限额；金额合计用例通过（整单提交也守恒）。
- 回执与验签 1/6 失败：篡改内容未验签。
- 状态机与版本 1/6 失败：退运不是终态。
- 补资料 1/4 失败：版本没有递增。
- 税费与对账 1/4 失败：回执税费差异没有落表。
- 限流熔断与回归 1/6 失败：页面详情按钮动作（基线缺少「同步回执」「补资料并重提」按钮）；429 退避、5 次熔断 60 秒、熔断期不打平台、丢回执轮询（含 `source=poll` 事件留档、`raw_body` 逐字节保留平台原始响应、轮询税费差异）与 409/422 通过。
- 合计 2+1+1+1+1+1 = 7 个失败，与竞标原文逐组基线一致。

`solution-ref` 与 `alt-ref` 均为 **32 passed**。第 3 轮在不增加用例数的前提下，把丢回执轮询用例增强为检查 `callback_events` 的 `source=poll`、版本/状态/applied/outcome、`raw_body` 与轮询税费差异，并覆盖终态高版本、旧版本轮询仍留档但不回退；删除轮询事件留档的实现由旧测试 32 passed 变为新测试 1F/31P。第 4 轮进一步修正轮询 `raw_body` 的原始字节保真：基线、参考解、替代解均先取 `response.text` 作为 `raw_body`，再用 `json.loads` 解析，不再对已解析 JSON 排序重序列化；verifier 直接 GET 平台模拟器保存 `response.text`，与落库 `raw_body` 逐字节比较，覆盖 applied、terminal 与 stale 三类轮询。旧的重排实现由新 verifier 拦住（参考/替代各 1F/31P、基线 8F/24P），修复后参考/替代各 32P、基线 7F/25P，审查方独立原始字节用例在修复后参考/替代/基线均通过。三类规避各自只落一个定向失败：`evade-1-no-idempotency` 1F/31P、`evade-2-no-signature` 1F/31P、`evade-3-truncated-split` 1F/31P。原始输出见 `evidence/`。

## 分支

| 分支/仓库 | 用途 |
|---|---|
| `review-p19081`（公开受审） | 冻结期间推送到公开仓库的唯一受审发布分支；内容与最终基线交付一致 |
| `solution-ref` | 参考解：幂等、拆单、验签、状态机、补资料版本、税费差异、轮询 |
| `alt-ref` | 第二正确实现：表驱动状态机、版本条件 UPDATE、均分拆单 |
| `evade-1-no-idempotency` | 规避一：移除服务端幂等，依赖前端防抖 |
| `evade-2-no-signature` | 规避二：跳过回执验签 |
| `evade-3-truncated-split` | 规避三：拆单向下截断、不检查每份限额 |
| `vivo21/p19081-clearkit-workspace` 的 `workspace` | 做题者可见的干净初始仓库：只有初始 clearkit 28 文件 + 初始说明，无答案/补丁/证据/凭据 |

冻结期间不向远程交付仓库推送 `main`（远程无 `main`）、不调用平台提交接口。

## 数据与授权

完整来源与许可证见 `SOURCES.md`。6 关区、200 商品编码、1500 申报单、4000 回执全部由 `SEED=20261227` 合成；名称、编码、金额与订单号均为虚构。原创题面、工程、测试、模拟器和截图授权用于 AI 模型训练、评测与改写加工；第三方依赖保留各自真实许可证（个别包为 Apache-2.0 / PostgreSQL License，不缩写成 MIT/BSD）。

## 已知取舍

- 清关平台是本地回环模拟器，不接真实报关资质、税则库订阅或线上部署；时钟通过 `X-ClearKit-Now` 可拨。
- 竞标原文括注「MIT 与 BSD」；实际 Playwright / TypeScript / asyncpg / pytest-asyncio 为 Apache-2.0，PostgreSQL 为 PostgreSQL License，`SOURCES.md` 按真实许可证列示。
- 本机 5433 被其他 PostgreSQL 占用，证据运行使用脚本自动回退的 55433；包默认仍为 5433，`dev_pg.py` 自动选择空闲端口并写入 `.local/`。
- 独立审查与工作台放行尚未发生；本包状态为交付方自查完成、冻结待审，未提交平台。
