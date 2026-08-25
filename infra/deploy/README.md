# 部署边界

生产环境保持三层独立：静态前端、FastAPI/Worker 容器、托管 PostgreSQL。API 与 Worker 使用同一后端代码和不同启动命令；对象存储、队列、模型服务和采集服务通过 Adapter 接入。

选择云平台后，需要配置 HTTPS、域名、托管数据库、对象存储、密钥管理、日志监控、备份恢复和发布回滚。生产凭证只进入平台 Secret，不写入仓库或镜像。

API 镜像同时携带 Alembic 配置和 Migration。每次发布先以同一镜像执行独立迁移任务 `python -m alembic upgrade head`，成功后再滚动更新 API 与 Worker；不得由每个 API 实例在启动时并发迁移。

当前 `infra/compose/` 用于本地集成，不等同于生产编排；当前框架不执行远程发布。
