# 知识库全栈协作框架实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建立可上传 GitHub、支持两位协作者按“选题决策”和“素材库”纵向开发，并可演进至生产部署的全栈单仓库骨架。

**Architecture:** 前端使用 React 模块化单体，后端使用 FastAPI 模块化单体，业务模块分别拥有前端页面、后端 API、数据契约和测试。数据库以 SQLAlchemy Model 与 Alembic Migration 为唯一实现入口，共享 OpenAPI、JSON Schema、基础设施和 CI 由维护者统一管理。

**Tech Stack:** React 18、TypeScript、Vite、React Router、Vitest、FastAPI、Pydantic v2、SQLAlchemy 2、Alembic、PostgreSQL、pytest、Ruff、Mypy、Docker Compose、GitHub Actions。

**Spec:** `Docs/superpowers/specs/2026-08-25-knowledge-base-collaboration-framework-design.md`

## Global Constraints

- 保留现有单文件 Demo 和全部项目文档，不迁移、不覆盖、不删除。
- 首期只创建应用骨架、健康检查和模块边界，不创建 53 张正式业务表。
- AI 输出必须经过 Pydantic 或 JSON Schema 校验后才能进入数据层。
- 前端只依赖 API 契约，不依赖数据库 Model 或数据库字段结构。
- 正式数据库结构只能通过 `backend/app/db/models/` 和新增 Alembic Migration 维护。
- 两个业务模块不得互相直接引用，只能依赖共享层公开接口。
- 不创建远程仓库、不配置生产账号、不提交密钥、不执行生产发布。
- 所有新增行为先写测试并确认失败，再写最小实现使测试通过。

---

### Task 1: 仓库基础与协作边界

**Files:**
- Create: `.gitignore`
- Create: `.env.example`
- Create: `README.md`
- Create: `CONTRIBUTING.md`
- Create: `.github/README.md`
- Create: `.github/pull_request_template.md`

**Interfaces:**
- Consumes: 设计规格和项目级 `AGENTS.md`。
- Produces: 两位协作者统一使用的目录约定、启动入口、分支和评审规则。

- [ ] **Step 1: 创建忽略规则和环境变量模板**

`.gitignore` 必须覆盖 Python、Node、IDE、macOS、构建产物、数据库卷和本地环境变量；`.env.example` 只声明 `APP_ENV`、`API_HOST`、`API_PORT`、`DATABASE_URL`、`VITE_API_BASE_URL`，不包含真实密钥。

- [ ] **Step 2: 编写仓库说明**

`README.md` 必须写清总体架构、目录、模块负责人边界、最小启动命令和验证命令；`CONTRIBUTING.md` 必须写清分支命名、提交范围、契约变更顺序、Alembic 多 Head 处理方式。

- [ ] **Step 3: 创建 GitHub 协作配置**

`.github/README.md` 说明设置仓库所有者后如何把两个垂直模块映射到 GitHub 负责人，并明确共享层需要维护者评审；PR 模板要求填写影响模块、契约变化、迁移变化和验证结果。

- [ ] **Step 4: 运行静态检查并提交**

Run: `git diff --check`

Expected: 退出码为 `0`，没有尾随空格或冲突标记。

```bash
git add .gitignore .env.example README.md CONTRIBUTING.md .github
git commit -m "chore: establish repository collaboration rules"
```

### Task 2: FastAPI 应用、模块 API 与数据库基础

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/router.py`
- Create: `backend/app/api/health.py`
- Create: `backend/app/api/v1/__init__.py`
- Create: `backend/app/api/v1/router.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/db/__init__.py`
- Create: `backend/app/db/base.py`
- Create: `backend/app/db/session.py`
- Create: `backend/app/db/models/__init__.py`
- Create: `backend/app/db/repositories/__init__.py`
- Create: `backend/app/modules/__init__.py`
- Create: `backend/app/modules/topic_decision/__init__.py`
- Create: `backend/app/modules/topic_decision/router.py`
- Create: `backend/app/modules/topic_decision/schemas.py`
- Create: `backend/app/modules/topic_decision/service.py`
- Create: `backend/app/modules/material_library/__init__.py`
- Create: `backend/app/modules/material_library/router.py`
- Create: `backend/app/modules/material_library/schemas.py`
- Create: `backend/app/modules/material_library/service.py`
- Create: `backend/app/integrations/__init__.py`
- Create: `backend/app/integrations/base.py`
- Create: `backend/app/workers/__init__.py`
- Create: `backend/app/workers/base.py`
- Create: `backend/tests/test_health.py`
- Create: `backend/tests/test_module_boundaries.py`

**Interfaces:**
- Consumes: `DATABASE_URL` 和 `APP_ENV` 环境变量。
- Produces: `app.main:app`、`GET /api/health`、`GET /api/v1/topics/overview`、`GET /api/v1/materials/overview`、`Base.metadata`、`get_db()`。

- [ ] **Step 1: 建立后端测试运行环境**

`pyproject.toml` 声明 Python `>=3.11`，运行依赖为 FastAPI、Uvicorn、Pydantic Settings、SQLAlchemy、Alembic、Psycopg；开发依赖为 pytest、HTTPX、Ruff、Mypy、JSON Schema。pytest 的 `pythonpath` 指向 `backend/`，Ruff 行宽设为 `100`。

- [ ] **Step 2: 写健康检查失败测试**

```python
from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_reports_service_status() -> None:
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"service": "knowledge-base-api", "status": "ok"}
```

- [ ] **Step 3: 确认健康检查测试因应用不存在而失败**

Run: `cd backend && python -m pytest tests/test_health.py -q`

Expected: FAIL，原因是 `app.main` 或路由尚不存在。

- [ ] **Step 4: 实现最小应用与健康检查**

`create_app()` 创建 FastAPI 实例并注册 `/api` 路由；健康检查返回固定、经过 Pydantic 响应模型验证的 `{service, status}`。

- [ ] **Step 5: 确认健康检查通过**

Run: `cd backend && python -m pytest tests/test_health.py -q`

Expected: `1 passed`。

- [ ] **Step 6: 写两个模块边界失败测试**

```python
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_topic_module_exposes_ready_overview(client: TestClient) -> None:
    response = client.get("/api/v1/topics/overview")
    assert response.status_code == 200
    assert response.json() == {"module": "topic-decision", "status": "ready"}


def test_material_module_exposes_ready_overview(client: TestClient) -> None:
    response = client.get("/api/v1/materials/overview")
    assert response.status_code == 200
    assert response.json() == {"module": "material-library", "status": "ready"}
```

- [ ] **Step 7: 确认模块测试因路由不存在而失败**

Run: `cd backend && python -m pytest tests/test_module_boundaries.py -q`

Expected: 两个断言均因响应为 `404` 而失败。

- [ ] **Step 8: 实现模块路由、Schema 和 Service**

每个模块用自己的 `ModuleOverview` 响应模型；路由只调用模块 Service，Service 返回模块状态；`api/v1/router.py` 统一挂载两个模块。

- [ ] **Step 9: 建立数据库、集成与 Worker 接口**

`Base` 继承 `DeclarativeBase`；`session.py` 使用配置创建 Engine 和 `sessionmaker`，`get_db()` 负责关闭 Session；`ModelAdapter` 定义结构化解析协议，`JobHandler` 定义任务处理协议，不接入真实外部服务。

- [ ] **Step 10: 运行后端测试与静态检查并提交**

Run: `cd backend && python -m pytest -q && python -m ruff check app tests && python -m mypy app`

Expected: 全部退出码为 `0`。

```bash
git add backend
git commit -m "feat: scaffold FastAPI module boundaries"
```

### Task 3: Alembic 迁移入口与数据库操作说明

**Files:**
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/script.py.mako`
- Create: `backend/alembic/versions/.gitkeep`
- Create: `backend/app/db/migrations.py`
- Create: `database/README.md`
- Create: `database/seeds/README.md`
- Create: `database/fixtures/README.md`
- Create: `backend/tests/test_database_metadata.py`

**Interfaces:**
- Consumes: `app.db.base.Base.metadata` 和 `DATABASE_URL`。
- Produces: `get_target_metadata() -> MetaData`、Alembic 统一迁移入口；业务表 Model 与迁移的唯一权威边界。

- [ ] **Step 1: 写迁移 Metadata 失败测试**

```python
from app.db.base import Base
from app.db.migrations import get_target_metadata


def test_alembic_uses_application_metadata_without_business_tables() -> None:
    metadata = get_target_metadata()

    assert metadata is Base.metadata
    assert list(metadata.sorted_tables) == []
```

- [ ] **Step 2: 确认测试因迁移 Metadata 入口不存在而失败**

Run: `cd backend && python -m pytest tests/test_database_metadata.py -q`

Expected: FAIL，原因是 `app.db.migrations` 尚不存在。

- [ ] **Step 3: 实现迁移 Metadata 入口并配置 Alembic**

`get_target_metadata()` 直接返回 `Base.metadata`；`env.py` 从应用设置读取 URL，并将 `target_metadata` 指向该函数的返回值；支持离线和在线迁移，不复制一份模型定义。

- [ ] **Step 4: 写数据库目录说明**

说明 `database/` 只存受控种子和测试夹具；正式表结构位于 SQLAlchemy Model；所有结构变化新增 Alembic Migration；多 Head 使用 `alembic merge heads`。

- [ ] **Step 5: 验证空数据库可升级并提交**

Run: `cd backend && DATABASE_URL=sqlite+pysqlite:///./framework-check.db python -m alembic upgrade head`

Expected: 退出码为 `0`，没有业务表迁移。

```bash
git add backend/alembic.ini backend/alembic backend/tests/test_database_metadata.py database
git commit -m "chore: establish database migration authority"
```

### Task 4: React 应用壳与两个前端模块

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/pnpm-lock.yaml`
- Create: `frontend/tsconfig.json`
- Create: `frontend/tsconfig.node.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/vite-env.d.ts`
- Create: `frontend/src/app/App.tsx`
- Create: `frontend/src/app/App.test.tsx`
- Create: `frontend/src/app/test-setup.ts`
- Create: `frontend/src/app/styles.css`
- Create: `frontend/src/shared/layout/AppShell.tsx`
- Create: `frontend/src/shared/components/ModuleState.tsx`
- Create: `frontend/src/shared/components/ModuleState.test.tsx`
- Create: `frontend/src/shared/services/module-service.ts`
- Create: `frontend/src/modules/topic-decision/index.ts`
- Create: `frontend/src/modules/topic-decision/TopicDecisionPage.tsx`
- Create: `frontend/src/modules/topic-decision/topic-decision.module.css`
- Create: `frontend/src/modules/topic-decision/topic-service.ts`
- Create: `frontend/src/modules/material-library/index.ts`
- Create: `frontend/src/modules/material-library/MaterialLibraryPage.tsx`
- Create: `frontend/src/modules/material-library/material-library.module.css`
- Create: `frontend/src/modules/material-library/material-service.ts`
- Create: `frontend/src/shared/pages/NotFoundPage.tsx`

**Interfaces:**
- Consumes: `VITE_API_BASE_URL` 和模块 Service 接口。
- Produces: `/topics`、`/materials`、404 页面；可替换的 Mock Service；全局工作台导航。

- [ ] **Step 1: 建立前端测试运行环境**

配置 React、TypeScript、Vite、React Router、Vitest、JSDOM 和 Testing Library；测试环境加载 `@testing-library/jest-dom`。

- [ ] **Step 2: 写应用路由失败测试**

```tsx
it('renders the topic decision workspace at /topics', () => {
  render(<App initialPath="/topics" />)
  expect(screen.getByRole('heading', { name: '选题决策' })).toBeInTheDocument()
  expect(screen.getByText('候选选题')).toBeInTheDocument()
})

it('renders the material library workspace at /materials', () => {
  render(<App initialPath="/materials" />)
  expect(screen.getByRole('heading', { name: '素材库' })).toBeInTheDocument()
  expect(screen.getByText('素材列表')).toBeInTheDocument()
})

it('renders a not-found page for unknown routes', () => {
  render(<App initialPath="/unknown" />)
  expect(screen.getByRole('heading', { name: '页面不存在' })).toBeInTheDocument()
})
```

- [ ] **Step 3: 确认测试因 App 不存在而失败**

Run: `cd frontend && pnpm test --run`

Expected: FAIL，原因是无法导入 `App` 或页面尚不存在。

- [ ] **Step 4: 实现应用壳、路由和页面状态**

`App` 在生产使用 `BrowserRouter`，测试可传入 `initialPath` 使用 `MemoryRouter`；`AppShell` 提供产品名、两项导航和主内容区。选题页展示候选选题、结构化评估、市场饱和度、正反证据和 AI 对话入口；素材库展示上传入口、筛选区、素材列表和解析状态。两个页面通过各自 Service 获取本地示例数据。

- [ ] **Step 5: 写页面状态失败测试并实现状态组件**

分别断言加载状态显示“正在加载”、空状态显示“暂无数据”、失败状态显示传入错误信息、成功状态渲染子内容；先运行 `pnpm test --run ModuleState` 确认导入失败，再实现带判别联合类型的 `ModuleState` 使四个测试通过。

- [ ] **Step 6: 实现响应式视觉基础**

全局样式定义颜色、间距、圆角、阴影和字体变量；桌面使用侧栏与内容区，窄屏切换为顶部导航；模块 CSS 只作用于本模块。

- [ ] **Step 7: 运行前端测试、类型检查和构建并提交**

Run: `cd frontend && pnpm test --run && pnpm typecheck && pnpm build`

Expected: 全部退出码为 `0`，`frontend/dist/` 生成生产构建。

```bash
git add frontend
git commit -m "feat: scaffold React knowledge workspaces"
```

### Task 5: 模型输出契约与验证

**Files:**
- Create: `contracts/README.md`
- Create: `contracts/json-schema/topic-decision/topic-candidate.schema.json`
- Create: `contracts/json-schema/material-library/material-record.schema.json`
- Create: `contracts/examples/topic-candidate.valid.json`
- Create: `contracts/examples/material-record.valid.json`
- Create: `contracts/openapi/README.md`
- Create: `scripts/__init__.py`
- Create: `scripts/validate_contracts.py`
- Create: `backend/tests/test_contracts.py`

**Interfaces:**
- Consumes: 两个 JSON Schema 和对应合法示例。
- Produces: `validate_contracts(root: Path) -> list[str]`；CI 可执行的契约校验命令。

- [ ] **Step 1: 写契约验证失败测试**

```python
from pathlib import Path

from scripts.validate_contracts import validate_contracts


def test_all_contract_examples_match_their_schemas() -> None:
    root = Path(__file__).resolve().parents[2]
    assert validate_contracts(root) == []
```

- [ ] **Step 2: 确认测试因验证器或契约不存在而失败**

Run: `cd backend && python -m pytest tests/test_contracts.py -q`

Expected: FAIL，原因是 `scripts.validate_contracts` 或契约文件不存在。

- [ ] **Step 3: 创建两个最小 JSON Schema 和合法示例**

选题候选包含 `id/title/audience/core_emotion/saturation/positive_evidence/negative_evidence`；素材记录包含 `id/title/source_type/status/created_at`。两个 Schema 均禁止未声明字段并约束枚举和数组成员类型。

- [ ] **Step 4: 实现契约验证器**

验证器建立明确的 Schema 与 Example 映射，使用 `Draft202012Validator.check_schema()` 检查 Schema，再用 Validator 校验示例；所有错误转换为稳定、可读的路径消息，命令行在有错误时返回非零退出码。

- [ ] **Step 5: 确认契约测试与命令通过并提交**

Run: `cd backend && python -m pytest tests/test_contracts.py -q && cd .. && python -m scripts.validate_contracts`

Expected: 测试通过，命令输出 `Validated 2 contract examples.`。

```bash
git add contracts scripts backend/tests/test_contracts.py
git commit -m "feat: add shared model output contracts"
```

### Task 6: 容器、CI 与端到端边界

**Files:**
- Create: `infra/docker/backend.Dockerfile`
- Create: `infra/docker/frontend.Dockerfile`
- Create: `infra/docker/nginx.conf`
- Create: `infra/compose/docker-compose.yml`
- Create: `infra/deploy/README.md`
- Create: `tests/e2e/README.md`
- Create: `.github/workflows/ci.yml`

**Interfaces:**
- Consumes: 前端构建命令、`app.main:app`、PostgreSQL 环境变量、契约验证器。
- Produces: 本地三服务编排；Frontend、Backend、Contract 三类 CI Job；生产部署边界说明。

- [ ] **Step 1: 创建前后端容器构建文件**

前端使用 Node 构建并由 Nginx 提供静态文件和 SPA 回退；后端安装项目依赖后以 Uvicorn 启动，容器内监听 `0.0.0.0:8000`。

- [ ] **Step 2: 创建本地 Docker Compose**

定义 `postgres`、`backend`、`frontend` 三个服务和健康检查；后端依赖健康的 PostgreSQL；只使用 `.env.example` 中已说明的变量；数据库卷使用具名 Volume。

- [ ] **Step 3: 创建 CI Workflow**

Frontend Job 执行 `pnpm install --frozen-lockfile`、测试、类型检查、构建；Backend Job 安装开发依赖并执行 pytest、Ruff、Mypy；Contract Job执行契约验证；不包含发布或生产凭证。

- [ ] **Step 4: 写部署与 E2E 边界说明**

部署说明固定三层生产形态：静态前端、FastAPI/Worker 容器、托管 PostgreSQL；E2E 说明首批真实场景是“访问两个模块”和“前端调用模块 Overview API”。

- [ ] **Step 5: 验证 Compose 配置并提交**

Run: `docker compose -f infra/compose/docker-compose.yml config`

Expected: 退出码为 `0`，三个服务和具名数据库卷均可解析。

```bash
git add infra tests/e2e .github/workflows/ci.yml
git commit -m "ci: add full-stack validation and container skeleton"
```

### Task 7: 全量验证与交付检查

**Files:**
- Modify: `README.md`
- Modify: `CONTRIBUTING.md`

**Interfaces:**
- Consumes: 前六个任务的全部入口和验证命令。
- Produces: 可供协作者直接使用的最终启动、检查与责任边界说明。

- [ ] **Step 1: 对照设计规格逐项复核目录和边界**

确认前端、后端、数据库、契约、基础设施、CI、E2E 七类目录存在；确认两个模块拥有独立前后端路径；确认没有正式业务表和真实密钥。

- [ ] **Step 2: 运行全量后端验证**

Run: `cd backend && python -m pytest -q && python -m ruff check app tests ../scripts && python -m mypy app`

Expected: 全部退出码为 `0`，pytest 无失败。

- [ ] **Step 3: 运行全量前端验证**

Run: `cd frontend && pnpm test --run && pnpm typecheck && pnpm build`

Expected: 全部退出码为 `0`，生产构建成功。

- [ ] **Step 4: 运行契约、迁移和容器验证**

Run: `python -m scripts.validate_contracts && cd backend && DATABASE_URL=sqlite+pysqlite:///./framework-check.db python -m alembic upgrade head && cd .. && docker compose -f infra/compose/docker-compose.yml config`

Expected: 全部退出码为 `0`。

- [ ] **Step 5: 检查 Git 变更范围**

Run: `git status --short && git diff --check && git log --oneline --decorate -8`

Expected: 现有用户文件仍保持原状态；框架文件均已纳入功能分支；没有构建产物、数据库文件或密钥进入版本控制。

- [ ] **Step 6: 提交最终文档修订**

```bash
git add README.md CONTRIBUTING.md
git commit -m "docs: finalize full-stack framework handoff"
```
