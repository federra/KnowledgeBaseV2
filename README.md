# AI 内容生产知识库

面向内容创作者的决策与认知工作台。当前优先搭建“选题决策”和“素材库”两个模块，并为 FastAPI、PostgreSQL、AI 解析、知识检索和生产部署保留稳定边界。

## 架构

`React 前端 → FastAPI API → Service/Repository → SQLAlchemy → PostgreSQL`

耗时解析任务由 Worker 执行，模型、数据采集和对象存储通过 Adapter 接入。前后端以 OpenAPI 和 JSON Schema 对齐，AI 输出通过校验后才能进入数据层。

## 目录

```text
frontend/   React 应用；按选题决策、素材库分模块
backend/    FastAPI 模块化单体、SQLAlchemy、Alembic
contracts/  OpenAPI、模型输出 JSON Schema 和示例
database/   种子、测试夹具和数据库操作说明
infra/      Docker、Compose 和部署边界
scripts/    契约校验等工程脚本
tests/e2e/  跨前后端关键任务流测试
Docs/       产品、架构、数据库和交互文档
```

## 模块责任

| 模块 | 前端 | 后端 | 契约 |
|---|---|---|---|
| 选题决策 | `frontend/src/modules/topic-decision/` | `backend/app/modules/topic_decision/` | `contracts/json-schema/topic-decision/` |
| 素材库 | `frontend/src/modules/material-library/` | `backend/app/modules/material_library/` | `contracts/json-schema/material-library/` |

共享层包括 `frontend/src/shared/`、`backend/app/core/`、`backend/app/db/`、`backend/alembic/`、`contracts/openapi/` 和 `infra/`，修改时需要维护者评审。

## 本地启动

环境要求：Python 3.11+、Node.js 20.19+、pnpm 11；运行完整服务需要 Docker Compose。

```bash
cp .env.example .env

cd backend
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/uvicorn app.main:app --reload --env-file ../.env

cd ../frontend
pnpm install
VITE_API_BASE_URL=/api/v1 pnpm dev
```

前端默认地址为 `http://localhost:5173`，后端健康检查为 `http://localhost:8000/api/health`。只启动 PostgreSQL 并完成建表时执行：

```bash
docker compose --env-file .env -f infra/compose/docker-compose.yml up -d postgres
docker compose --env-file .env -f infra/compose/docker-compose.yml run --rm migrate
```

也可以一次启动完整容器环境：

```bash
docker compose --env-file .env -f infra/compose/docker-compose.yml up --build
```

## 选题决策 MVP

第一版使用可人工维护的 [演示榜单 CSV](backend/data/topic_decision/mvp_source.csv) 作为事实源，不调用内容平台 API。文件包含红果 6 类榜单和抖音 3 类榜单，每类固定 TOP10；协作者可用 Excel、Numbers 或 WPS 编辑，但必须保留表头、UTF-8 编码和每榜 1～10 的唯一排名。

本地演示流程：

1. 启动后端和前端，打开 `http://localhost:5173/settings/ai`。
2. 配置 OpenAI-compatible 服务的 Base URL、模型名和 API Key，并测试连接。
3. 打开 `http://localhost:5173/topics`，点击“重新分析”。
4. 查看 `原始榜单 → 情绪与时代母题 → 候选选题评估`，按人群、情绪、母题、饱和度和未来窗口筛选。

API Key 仅保存在被 Git 忽略的本地配置或部署环境变量中，接口和页面不会回传完整密钥。`GET /api/v1/topics/workspace` 只读数据；只有显式调用 `POST /api/v1/topics/rebuild` 才会请求模型。模型失败时保留上一版结果。

当前运行口径见 [选题推荐算法 V1](Docs/选题推荐算法V1.md)，实施边界与文件责任见 [选题决策模块开发文档](Docs/选题决策模块开发文档.md)。页面上的热度、饱和度、优先级和未来窗口均提供计算公式或推理依据；这些指标用于辅助判断，不代表市场规模或爆款概率。

## 验证

```bash
cd backend
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check app tests ../scripts
.venv/bin/python -m mypy app ../scripts

cd ../frontend
pnpm test --run
pnpm lint
pnpm typecheck
pnpm build

cd ..
backend/.venv/bin/python -m scripts.validate_contracts
backend/.venv/bin/python -m scripts.export_openapi --check
```

数据库 Migration 规则见 [database/README.md](database/README.md)，协作规则见 [CONTRIBUTING.md](CONTRIBUTING.md)。正式功能统一在 `frontend/`、`backend/` 和 `contracts/` 中维护。
