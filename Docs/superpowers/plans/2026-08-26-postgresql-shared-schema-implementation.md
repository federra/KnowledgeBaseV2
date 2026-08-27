# PostgreSQL 共享数据底座实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:test-driven-development task-by-task, and use superpowers:verification-before-completion before declaring success.

**Goal:** 把已确认的共享数据底座 Schema 落为可部署、可迁移、可验证的 PostgreSQL 数据库，实现 4 个数据域和 11 张业务表。

**Architecture:** SQLAlchemy Model 是结构定义入口，Alembic 首次 Migration 是数据库部署入口。业务表按 `kb_source`、`kb_content`、`kb_analysis`、`kb_decision` 四个数据域组织；跨表且无法由声明式约束可靠表达的规则保留在 Service 事务中，不引入触发器。

**Tech Stack:** Python 3.11+、SQLAlchemy 2、Alembic、Psycopg 3、PostgreSQL 17、pytest、Docker Compose。

**Spec:** `Docs/AI漫剧知识库-共享数据底座Schema-v1.0.md`

## Global Constraints

- 只实现已确认的 4 个 Schema 和 11 张表，不增加知识资产、人物、世界观、大纲等后续表。
- UUID 由应用生成，不安装 `pgcrypto`；JSON 字段使用 PostgreSQL `jsonb`。
- 不修改选题决策和素材库当前业务接口，不接管协作者未提交的前后端改动。
- 所有跨 Schema 外键使用完整限定名；Alembic 开启跨 Schema 比较。
- 数据库能直接表达的唯一性、范围、状态一致性和 JSON 类型规则必须落为约束；涉及跨行或跨表查询的规则由后续 Service 事务校验。
- 首次迁移只新增对象；不得直接操作生产数据库，不创建或保存真实密码。
- 本机没有 Docker，因此用隔离临时 PostgreSQL 实例做迁移验证；PostgreSQL 17 容器验证留给具备 Docker 的环境或 CI。

### Task 1: 用测试锁定表集和关键数据库语义

**Files:**
- Modify: `backend/tests/test_database_metadata.py`
- Create: `backend/tests/test_database_postgresql.py`
- Modify: `backend/tests/test_compose_contract.py`

**Interfaces:**
- Consumes: `app.db.migrations.get_target_metadata()`、`TEST_DATABASE_URL`。
- Produces: 11 张表的 Schema/表名/字段断言、关键约束集成测试、迁移任务编排断言。

- [x] **Step 1:** 把“无业务表”测试改为 4 个数据域、11 张表及核心字段断言。
- [x] **Step 2:** 增加 PostgreSQL 集成测试，执行 `alembic upgrade head` 后检查 Schema、表、外键和关键约束；未提供 `TEST_DATABASE_URL` 时跳过。
- [x] **Step 3:** 把 Compose 测试改为要求 `migrate` 一次性服务，并要求 API 等待迁移成功。
- [x] **Step 4:** 运行三个测试文件，确认因 Model、Migration 和迁移服务尚不存在而失败。

### Task 2: 实现 11 个 SQLAlchemy Model

**Files:**
- Modify: `backend/app/db/models/__init__.py`
- Create: `backend/app/db/models/common.py`
- Create: `backend/app/db/models/source.py`
- Create: `backend/app/db/models/content.py`
- Create: `backend/app/db/models/analysis.py`
- Create: `backend/app/db/models/decision.py`
- Modify: `backend/alembic/env.py`

**Interfaces:**
- Produces: `SourceBatch`、`SourceItem`、`RankingObservation`、`Work`、`WorkSourceLink`、`ContentAsset`、`AnalysisRun`、`TopicSignal`、`TopicCandidate`、`CandidateEvidence`、`SelectedTopic`。

- [x] **Step 1:** 建立 UUID、时区时间和 JSONB 的统一声明方式，避免每张表重复定义类型。
- [x] **Step 2:** 实现 `kb_source` 与 `kb_content` Model、部分唯一索引和 CHECK 约束。
- [x] **Step 3:** 实现 `kb_analysis` 与 `kb_decision` Model、分值/状态/单目标/JSON 结构约束。
- [x] **Step 4:** 在 Model 包入口导入全部表，并让 Alembic 对四个 Schema 执行跨 Schema 比较。
- [x] **Step 5:** 运行 metadata 测试，确认表集和声明式约束通过。

### Task 3: 编写并验证首次 Alembic Migration

**Files:**
- Create: `backend/alembic/versions/20260826_0001_create_shared_data_foundation.py`

**Interfaces:**
- Produces: `alembic upgrade head` 可从空库创建 4 个 Schema、11 张表、外键、约束和索引；`downgrade` 按依赖倒序删除本次对象。

- [x] **Step 1:** 手写首次迁移，先建 Schema，再按外键依赖顺序建表和索引。
- [x] **Step 2:** 运行离线 SQL 生成，确认迁移脚本能被 Alembic 加载且只有一个 Head。
- [x] **Step 3:** 启动隔离临时 PostgreSQL，创建测试库并执行 `alembic upgrade head`。
- [x] **Step 4:** 运行 PostgreSQL 集成测试，验证非法分值、多目标分析任务、重复榜单名次和错误选择状态会被数据库拒绝。
- [x] **Step 5:** 对迁移后的数据库执行 Alembic metadata 差异检查，确认没有未迁移的 Model 变化。

### Task 4: 补齐部署入口和操作文档

**Files:**
- Modify: `infra/compose/docker-compose.yml`
- Modify: `backend/tests/test_compose_contract.py`
- Modify: `database/README.md`
- Modify: `README.md`
- Modify: `Docs/AI漫剧知识库-共享数据底座Schema-v1.0.md`

**Interfaces:**
- Produces: `migrate` 一次性服务；本地、服务器和回滚前检查命令；实现状态说明。

- [x] **Step 1:** 在 Compose 增加复用后端镜像的 `migrate` 服务，PostgreSQL 健康后执行 `python -m alembic upgrade head`，API 等待迁移成功。
- [x] **Step 2:** 更新数据库 README，说明 4 个 Schema、11 张表、迁移账号与应用账号边界，以及本地/服务器迁移命令。
- [x] **Step 3:** 更新根 README 的数据库启动命令，避免只启动 PostgreSQL 却漏跑迁移。
- [x] **Step 4:** 在 Schema 文档记录对应 Model 和首次 Migration，保持设计与实现可追踪。

### Task 5: 完整验证和交付检查

**Files:**
- Verify only; do not modify unrelated files.

- [x] **Step 1:** 运行数据库相关 pytest，再运行后端完整 pytest。
- [x] **Step 2:** 运行 Ruff、Mypy、契约校验、OpenAPI 快照和 `git diff --check`。
- [x] **Step 3:** 若本机仍无 Docker，明确记录 Compose 未由 Docker CLI 验证；以 YAML 契约测试补充静态验证。
- [x] **Step 4:** 审查 `git diff`，确认未覆盖协作者改动、未包含数据库数据文件或密码。
