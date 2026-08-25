# 项目级 Agent 协作规则

## 项目定位

本项目是一套支撑 AI 内容生产的知识库系统。系统的目标是帮助创作者进行有效的选题建议、生成优秀的故事大纲、在创作过程中提出决策建议、对作品进行质检，等等。

当前重点服务 AI 漫剧，未来可扩展至真人剧、AI电影、播客和文本生产。

核心链路：
多源内容采集 -> AI结构化解析 -> Knowledge Asset -> 知识检索/调用 -> AI创作系统 -> 生产反馈 -> 知识迭代。

知识库与现有漫剧创作系统独立开发，通过 API / Tool 方式集成。


## 架构原则

- 主数据库使用 PostgreSQL。
- Python 后端使用 FastAPI。
- 数据库访问采用 SQLAlchemy，Schema 迁移使用 Alembic。
- AI 输出必须先经过 Pydantic / JSON Schema 校验，再允许入库。
- 大模型 Output Schema 与数据库 Schema 解耦，不要求模型直接输出对应库表的结构。
- 原始素材、AI Analysis、Knowledge Asset 是不同层级，不混为同一对象。
- 大文件不直接存 PostgreSQL，后续使用对象存储。
- 向量检索优先考虑 pgvector。


## Source of Truth

- 数据库结构：`/Users/nathan/Codex_Projects/KnowledgeBaseV2/Docs/AI漫剧知识库-融合数据库Schema字段说明-v1.0.md`
- 内容解析 Schema：待补充路径
- 产品定位：`/Users/nathan/Codex_Projects/KnowledgeBaseV2/Docs/AI漫剧知识库-整体架构与研发方案-v1.1.md`
- 前端交互：`/Users/nathan/Codex_Projects/KnowledgeBaseV2/Docs/AI漫剧知识库-前端交互-v1.0.md`

实现与文档冲突时，不得自行猜测，应优先读取对应文档。
修改数据库 Schema 时，应同步更新 SQLAlchemy Model、Alembic migration 和相关文档。

## 开发规则

- 修改前先阅读相关代码和 Source of Truth，不重复建设已有能力。
- 数据库结构变化必须通过 Alembic migration，不直接手工修改生产表。
- 不把模型原始输出视为可信数据，必须校验。
- 新增功能优先保持现有架构，非必要不引入新框架和基础设施。
- 修复 Bug 时先定位根因，再修改代码。
- 完成任务后必须运行相关测试，并说明验证结果。

## 边界

- 未经明确要求，不删除现有表、字段或数据。
- 未经明确要求，不改变已确定的核心技术栈；但可以提建议让我审批。
- 不提交 API Key、数据库密码等秘密信息。
- 不因为局部需求大规模重构无关模块。
- 不直接修改已有 migration；已执行的 migration 应新增后续 migration。
- 不为了所谓最佳实践引入当前项目不需要的复杂基础设施。
