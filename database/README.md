# 数据库目录

本目录不定义正式数据库结构，只保存受控种子数据、测试夹具和操作说明。

数据库结构的权威实现是 `backend/app/db/models/` 中的 SQLAlchemy Model；每次结构变化必须在 `backend/alembic/versions/` 新增 Migration，并同步数据库文档。已经合并或执行的 Migration 不得改写。

常用命令在 `backend/` 中执行：

```bash
python -m alembic revision --autogenerate -m "describe change"
python -m alembic upgrade head
python -m alembic heads
python -m alembic merge heads -m "merge migration heads"
```

框架阶段不创建正式业务表。种子数据只能引用已存在的稳定 Schema，测试夹具不得作为生产初始化数据使用。
