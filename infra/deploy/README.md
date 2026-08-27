# 部署边界

生产环境保持三层独立：静态前端、FastAPI/Worker 容器、托管 PostgreSQL。API 与 Worker 使用同一后端代码和不同启动命令；对象存储、队列、模型服务和采集服务通过 Adapter 接入。

选择云平台后，需要配置 HTTPS、域名、托管数据库、对象存储、密钥管理、日志监控、备份恢复和发布回滚。生产凭证只进入平台 Secret，不写入仓库或镜像。

API 镜像同时携带 Alembic 配置和 Migration。每次发布先给同一镜像注入高权限 `DATABASE_MIGRATION_URL`，执行独立迁移任务 `python -m alembic upgrade head`；成功后再给 API 和 Worker 注入低权限 `DATABASE_URL` 并滚动更新。不得把迁移账号交给应用，也不得由每个 API 实例在启动时并发迁移。

迁移账号只负责 4 个业务 Schema 的 DDL；应用账号只需要这些 Schema 的 `USAGE` 和表级 `SELECT / INSERT / UPDATE`。生产 PostgreSQL 仅允许内网访问，连接强制 TLS，备份和恢复演练必须覆盖 4 个 Schema、跨 Schema 外键、索引及 `alembic_version`。

4 个业务 Schema 由首次 Migration 独占创建和回滚，运维不要预先创建同名 Schema。应用角色由运维创建后，使用 `database/apply_application_grants.sql` 授予最小权限；发布验收必须验证应用角色可读写业务表，但不能 `DELETE`、建表或修改 Schema。

当前 `infra/compose/` 用于本地集成，不等同于生产编排；当前框架不执行远程发布。
