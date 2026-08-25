# GitHub 协作配置

仓库启用团队账号后，在 GitHub 中为以下路径设置负责人和必需评审：

- 选题决策：`frontend/src/modules/topic-decision/`、`backend/app/modules/topic_decision/`、`contracts/json-schema/topic-decision/`
- 素材库：`frontend/src/modules/material-library/`、`backend/app/modules/material_library/`、`contracts/json-schema/material-library/`
- 共享层：`frontend/src/shared/`、`backend/app/core/`、`backend/app/db/`、`backend/alembic/`、`contracts/openapi/`、`infra/`

负责人账号尚未确定时不提交无效的 `CODEOWNERS`。账号确定后创建该文件，并在仓库分支保护中启用 Code Owner Review。
