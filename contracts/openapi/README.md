# OpenAPI 快照

该目录保存由 FastAPI 应用生成并经过评审的 OpenAPI 快照。前端 API 类型从快照生成，不手工复制数据库字段。

更新后端接口后，在项目根目录执行 `backend/.venv/bin/python -m scripts.export_openapi`，提交新的 `openapi.json` 并评审差异。CI 使用 `--check` 阻止应用契约与快照不一致。
