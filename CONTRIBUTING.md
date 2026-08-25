# 协作开发规则

## 分支与提交

- 功能分支使用 `codex/<scope>` 或团队约定的同类短名称。
- 一个提交只处理一个可独立评审的变更。
- 不提交 `.env`、数据库文件、构建产物、密钥或个人 IDE 配置。
- 不修改他人未提交文件；合并前运行受影响模块的测试、类型检查和构建。

## 业务模块边界

选题决策负责人修改 `frontend/src/modules/topic-decision/`、`backend/app/modules/topic_decision/`、`contracts/json-schema/topic-decision/` 及对应测试。素材库负责人修改对应的 `material-library`、`material_library` 路径及其测试。

两个模块不得直接互相引用。公共能力先形成小而稳定的共享接口，再提交共享层评审；不要为了局部需求重构无关模块。

## 契约与数据库

接口调整遵循：`修改契约 → 后端实现与测试 → 更新 OpenAPI → 前端适配 → E2E 验证`。

数据库 Model 位于 `backend/app/db/models/`，迁移位于 `backend/alembic/versions/`。不得手工修改生产表，不得改写已经合并或执行的 Migration。多分支产生多个 Alembic Head 时，使用新的合并迁移统一 Head。

## Pull Request

PR 必须说明影响的业务模块、API 或 JSON Schema 变化、数据库迁移变化和验证命令结果。共享层、数据库、契约或基础设施变化必须由维护者评审。

合并门槛：受影响测试通过、Ruff/Mypy 或 TypeScript 检查通过、前端生产构建通过、契约示例通过 `scripts.validate_contracts`。修改容器配置时同时运行 Compose 配置校验；本机未安装 Docker 时，需要依赖 CI 完成这一项。
