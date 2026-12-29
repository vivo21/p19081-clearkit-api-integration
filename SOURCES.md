# 来源、合成数据与授权说明

## 1. 题目与代码来源

- 订单：ClawHunt p19081，客户代发 B5 接口联调（FastAPI + React · 专家 · #10068）。
- 选题：跨境物流清关申报回调联调。题目说明、初始 `clearkit` 工程、模拟器、verifier、参考解、第二实现与规避实现均为本订单执行方原创构建。
- 未从真实生产系统、客户数据库或第三方题包复制数据、接口实现或测试代码。依赖库只以开源包形式使用，许可证见下表。
- 初始工程的三处刻意缺口（无服务端幂等、不自动拆单、不验签）以及状态/补资料/税费/轮询缺口在 `TASK.md` 中作为待实现验收描述，参考解与第二实现由本包作者独立编写。

## 2. 合成数据

`clearkit/api/app/seed.py` 以固定种子 `SEED=20261227` 生成：

| 数据 | 数量 | 说明 |
|---|---:|---|
| 关区 | 6 | 北岭、东澜、南屿、西岚、中州、海门；全部虚构 |
| 商品编码与税率 | 200 | `HS-0001` 至 `HS-0200`；名称、税率、受限关区全部合成 |
| 申报单/批次 | 1500 | 状态覆盖已放行、查验中、已拒绝、已退运 |
| 历史回执记录 | 4000 | 与 1500 张单据对应，版本按 2/3/4 递进 |
| 回执 nonce 记录 | 4000 | 与历史回执一一对应 |

seed 不含真实企业名、个人姓名、真实订单号、真实报关单号、真实税则编码、真实税率库或生产回执正文。金额全部是以分为单位的合成整数。模拟器只在进程内存保存本次联调的报文。`SEED=20261227` 的重复运行会得到同一组基础数据。

## 3. 材料与工具

- 本地验证运行时：Python 3.13.18、Node.js 22.23.4、pnpm 11.28.5、PostgreSQL 17.6、Microsoft Edge 159。
- PostgreSQL 17.6 以本机便携发行版运行；`scripts/dev_pg.py` 创建独立集群、随机口令，不连接机器已有默认数据库。
- Python 依赖从 `wheelhouse/` 离线安装；前端依赖由 `clearkit/web/pnpm-lock.yaml` 固定。
- Playwright 只作为本地浏览器自动化工具；Edge 仅在本机运行，不随包分发。

## 4. 开源依赖与真实许可证

以下许可证取自实际安装包的元数据或上游发行说明。竞标原文用「MIT 与 BSD」概括，但真实元数据中 Playwright、TypeScript、asyncpg、pytest-asyncio 为 Apache-2.0，PostgreSQL 为 PostgreSQL License；本文件按真实许可证列示。

| 依赖 | 版本（本包固定） | 许可证 |
|---|---|---|
| FastAPI | 0.115.14 | MIT |
| Starlette | 0.46.2 | BSD-3-Clause |
| Uvicorn | 0.35.0 | BSD-3-Clause |
| SQLAlchemy | 2.0.41 | MIT |
| Alembic | 1.16.2 | MIT |
| asyncpg | 0.30.0 | Apache-2.0 |
| greenlet | 3.2.4 | MIT AND Python-2.0 |
| Pydantic | 2.11.7 | MIT |
| httpx | 0.28.1 | BSD-3-Clause |
| pytest | 8.4.2 | MIT |
| pytest-asyncio | 1.1.0 | Apache-2.0 |
| Playwright（Python） | 1.51.0 | Apache-2.0 |
| React / ReactDOM | 18.3.1 | MIT |
| Vite | 5.4.14 | MIT |
| TypeScript | 5.7.2 | Apache-2.0 |
| playwright-core | 1.51.1 | Apache-2.0 |
| PostgreSQL | 17.6 | PostgreSQL License |
| Node.js | 22.23.4 | MIT |
| Microsoft Edge | 159 | 专有软件，仅作本机验证浏览器，不随包再分发 |

`wheelhouse/` 中的每个 wheel 保留其原始文件名、版本和包内许可证；`clearkit/web/node_modules` 不入库，按 lockfile 还原。许可证全文可在对应发行包中取得；本包不修改、不删除第三方许可证信息。

## 5. 授权范围

- 题目说明、初始工程、参考解、第二实现、verifier、模拟器、seed 生成代码、截图与本说明的原创内容，授权买家用于 AI 模型训练、评测、研究和改写加工，并可用于验收后交付物归档。
- 上述授权覆盖本包合成的 6 关区、200 编码、1500 申报单、4000 回执以及全部 UI/接口样例数据。
- 不授权把本包中的 sandbox 回调密钥用于真实业务系统；该字符串只是本地回环共享秘密。
- 第三方依赖仍受各自开源许可证约束；分发包时保留许可证与版权声明。Microsoft Edge 不包含在本包中。

## 6. 可追溯性

- 数据来源：`clearkit/api/app/seed.py`、`meta_rows()` 与 `seed_clear(20261227)`。
- 平台替代物：`simulator/app.py` 的请求记录与 `__admin` 注入接口。
- 参考实现：`solution/fix.patch`；第二实现：`alt/fix.patch`。
- 32 例验证：`verifier/`；原始输出与截图哈希：`evidence/`、`EVIDENCE.md`、`MANIFEST.sha256`。
