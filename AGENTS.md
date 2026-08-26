# 项目级 Agent 协作规则

## 一、项目目标与当前范围

本项目是面向内容创作者的 AI 知识库系统，不是传统数据管理后台。系统帮助编剧完成选题决策、素材学习、知识调用和创作支撑。

当前只重点开发两个业务模块：

1. 选题决策：从跨平台热点、榜单、内容和评论中提炼事件与用户情绪，生成有证据、可评估的候选选题。
2. 素材库：管理视频、剧本、小说等素材，支持 AI 解析、作品拆解、证据下钻和知识提炼。

暂不主动扩展“知识资产管理”“方法论迭代”等独立前端模块，除非获得明确批准。

现有单文件 `AI漫剧知识库-前端交互Demo.html` 仅作为产品与交互参考；正式功能必须在 `frontend/`、`backend/` 和 `contracts/` 中实现。

核心数据链路：

`多源采集 → AI解析 → 人工确认 → 结构化数据/知识 → 创作调用 → 效果反馈`

所有重要结论应支持：

`结论 → 证据 → 原始素材/评论/时间码`

## 二、技术架构与模块边界

固定技术栈：

- 前端：React、TypeScript、Vite。
- 后端：Python、FastAPI、Pydantic。
- 数据访问：SQLAlchemy。
- 数据库：PostgreSQL，向量检索优先使用 pgvector。
- Schema 迁移：Alembic。
- 接口与模型契约：OpenAPI、JSON Schema。
- 本地集成：Docker Compose。
- 生产前端：静态资源与 Nginx。

整体调用关系：

`React → FastAPI → Service/Repository → SQLAlchemy → PostgreSQL`

耗时解析任务进入 Worker；采集平台、大模型、对象存储和其他外部服务通过 Adapter 接入，不把第三方实现直接耦合到业务模块。

目录责任：

- 选题决策：
  - `frontend/src/modules/topic-decision/`
  - `backend/app/modules/topic_decision/`
  - `contracts/json-schema/topic-decision/`
- 素材库：
  - `frontend/src/modules/material-library/`
  - `backend/app/modules/material_library/`
  - `contracts/json-schema/material-library/`
- 共享层：
  - `frontend/src/shared/`
  - `backend/app/core/`
  - `backend/app/db/`
  - `backend/app/integrations/`
  - `backend/alembic/`
  - `contracts/openapi/`
  - `infra/`

两个业务模块不得直接引用对方内部代码。公共能力应通过小而稳定的共享接口提供。修改共享层、数据库、契约或基础设施前，必须说明影响范围。

## 三、事实来源与数据规则

开发前按任务读取相应资料：

- 工程入口：`README.md`
- 协作流程：`CONTRIBUTING.md`
- 产品与架构：`Docs/AI漫剧知识库-整体架构与研发方案-v1.1.md`
- 前端交互：`Docs/AI漫剧知识库-前端交互-v1.0.md`
- 选题决策开发：`Docs/选题决策模块开发文档.md`
- 选题推荐算法：`Docs/选题推荐算法V1.md`
- 数据库设计：`Docs/AI漫剧知识库-融合数据库Schema字段说明-v1.0.md`
- 模型输出契约：`contracts/json-schema/`
- API 快照：`contracts/openapi/openapi.json`
- 数据库实现：`backend/app/db/models/` 与 `backend/alembic/versions/`

文档是设计基线，不代表所有功能都已实现。文档、契约和代码冲突时不得自行猜测，应先报告冲突并确认采用哪一版。

开发选题决策时必须同时读取“选题决策开发”和“选题推荐算法”两份文档：开发文档约束实施步骤，算法文档约束指标口径；第一版只启用算法文档中的简化 MVP 算法。

数据库变更必须同时处理：

`SQLAlchemy Model → Alembic Migration → 测试 → 数据库文档`

不得直接修改生产表，不得改写已经执行或合并的 Migration。

AI 数据必须遵守：

- 原始素材、AI Analysis、人工确认结果和 Knowledge Asset 分层保存。
- AI 原始输出不可信，必须经过 Pydantic 或 JSON Schema 校验后才能入库。
- 大模型 Output Schema 与数据库 Schema 解耦。
- 高推理结论不得自动入库，必须保留依据并支持人工修改、确认。
- 视频解析初期优先使用线上多模态大模型跑通链路，之后再按成本逐步切换到本地模型。
- 大文件不直接存 PostgreSQL，应使用对象存储并在数据库中保存元数据和引用。
- 数据采集必须通过 Adapter；未经批准不得引入规避平台限制或存在明显合规风险的抓取方式。

## 四、开发与验证规则

修改前：

1. 阅读相关代码、测试、契约和文档。
2. 确认修改属于哪个业务模块。
3. 检查工作区，保留用户和其他协作者的未提交改动。
4. 优先复用现有能力，不重复建设，不做无关重构。

实现时：

- 功能和 Bug 修复应先补充能证明行为的测试。
- 前端页面必须处理 `loading / success / empty / error` 四种状态。
- 前端不得直接依赖临时常量，应通过 Service 层获取数据。
- API 调整顺序为：
  `契约确认 → 后端实现与测试 → 更新 OpenAPI → 前端适配 → 集成验证`
- AI 输出结构变化时，同步更新 JSON Schema、有效示例和负向测试。
- 新增依赖前说明用途；非必要不引入新框架、消息队列或基础设施。
- 不提交 `.env`、API Key、密码、数据库文件、构建产物或个人配置。

常用验证命令：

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

注意：`pnpm` 命令必须在 `frontend/` 目录执行，或者使用 `pnpm --dir frontend <command>`。

如果修改了 Compose 或 Docker 配置，还应运行：

```bash
docker compose --env-file .env.example \
  -f infra/compose/docker-compose.yml config
```

本机没有 Docker 时应明确说明，并依赖 CI 完成容器验证。

## 五、Git、安全与完成标准

Agent 创建的分支使用：

`codex/<scope>`

提交要求：

- 一个提交只处理一个可独立评审的变更。
- 提交前运行相关测试和 `git diff --check`。
- 不提交无关文件，不覆盖其他协作者的修改。
- 未经明确要求，不删除表、字段、数据、文档或已有 Migration。
- 未经明确要求，不合并 `main`、不强制推送、不重写共享历史。
- 不使用 `git reset --hard`、强制覆盖或其他难以恢复的操作。

任务完成必须同时满足：

1. 请求范围内的代码或文档已完成。
2. 相关测试、类型检查、Lint 和构建通过。
3. 契约、Migration 和文档已按需要同步。
4. 没有提交密钥、临时文件或无关改动。
5. 明确报告验证结果、未验证项和后续风险。

如果任务需要突破以上边界，应先提出方案和影响，获得批准后再实施。
