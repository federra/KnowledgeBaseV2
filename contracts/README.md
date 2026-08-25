# 共享契约

本目录保存前后端与模型解析链路共同遵守的公开契约，不保存数据库表结构。

- `json-schema/`：AI 结构化输出和跨进程数据校验。
- `examples/`：与 Schema 一一对应的合法示例，供前端 Mock、后端测试和契约测试复用。
- `openapi/`：由 FastAPI 导出的 API 契约快照。

变更顺序：`修改契约 → 后端实现与测试 → 更新 OpenAPI → 前端适配 → E2E 验证`。模型 Output Schema 与数据库 Schema 必须保持解耦。

在项目根目录执行 `backend/.venv/bin/python -m scripts.validate_contracts` 可校验全部示例。
