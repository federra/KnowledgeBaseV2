# 知识库全栈协作框架设计

## 一、目标与边界

建立一个可上传 GitHub、支持多人并行开发、能够逐步演进为正式生产系统的全栈单仓库。当前任务只搭建文件结构和最小可运行骨架，不实现完整业务。

系统最终包含：

- React 前端；
- FastAPI 后端；
- PostgreSQL、SQLAlchemy 与 Alembic；
- 独立 Worker 与外部模型/数据源适配层；
- 前后端共享契约；
- 自动化测试、CI 和部署配置。

首批业务模块为“选题决策”和“素材库”。现有单文件 Demo 保留为交互参考，不继续作为生产代码扩展。

本次不实现全部数据库表、真实 AI 调用、用户登录、外部平台采集和生产部署；这些能力在框架内预留明确位置。

## 二、总体架构

采用模块化单体，而不是微服务或微前端：

`React 前端 → FastAPI API → Service/Repository → SQLAlchemy → PostgreSQL`

耗时任务通过独立 Worker 执行，模型、对象存储和数据采集通过 Adapter 接入。前后端通过 OpenAPI 和 JSON Schema 对齐，前端不得直接依赖数据库结构。

技术栈遵守项目既定约束：PostgreSQL、FastAPI、SQLAlchemy、Alembic、Pydantic/JSON Schema 和 pgvector。首期不引入独立向量库、消息总线、微服务或多 Agent 平台。

## 三、仓库目录

```text
KnowledgeBaseV2/
├── frontend/                              # React + TypeScript + Vite
│   ├── src/
│   │   ├── app/                           # 入口、路由、全局配置
│   │   ├── modules/
│   │   │   ├── topic-decision/            # 选题决策前端
│   │   │   └── material-library/          # 素材库前端
│   │   └── shared/                        # 公共组件、布局、API、样式
│   ├── tests/
│   └── package.json
├── backend/                               # FastAPI 模块化单体
│   ├── app/
│   │   ├── api/                           # 路由注册、依赖和错误映射
│   │   ├── core/                          # 配置、日志、安全和通用异常
│   │   ├── db/
│   │   │   ├── models/                    # 按七个 PostgreSQL Schema 组织
│   │   │   ├── repositories/              # 数据访问
│   │   │   └── session.py
│   │   ├── modules/
│   │   │   ├── topic_decision/            # 选题决策 API 与业务服务
│   │   │   └── material_library/           # 素材库 API 与业务服务
│   │   ├── integrations/                   # 模型、采集、对象存储 Adapter
│   │   └── workers/                        # 耗时与异步任务
│   ├── alembic/                            # 数据库迁移
│   │   └── versions/
│   ├── tests/
│   └── pyproject.toml
├── contracts/                              # 前后端及模型输出共享契约
│   ├── openapi/                            # FastAPI OpenAPI 快照
│   ├── json-schema/
│   │   ├── topic-decision/
│   │   └── material-library/
│   └── examples/                           # 合法示例数据
├── database/                               # 非 Schema 权威文件
│   ├── seeds/                              # 受控种子数据
│   ├── fixtures/                           # 测试数据
│   └── README.md                           # 数据库约束与操作说明
├── infra/
│   ├── docker/                             # 容器文件
│   ├── compose/                            # 本地全栈编排
│   └── deploy/                             # 部署平台配置
├── scripts/                                # 开发、检查和生成脚本
├── tests/
│   └── e2e/                                # 跨前后端端到端测试
├── Docs/                                   # 产品、架构和数据库文档
├── .github/                                # CI、PR 模板和协作配置
├── .env.example
└── README.md
```

数据库业务结构不在 `database/` 中重复定义。正式模型位于 `backend/app/db/models/`，变更只能通过 `backend/alembic/versions/` 中的新迁移完成；`database/` 只保存种子、测试夹具和操作说明。

## 四、业务模块边界与责任

每个业务模块采用前后端对应的垂直切片：

### 选题决策负责人

- `frontend/src/modules/topic-decision/`
- `backend/app/modules/topic_decision/`
- `contracts/json-schema/topic-decision/`
- 对应模块测试

### 素材库负责人

- `frontend/src/modules/material-library/`
- `backend/app/modules/material_library/`
- `contracts/json-schema/material-library/`
- 对应模块测试

### 共享层

以下目录由维护者统一评审：`frontend/src/shared/`、`backend/app/core/`、`backend/app/db/`、`backend/alembic/`、`contracts/openapi/`和`infra/`。

约束：

1. 两个业务模块不得直接互相引用。
2. 模块只能依赖共享层公开接口。
3. 数据库 Model、Migration 和正式文档必须同步变更。
4. 已合并或已执行的 Migration 不允许修改，只能新增后续 Migration。
5. 多分支同时产生 Alembic Head 时，通过合并迁移解决，不覆盖他人迁移。

## 五、前端设计

采用 React、TypeScript、Vite 和 React Router。使用 CSS Modules 与全局设计变量管理样式。

路由包括：

- `/`：重定向到 `/topics`；
- `/topics`：选题决策页面框架；
- `/materials`：素材库页面框架；
- 未匹配路径：统一 404 页面。

选题决策预留候选区、结构化评估、市场饱和度、正反证据和 AI 对话。素材库预留上传、筛选、列表、状态和详情入口。

页面通过 Service 接口访问后端；首期提供 Mock 实现，后续切换真实 API 不改变页面结构。所有页面覆盖 `loading/success/empty/error` 状态。

## 六、后端与数据库设计

FastAPI 采用模块化单体，每个业务模块包含 `router.py`、`schemas.py`、`service.py` 和必要的依赖定义。数据访问集中在 Repository，不在路由中直接执行 SQL。

首期只建立：

- 应用启动和配置加载；
- `/api/health` 健康检查；
- `/api/v1` 路由骨架；
- SQLAlchemy Session 与 Metadata；
- Alembic 配置和空迁移目录；
- 两个业务模块的空 API 边界；
- Worker 与 Adapter 接口位置。

不在框架阶段创建全部 53 张表。后续按闭环逐批实现，正式名称和七个 PostgreSQL Schema 以数据库文档为准。

## 七、契约与数据流

- Pydantic Schema 是 API 请求和响应的运行时校验边界。
- FastAPI OpenAPI 是前端 API 类型生成来源。
- 模型 Output Schema 位于 `contracts/json-schema/`，与数据库 Schema 解耦。
- 示例数据位于 `contracts/examples/`，用于前端 Mock、后端测试和契约测试。
- 前端不能复制维护另一套手写数据库字段定义。

接口变更顺序：`修改契约 → 后端实现与测试 → 更新 OpenAPI → 前端适配 → E2E 验证`。

## 八、本地开发、CI 与部署

本地开发通过 Docker Compose 启动 PostgreSQL，并可分别启动前端和后端。框架提供根目录 README、环境变量模板和统一命令说明。

GitHub Actions 分为：

- Frontend：安装、格式/Lint、类型检查、测试、构建；
- Backend：依赖安装、Lint、类型检查、测试；
- Contract：Schema 校验和 OpenAPI 差异检查；
- Integration：迁移检查与必要的端到端测试。

生产形态保持三层独立：静态前端、FastAPI 容器、托管 PostgreSQL；Worker 可与 API 使用同一代码库、不同启动命令。对象存储和队列按业务需要后接入。

框架不创建远程仓库、不配置生产账号、不写入密钥，也不默认执行生产发布。选择部署平台后再补 CD Workflow。

## 九、本次实现内容与验收

本次搭建：

1. 创建上述正式目录；
2. 创建可运行的 React 应用壳及两个页面骨架；
3. 创建可运行的 FastAPI 应用及健康检查；
4. 创建 SQLAlchemy/Alembic 基础配置，不创建正式业务表；
5. 创建契约、数据库、基础设施和 E2E 目录说明；
6. 创建协作文档、PR 模板和 CI；
7. 保留现有 Demo 与全部项目文档。

最低验收：

- 前端两个路由可独立访问并完成生产构建；
- 后端健康检查和模块路由测试通过；
- Alembic 能读取统一 Metadata；
- 两个模块没有跨模块直接依赖；
- CI 配置覆盖前端、后端和契约检查；
- 协作者按 README 可在独立目录开发；
- 不产生未经确认的数据库业务表或外部资源变更。
