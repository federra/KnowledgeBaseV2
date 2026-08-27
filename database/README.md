# 数据库目录

本目录不定义正式数据库结构，只保存受控种子数据、测试夹具和操作说明。

数据库结构的权威实现是 `backend/app/db/models/` 中的 SQLAlchemy Model；每次结构变化必须在 `backend/alembic/versions/` 新增 Migration，并同步数据库文档。已经合并或执行的 Migration 不得改写。

当前首次迁移创建 4 个数据域、11 张业务表：

- `kb_source`：来源批次、平台对象、榜单记录。
- `kb_content`：统一作品、平台作品匹配、素材文件。
- `kb_analysis`：分析任务、选题信号。
- `kb_decision`：候选选题、候选证据、人工已选选题。

`public` 只保留 Alembic 自己的 `alembic_version`，不放业务表。

4 个业务 Schema 由首次 Migration 创建并拥有。运维不要预先创建同名 Schema；这样 `upgrade` 和 `downgrade` 的对象所有权一致，不会误删外部命名空间。

常用命令在 `backend/` 中执行：

```bash
python -m alembic revision --autogenerate -m "describe change"
python -m alembic upgrade head
python -m alembic heads
python -m alembic merge heads -m "merge migration heads"
```

本地使用 Docker Compose 时，`migrate` 服务会在 PostgreSQL 健康后执行 `alembic upgrade head`，迁移成功后 API 才启动：

```bash
cp .env.example .env
docker compose --env-file .env -f infra/compose/docker-compose.yml up --build
```

只启动数据库并执行迁移：

```bash
docker compose --env-file .env -f infra/compose/docker-compose.yml up -d postgres
docker compose --env-file .env -f infra/compose/docker-compose.yml run --rm migrate
```

服务器发布使用两个连接：`DATABASE_MIGRATION_URL` 注入一次性迁移任务，账号可创建或修改 4 个业务 Schema；`DATABASE_URL` 注入 API 和 Worker，账号只拥有业务读写权限。生产环境缺少 `DATABASE_MIGRATION_URL` 时迁移会直接失败，不会回退到应用账号。

运维创建应用登录角色后，由 Migration 账号执行最小权限模板；角色名通过 `psql` 变量传入，脚本不会创建角色或保存密码：

```bash
psql "$DATABASE_MIGRATION_PSQL_URL" \
  -v ON_ERROR_STOP=1 \
  -v application_role=knowledge_app \
  -f database/apply_application_grants.sql
```

模板只授予 4 个 Schema 的 `USAGE` 和现有、未来表的 `SELECT / INSERT / UPDATE`，不授予 `DELETE`、Schema `CREATE` 或其他 DDL。迁移和授权成功后再发布 API，禁止多个 API 实例并发执行迁移。

种子数据只能引用已存在的稳定 Schema，测试夹具不得作为生产初始化数据使用。生产数据库不得通过手工 SQL 改表，也不得使用业务硬删除作为日常流程。
