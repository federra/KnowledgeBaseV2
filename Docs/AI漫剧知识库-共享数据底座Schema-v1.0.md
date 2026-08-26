---
document_type: database_schema_design
project: AI漫剧知识库
scope: shared_data_foundation_and_topic_decision
version: "1.0"
status: draft_for_review
updated_at: 2026-08-26
database: PostgreSQL 17
postgres_schemas:
  - kb_source
  - kb_content
  - kb_analysis
  - kb_decision
source_documents:
  - README.md
  - CONTRIBUTING.md
  - Docs/AI漫剧知识库-整体架构与研发方案-v1.1.md
  - Docs/AI漫剧知识库-前端交互-v1.0.md
  - Docs/选题决策模块开发文档.md
  - Docs/选题推荐算法V1.md
  - contracts/json-schema/topic-decision/
  - contracts/json-schema/material-library/
  - backend/app/modules/topic_decision/
  - backend/app/modules/material_library/
---

# AI漫剧知识库共享数据底座 Schema v1.0

## 一、设计结论与领域边界

### 1.1 结论

数据库不按“选题决策、素材库”等前端功能模块划分，而按数据身份和生命周期划分为4个 PostgreSQL Schema：

```text
knowledge_base
├── kb_source      外部来源、采集批次和榜单事实
├── kb_content     统一作品、来源身份映射和素材文件
├── kb_analysis    可版本化的AI分析任务与结构化结果
└── kb_decision    候选选题、评分、人工决策和证据关系
```

两个产品模块是对这些数据域的不同组合，不拥有独立数据库命名空间：

| 产品模块 | 读取 | 写入 |
|---|---|---|
| 选题决策 | `kb_source + kb_content + kb_analysis + kb_decision` | 分析任务、信号标注、候选及决策 |
| 素材库 | `kb_source + kb_content + kb_analysis` | 统一作品、素材文件及解析任务 |

同一部作品只在 `kb_content.work` 保存一个内部身份。榜单平台对象、外部链接、上传视频、剧本和小说通过映射或外键关联该作品，避免两个功能模块重复保存作品和分析数据。

### 1.2 第一版表集

第一版定义10张表：

```text
kb_source.source_batch
kb_source.source_item
kb_source.ranking_observation

kb_content.work
kb_content.work_source_link
kb_content.content_asset

kb_analysis.analysis_run
kb_analysis.topic_signal

kb_decision.topic_candidate
kb_decision.candidate_evidence
```

表数增加的原因是把旧设计中混在一起的“采集批次、外部对象、榜单观测、统一作品、分析任务和决策结果”拆开。每张表对应一个可独立复用、拥有不同生命周期的数据对象。

### 1.3 第一版不做

- 不建立名为 `topic_decision` 或 `material_library` 的 PostgreSQL Schema。
- 不把标题当作作品唯一键，也不因标题相似自动合并作品。
- 不建设平台、榜单、情绪、母题等字典表；固定小枚举使用 `varchar + CHECK`。
- 不持久化完整工作区 JSON；工作区由活动分析任务及其关联数据组装。
- 不引入 pgvector、分区表、独立缓存、消息队列或数据库触发器。
- 不定义素材深度解析的全部结果表；第一版先固定作品、素材和通用分析任务边界，具体解析结果按独立 Output Schema 后续增加。
- 不保存 API Key、数据库密码、模型密钥、大文件二进制或服务器本地绝对路径。

### 1.4 通用字段规则

| 规则 | 口径 |
|---|---|
| 主键 | `uuid`，由应用生成，不依赖 PostgreSQL 扩展 |
| 时间 | `timestamptz`，服务端统一使用UTC，前端按用户时区显示 |
| 命名 | Schema、表、字段、索引和约束统一使用 `snake_case` |
| 枚举 | `varchar + CHECK`，避免 PostgreSQL ENUM 的跨分支演进成本 |
| 分值 | `smallint`，统一限制在 `0～100` |
| 平台数值 | `numeric(20,4)`，不使用浮点数 |
| 易变结构 | 原始响应、匹配依据和指标说明使用 `jsonb` |
| 稳定字段 | 经常筛选、关联、排序和统计的数据使用正式列 |
| 文本 | 必填文本除长度限制外，必须满足 `btrim(value) <> ''` |
| 删除 | 业务API不提供硬删除；外键默认 `ON DELETE RESTRICT` |
| 更新时间 | `updated_at` 由应用显式维护，不增加触发器 |

## 二、共享身份与数据关系

### 2.1 关系模型

```mermaid
erDiagram
    SOURCE_BATCH ||--o{ RANKING_OBSERVATION : contains
    SOURCE_ITEM ||--o{ RANKING_OBSERVATION : appears_as
    WORK ||--o{ WORK_SOURCE_LINK : has_identity
    SOURCE_ITEM ||--o{ WORK_SOURCE_LINK : maps_to
    WORK ||--o{ CONTENT_ASSET : owns
    SOURCE_ITEM o|--o{ CONTENT_ASSET : provides

    SOURCE_BATCH o|--o{ ANALYSIS_RUN : analyzed_by
    WORK o|--o{ ANALYSIS_RUN : analyzed_by
    CONTENT_ASSET o|--o{ ANALYSIS_RUN : parsed_by
    ANALYSIS_RUN ||--o{ TOPIC_SIGNAL : produces
    RANKING_OBSERVATION ||--o{ TOPIC_SIGNAL : receives

    ANALYSIS_RUN ||--o{ TOPIC_CANDIDATE : generates
    TOPIC_CANDIDATE ||--o{ CANDIDATE_EVIDENCE : has
    RANKING_OBSERVATION o|--o{ CANDIDATE_EVIDENCE : supports
    WORK o|--o{ CANDIDATE_EVIDENCE : validates
    CONTENT_ASSET o|--o{ CANDIDATE_EVIDENCE : proves
```

关系口径：

- `source_item`表示平台上的稳定对象，`ranking_observation`表示该对象在某次榜单中的事实；同一对象可以有多次榜单观测。
- `work`表示系统内部统一作品，标题不唯一；一个作品可以对应多个平台对象和多个素材文件。
- `work_source_link`保存外部对象与内部作品的匹配过程，不直接覆盖或删除错误匹配历史。
- `analysis_run`可以分析来源批次、统一作品或素材文件，但一次任务只能有一个主目标。
- 选题候选只保存决策结果，原始榜单、作品和素材证据通过 `candidate_evidence` 下钻。

### 2.2 作品识别规则

识别顺序固定为“强身份自动匹配→组合元数据建议→语义候选→人工确认”：

| 证据 | 处理方式 | `match_method` |
|---|---|---|
| 同平台 `external_id` 一致 | 自动识别同一平台对象，并复用其已确认作品关系 | `external_id` |
| 规范化URL一致 | 自动识别同一平台对象；URL先移除跟踪参数并提取平台ID | `url` |
| 上传文件 SHA-256 一致 | 返回已有素材及其作品关系，不重复创建文件记录 | `file_hash` |
| 标题＋作者/出品方＋年份＋集数唯一匹配 | 生成待确认建议，不自动合并 | `metadata` |
| 标题、简介、人物和剧情语义相似 | 只生成候选，不自动合并 | `semantic` |
| 用户明确选择已有作品 | 人工确认关联 | `manual` |

禁止规则：只有标题相同、只有AI相似度较高、只有不稳定展示URL时，不得自动确认同一作品。

匹配状态：

```text
auto_matched    由平台ID、规范化URL等确定性身份自动确认
pending_review  元数据或语义匹配建议，等待人工判断
confirmed       人工确认
rejected        人工否决或纠正
```

重复作品处理：如果错误创建两个 `work`，不得直接删除。保留主作品，把重复作品标记为 `merged` 并写入 `merged_into_work_id`；来源映射、素材和后续分析在事务中迁移到主作品。

### 2.3 两个模块的复用路径

```text
榜单导入
→ source_item识别平台对象
→ ranking_observation保存排名事实
→ work_source_link关联统一作品
→ 选题分析复用作品和历史榜单

素材上传
→ SHA-256检查重复文件
→ 根据平台链接或元数据查找source_item/work
→ 人工确认统一作品
→ content_asset关联work
→ 素材解析结果可被选题证据和作品学习共同使用
```

## 三、表结构

### 3.1 `kb_source.source_batch`

用途：保存一次已成功读取并通过基础校验的来源数据批次。同一批来源数据可以被不同模型或算法重复分析，不与分析任务绑定。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `batch_type` | `varchar(32)` | 否 | 无 | 第一版固定 `ranking_snapshot` |
| `ingestion_method` | `varchar(32)` | 否 | 无 | `csv / manual / adapter` |
| `source_hash` | `varchar(71)` | 否 | 无 | 原始文件字节或Adapter规范化响应的Hash，格式为`sha256:`加64位小写十六进制 |
| `source_reference` | `text` | 是 | `NULL` | 对象存储键、受控URI或外部批次ID，不保存服务器本地绝对路径 |
| `is_demo` | `boolean` | 否 | `false` | 是否为演示数据 |
| `imported_by` | `varchar(100)` | 是 | `NULL` | 导入人稳定标识 |
| `created_at` | `timestamptz` | 否 | `now()` | 批次创建时间 |

唯一约束 `(batch_type, source_hash)`：相同原始输入不重复保存批次，但允许基于该批次创建多个不同版本的 `analysis_run`。

### 3.2 `kb_source.source_item`

用途：保存外部平台上的稳定对象身份。作品、热点和演员都可以成为来源对象，但只有 `item_type='work'` 的对象能匹配统一作品。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `source_platform` | `varchar(32)` | 否 | 无 | 当前 `redfruit / douyin` |
| `item_type` | `varchar(32)` | 否 | 无 | `work / hot_topic / actor` |
| `source_key` | `varchar(160)` | 否 | 无 | Adapter生成的平台内稳定键；无可靠身份时使用新键，不以标题强制复用 |
| `identity_method` | `varchar(24)` | 否 | 无 | `external_id / url / generated` |
| `external_id` | `varchar(160)` | 是 | `NULL` | 平台公开或接口稳定ID |
| `canonical_url` | `text` | 是 | `NULL` | 去除跟踪参数后的规范化URL |
| `canonical_url_hash` | `char(64)` | 是 | `NULL` | 规范化URL的SHA-256，用于唯一索引 |
| `display_title` | `varchar(200)` | 否 | 无 | 当前展示标题，不作为唯一键 |
| `summary` | `varchar(1000)` | 是 | `NULL` | 当前来源摘要 |
| `metadata` | `jsonb` | 否 | `{}` | 平台特有身份字段，必须为JSON对象 |
| `first_seen_at` | `timestamptz` | 否 | 无 | 首次发现时间 |
| `last_seen_at` | `timestamptz` | 否 | 无 | 最近发现时间 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 当前展示信息更新时间 |

唯一约束：

- `(source_platform, source_key)` 全表唯一。
- `(source_platform, item_type, external_id)` 在 `external_id IS NOT NULL` 时唯一。
- `(source_platform, canonical_url_hash)` 在URL Hash非空时唯一。
- `identity_method='external_id'`时`external_id`非空；`identity_method='url'`时`canonical_url`和`canonical_url_hash`同时非空。

### 3.3 `kb_source.ranking_observation`

用途：保存某个来源对象在某次批次、某个榜单中的排名事实。跨榜重复保留，因为多榜曝光参与热度和饱和度计算。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `source_batch_id` | `uuid` | 否 | 无 | 外键→`kb_source.source_batch.id` |
| `source_item_id` | `uuid` | 否 | 无 | 外键→`kb_source.source_item.id` |
| `record_key` | `varchar(80)` | 否 | 无 | 对应现有契约的 `record_id`，同批次唯一 |
| `board_type` | `varchar(64)` | 否 | 无 | 当前9类榜单 |
| `rank` | `smallint` | 否 | 无 | `1～10` |
| `observed_title` | `varchar(200)` | 否 | 无 | 当次采集看到的标题，避免后续标题更新破坏历史 |
| `observed_summary` | `varchar(500)` | 否 | 无 | 当次事实摘要，与现有榜单契约一致 |
| `metric_name` | `varchar(80)` | 否 | 无 | 如 `play_count / score / hot_value` |
| `metric_value` | `numeric(20,4)` | 是 | `NULL` | 可计算指标，不可用时为空 |
| `metric_display` | `varchar(120)` | 否 | 无 | 页面原样展示文本 |
| `observed_url` | `text` | 是 | `NULL` | 当次真实公开链接；无链接时为空 |
| `collected_at` | `timestamptz` | 否 | 无 | 来源采集时间，必须带时区 |
| `raw_payload` | `jsonb` | 否 | `{}` | 当次原始条目对象，必须为JSON对象 |
| `created_at` | `timestamptz` | 否 | `now()` | 入库时间 |

唯一约束：`(source_batch_id, record_key)`、`(source_batch_id, board_type, rank)`和`(source_batch_id, board_type, source_item_id)`。

榜单类型和平台语义继续遵循现有契约：红果演员榜只能关联演员对象；其他榜单不得关联演员对象；平台必须与榜单前缀一致。这类跨表规则由Service在批次提交前统一校验。

### 3.4 `kb_content.work`

用途：保存系统内部统一作品身份，是榜单作品、上传素材、作品分析和相似作品查询的共同主对象。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键，不对外表达业务含义 |
| `canonical_title` | `varchar(200)` | 否 | 无 | 人工确认或系统采用的标准标题，不唯一 |
| `normalized_title` | `varchar(200)` | 否 | 无 | 去除书名号、空白和常见营销后缀后的检索标题，不唯一 |
| `work_type` | `varchar(32)` | 否 | `unknown` | `micro_drama / drama / film / novel / other / unknown` |
| `summary` | `text` | 是 | `NULL` | 作品简介 |
| `release_year` | `smallint` | 是 | `NULL` | 发行年份，合理区间 `1900～2100` |
| `episode_count` | `integer` | 是 | `NULL` | 集数，必须大于0 |
| `creator_name` | `varchar(200)` | 是 | `NULL` | 作者、编剧或主要创作者 |
| `producer_name` | `varchar(200)` | 是 | `NULL` | 出品方或制作方 |
| `status` | `varchar(16)` | 否 | `active` | `active / merged` |
| `merged_into_work_id` | `uuid` | 是 | `NULL` | 自外键→`kb_content.work.id` |
| `metadata` | `jsonb` | 否 | `{}` | 尚未稳定的作品元数据，必须为JSON对象 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 最后更新时间 |

约束：`active`时`merged_into_work_id`为空；`merged`时必须指向另一个`active`作品，且不得指向自身。目标作品状态属于跨行规则，由Service在合并事务中校验；标题不建立唯一约束。

### 3.5 `kb_content.work_source_link`

用途：保存外部来源对象与统一作品的匹配建议和确认结果，使错误匹配可否决、可重做、可追溯。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `work_id` | `uuid` | 否 | 无 | 外键→`kb_content.work.id` |
| `source_item_id` | `uuid` | 否 | 无 | 外键→`kb_source.source_item.id` |
| `match_status` | `varchar(24)` | 否 | 无 | `auto_matched / pending_review / confirmed / rejected` |
| `match_method` | `varchar(24)` | 否 | 无 | `external_id / url / file_hash / metadata / semantic / manual` |
| `confidence_score` | `smallint` | 是 | `NULL` | `0～100`，只辅助排序，不替代匹配证据或人工判断 |
| `match_evidence` | `jsonb` | 否 | `{}` | 参与匹配的字段、差异和理由，必须为JSON对象 |
| `decided_by` | `varchar(100)` | 是 | `NULL` | 人工确认或否决人的稳定标识 |
| `decided_at` | `timestamptz` | 是 | `NULL` | 人工决策时间 |
| `created_at` | `timestamptz` | 否 | `now()` | 建议创建时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 状态更新时间 |

针对`match_status IN ('auto_matched','pending_review','confirmed')`建立`(work_id, source_item_id)`部分唯一索引，防止同一匹配对存在多个当前记录；`rejected`记录继续保留。同一`source_item`最多只能有一条`auto_matched / confirmed`关系。只有`item_type='work'`的来源对象可以进入本表。

状态约束：`auto_matched`只能使用`external_id / url / file_hash`；`metadata / semantic`首次只能进入`pending_review`；`confirmed / rejected`必须填写`decided_at`。

### 3.6 `kb_content.content_asset`

用途：保存视频、剧本、小说等实际素材的元数据和对象存储引用。大文件不进入PostgreSQL。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `work_id` | `uuid` | 是 | `NULL` | 外键→`kb_content.work.id`；上传后尚未识别作品时允许为空 |
| `source_item_id` | `uuid` | 是 | `NULL` | 外键→`kb_source.source_item.id`；有明确平台来源时填写 |
| `asset_type` | `varchar(24)` | 否 | 无 | `video / script / novel / other` |
| `display_name` | `varchar(240)` | 否 | 无 | 素材列表展示名称 |
| `original_filename` | `varchar(500)` | 是 | `NULL` | 原始文件名，不作为身份依据 |
| `object_key` | `text` | 否 | 无 | 对象存储键，不保存公开永久URL |
| `mime_type` | `varchar(160)` | 否 | 无 | MIME类型 |
| `size_bytes` | `bigint` | 否 | 无 | 文件大小，必须大于0 |
| `sha256` | `char(64)` | 否 | 无 | 文件内容Hash，全表唯一 |
| `source_url` | `text` | 是 | `NULL` | 外部原始链接 |
| `metadata` | `jsonb` | 否 | `{}` | 媒体、页数、时长等易变元数据，必须为JSON对象 |
| `created_by` | `varchar(100)` | 是 | `NULL` | 上传人稳定标识 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 作品归属或状态更新时间 |

相同SHA-256不得重复创建；上传接口返回已有素材。若`source_item_id`已确认关联作品，`work_id`必须与其已确认作品一致，该跨表规则由Service校验。解析状态不在素材表重复保存，由该素材当前`material_parse`任务的状态派生。

### 3.7 `kb_analysis.analysis_run`

用途：保存跨功能复用的AI/规则分析任务。来源批次、统一作品和素材文件都可以成为分析目标，但一次任务只能有一个主目标。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `analysis_type` | `varchar(32)` | 否 | 无 | `topic_decision / material_parse / work_analysis` |
| `scope_key` | `varchar(200)` | 否 | 无 | Service生成的当前版本作用域，如`topic-decision:workspace`或`asset:<uuid>:parse` |
| `idempotency_key` | `varchar(128)` | 否 | 无 | 请求幂等键，全表唯一 |
| `source_batch_id` | `uuid` | 是 | `NULL` | 外键→`kb_source.source_batch.id` |
| `work_id` | `uuid` | 是 | `NULL` | 外键→`kb_content.work.id` |
| `content_asset_id` | `uuid` | 是 | `NULL` | 外键→`kb_content.content_asset.id` |
| `status` | `varchar(16)` | 否 | `pending` | `pending / running / succeeded / failed` |
| `calculation_version` | `varchar(50)` | 是 | `NULL` | 规则计算版本；选题任务当前为`topic-mvp-v1` |
| `model_provider` | `varchar(50)` | 是 | `NULL` | 模型配置解析成功后写入，不保存密钥 |
| `model_name` | `varchar(120)` | 是 | `NULL` | 本次使用的模型名 |
| `prompt_version` | `varchar(50)` | 否 | 无 | Prompt集合版本 |
| `output_schema_version` | `varchar(50)` | 否 | 无 | Output Schema集合版本 |
| `is_current` | `boolean` | 否 | `false` | 是否为该`analysis_type + scope_key`的当前成功结果 |
| `requested_by` | `varchar(100)` | 是 | `NULL` | 发起人稳定标识 |
| `error_code` | `varchar(80)` | 是 | `NULL` | 脱敏错误码 |
| `error_message` | `varchar(2000)` | 是 | `NULL` | 脱敏错误摘要 |
| `created_at` | `timestamptz` | 否 | `now()` | 请求创建时间 |
| `started_at` | `timestamptz` | 是 | `NULL` | 实际开始时间 |
| `heartbeat_at` | `timestamptz` | 是 | `NULL` | 运行心跳 |
| `completed_at` | `timestamptz` | 是 | `NULL` | 成功或失败结束时间 |
| `activated_at` | `timestamptz` | 是 | `NULL` | 成为当前结果的时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 状态更新时间 |

约束：

- `num_nonnulls(source_batch_id, work_id, content_asset_id) = 1`。
- `topic_decision`必须以`source_batch`为目标并填写`calculation_version`；`material_parse`必须以`content_asset`为目标；`work_analysis`必须以`work`为目标。
- `pending`时开始和结束时间为空；`running`时`started_at / heartbeat_at`非空且`completed_at`为空；终态必须填写`completed_at`。
- `succeeded`时模型信息和结束时间非空；`failed`时错误摘要非空；`is_current=true`时必须为成功状态。
- 同一`analysis_type + scope_key`最多一个`running`任务、一个`is_current`任务。

### 3.8 `kb_analysis.topic_signal`

用途：保存选题分析任务对榜单事实生成的结构化信号。相同榜单事实可被不同模型版本重复分析，不覆盖旧结果。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `analysis_run_id` | `uuid` | 否 | 无 | 外键→`kb_analysis.analysis_run.id` |
| `ranking_observation_id` | `uuid` | 否 | 无 | 外键→`kb_source.ranking_observation.id` |
| `audience` | `varchar(120)` | 否 | 无 | 目标人群 |
| `primary_emotion` | `varchar(16)` | 否 | 无 | `仇恨/爽感/怜悯/好奇/虐恋/甜宠/共情` |
| `secondary_emotion` | `varchar(16)` | 是 | `NULL` | 最多一个且不得与主情绪相同 |
| `mother_theme` | `varchar(80)` | 否 | 无 | 时代母题 |
| `mother_theme_status` | `varchar(16)` | 否 | 无 | `formal / candidate` |
| `core_conflict` | `varchar(240)` | 否 | 无 | 核心冲突 |
| `narrative_mechanism` | `varchar(160)` | 否 | 无 | 叙事机制 |
| `reasoning` | `varchar(500)` | 否 | 无 | 标签依据 |
| `review_status` | `varchar(16)` | 否 | `pending` | `pending / confirmed / edited / rejected` |
| `reviewed_by` | `varchar(100)` | 是 | `NULL` | 审核人稳定标识 |
| `reviewed_at` | `timestamptz` | 是 | `NULL` | 审核时间 |
| `raw_output` | `jsonb` | 否 | 无 | 首次通过契约校验的模型输出，不被人工编辑覆盖 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 字段或审核状态更新时间 |

唯一约束 `(analysis_run_id, ranking_observation_id)`。Service必须验证任务类型为`topic_decision`，且榜单观测属于该任务的`source_batch`。

审核约束：`pending`时`reviewed_at`为空；`confirmed / edited / rejected`时`reviewed_at`非空。`raw_output`只允许插入，不允许后续编辑覆盖。

### 3.9 `kb_decision.topic_candidate`

用途：保存选题分析任务生成的候选、MVP规则分数和人工决策。它是业务决策结果，不承载原始来源或素材副本。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `analysis_run_id` | `uuid` | 否 | 无 | 外键→`kb_analysis.analysis_run.id` |
| `candidate_key` | `varchar(80)` | 否 | 无 | API候选ID，格式`topic-[a-z0-9-]+` |
| `title` | `varchar(120)` | 否 | 无 | 候选标题 |
| `audience` | `varchar(120)` | 否 | 无 | 目标人群 |
| `primary_emotion` | `varchar(16)` | 否 | 无 | 主情绪 |
| `secondary_emotion` | `varchar(16)` | 是 | `NULL` | 次情绪 |
| `mother_theme` | `varchar(80)` | 否 | 无 | 时代母题 |
| `protagonist_identity` | `varchar(160)` | 否 | 无 | 主角身份 |
| `current_conflict` | `varchar(240)` | 否 | 无 | 当下冲突 |
| `counter_action` | `varchar(240)` | 否 | 无 | 反套路行动 |
| `long_track` | `varchar(240)` | 否 | 无 | 长线轨迹 |
| `social_heat` | `smallint` | 否 | 无 | `0～100` |
| `content_heat` | `smallint` | 否 | 无 | `0～100` |
| `story_completeness` | `smallint` | 否 | 无 | `0～100` |
| `evidence_coverage` | `smallint` | 否 | 无 | `0～100` |
| `saturation_score` | `smallint` | 否 | 无 | `0～100` |
| `saturation_level` | `varchar(16)` | 否 | 无 | `low / medium / high`，与分值区间一致 |
| `priority_score` | `smallint` | 否 | 无 | `0～100`，不得解释为成功率 |
| `future_window` | `varchar(24)` | 否 | 无 | `insufficient / weeks_4_8 / weeks_2_4 / weeks_0_2` |
| `counter_evidence_status` | `varchar(16)` | 否 | 无 | `found / not_found / insufficient` |
| `eligibility_status` | `varchar(16)` | 否 | 无 | `eligible / ineligible` |
| `eligibility_reasons` | `jsonb` | 否 | `[]` | 机器可读门槛判断数组 |
| `decision_status` | `varchar(16)` | 否 | `generated` | `generated / shortlisted / selected / rejected` |
| `decision_note` | `varchar(1000)` | 是 | `NULL` | 人工判断说明 |
| `decided_by` | `varchar(100)` | 是 | `NULL` | 决策人稳定标识 |
| `decided_at` | `timestamptz` | 是 | `NULL` | 最近一次人工决策时间 |
| `metric_explanations` | `jsonb` | 否 | `[]` | 指标公式、理由和证据键数组 |
| `raw_output` | `jsonb` | 否 | `{}` | 经契约校验的原始候选输出 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 最后更新时间 |

唯一约束 `(analysis_run_id, candidate_key)`；每个分析任务最多一个`selected`候选；`ineligible`候选不得进入`shortlisted / selected`；Service必须验证分析任务类型为`topic_decision`。

全部分值限制在`0～100`；`saturation_score`处于`0～34 / 35～64 / 65～100`时，`saturation_level`必须分别为`low / medium / high`；次情绪不得与主情绪相同。`future_window`由API映射为：`insufficient→证据不足`、`weeks_4_8→未来4～8周`、`weeks_2_4→未来2～4周`、`weeks_0_2→未来0～2周`。

### 3.10 `kb_decision.candidate_evidence`

用途：把候选结论关联到榜单事实、统一作品或素材证据，并支持原始链接、作品分析、文件时间码或文本段落下钻。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `candidate_id` | `uuid` | 否 | 无 | 外键→`kb_decision.topic_candidate.id` |
| `evidence_type` | `varchar(20)` | 否 | 无 | `positive / negative / similar_work` |
| `ranking_observation_id` | `uuid` | 是 | `NULL` | 外键→`kb_source.ranking_observation.id` |
| `work_id` | `uuid` | 是 | `NULL` | 外键→`kb_content.work.id` |
| `content_asset_id` | `uuid` | 是 | `NULL` | 外键→`kb_content.content_asset.id` |
| `locator` | `jsonb` | 否 | `{}` | 时间码、集数、章节或段落定位，必须为JSON对象 |
| `note` | `varchar(500)` | 是 | `NULL` | 支持、反驳或相似关系说明 |
| `sort_order` | `smallint` | 否 | `0` | 展示顺序，必须大于等于0 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |

约束：`num_nonnulls(ranking_observation_id, work_id, content_asset_id) = 1`。针对三种目标分别建立部分唯一索引，防止同一候选重复关联同类型证据。候选引用榜单观测时，Service必须验证观测属于候选分析任务的来源批次。

## 四、约束、索引与业务流程

### 4.1 关键索引

第一版只建立支撑身份识别、历史查询和工作区读取的索引：

| 表 | 索引/唯一约束 | 用途 |
|---|---|---|
| `source_batch` | UNIQUE `(batch_type, source_hash)` | 同一原始批次只保存一次 |
| `source_item` | UNIQUE `(source_platform, source_key)` | 平台稳定身份 |
| `source_item` | 部分UNIQUE `(source_platform, item_type, external_id)` | 外部ID自动识别 |
| `source_item` | 部分UNIQUE `(source_platform, canonical_url_hash)` | 规范化URL自动识别 |
| `ranking_observation` | UNIQUE `(source_batch_id, board_type, rank)` | 榜单排名完整性 |
| `ranking_observation` | INDEX `(source_item_id, collected_at DESC)` | 跨批次榜单历史 |
| `work` | INDEX `(normalized_title)` | 作品候选检索，不作为唯一键 |
| `work_source_link` | 部分UNIQUE `(work_id, source_item_id)` WHERE状态未否决 | 同一匹配对只有一个当前记录 |
| `work_source_link` | 部分UNIQUE `(source_item_id)` WHERE状态已确认 | 一个平台对象只能归属一个有效作品 |
| `content_asset` | UNIQUE `(sha256)` | 文件去重 |
| `analysis_run` | UNIQUE `(idempotency_key)` | 请求幂等 |
| `analysis_run` | 部分UNIQUE `(analysis_type, scope_key)` WHERE `status='running'` | 同作用域避免并发重复任务 |
| `analysis_run` | 部分UNIQUE `(analysis_type, scope_key)` WHERE `is_current` | 当前结果唯一 |
| `topic_signal` | UNIQUE `(analysis_run_id, ranking_observation_id)` | 同任务不重复分析同一观测 |
| `topic_candidate` | INDEX `(analysis_run_id, eligibility_status, priority_score DESC)` | 工作区排序 |
| `topic_candidate` | 部分UNIQUE `(analysis_run_id)` WHERE `decision_status='selected'` | 每次分析最多选中一个候选 |
| `candidate_evidence` | 针对3种目标分别建立部分UNIQUE | 防止候选重复关联同类证据 |

JSONB第一版不建立通用GIN索引。只有真实查询和`EXPLAIN ANALYZE`证明需要后，才针对具体JSON路径增加索引。

### 4.2 来源与身份写入流程

```text
读取并校验来源
→ 计算source_hash，复用或创建source_batch
→ 按external_id/规范化URL查找source_item
→ 无强身份时创建新的弱身份source_item，不按标题自动合并
→ 写入ranking_observation
→ 强身份work对象无匹配候选时创建work并自动关联
→ 弱身份或存在相似候选时只生成work_source_link建议
→ 元数据/语义匹配只写pending_review
```

上传素材：先计算SHA-256；命中已有 `content_asset` 时直接返回。未命中时创建素材，再按来源链接、用户选择或元数据候选关联`work`。任何不确定匹配都必须人工确认。

### 4.3 分析与决策事务

模型调用不得占用长数据库事务：

1. 创建`pending`的`analysis_run`并提交。
2. 原子更新为`running`；同作用域已有任务时返回冲突。
3. 在事务外读取共享来源/作品/素材，调用模型并完成Pydantic或JSON Schema校验。
4. 开启短事务写入结构化结果、候选和证据；完成跨表校验后，取消旧`is_current`并激活新任务。
5. 失败时回滚业务结果，在独立事务中标记任务失败；旧当前结果保持不变。
6. 心跳超时后必须确认进程已停止，再将任务标记失败并解除运行限制。

选题任务激活前必须验证：每个必需榜单覆盖排名1～10；信号与榜单观测属于同一来源批次；正式候选满足当前算法门槛并至少有一条正向证据；相似作品优先指向已确认的统一`work`。

### 4.4 现有接口映射

`GET /api/v1/topics/workspace`读取`analysis_type='topic_decision'`且`scope_key='topic-decision:workspace'`的当前成功任务：

| API字段 | 数据来源 |
|---|---|
| `ranking_boards` | `source_batch → ranking_observation → source_item` |
| `signal_summaries` | 当前`analysis_run → topic_signal`实时聚合 |
| `candidates` | 当前`analysis_run → topic_candidate`中的正式候选 |
| `selected_id` | `decision_status='selected'`的`candidate_key` |
| `calculation_version` | 当前`analysis_run.calculation_version` |
| `source_hash` | 当前任务关联的`source_batch.source_hash` |
| `generated_at` | 当前`analysis_run.completed_at` |
| `stale` | 最新来源Hash与当前任务来源批次Hash比较得出，不落库 |
| `is_demo` | 当前任务关联的`source_batch.is_demo` |
| 正反证据/相似作品 | `candidate_evidence`下钻到榜单、作品或素材 |

素材库列表由`work + content_asset + 当前material_parse分析任务`组装，不复制选题数据，也不需要读取`kb_decision`。页面状态映射为：无任务→`pending`、任务运行中→`parsing`、成功→`ready`、失败→`failed`。

## 五、迁移、协作与部署

### 5.1 数据域责任

代码仍可按产品模块组织，但数据库对象按数据域维护：

| 数据域 | 变更责任 |
|---|---|
| `kb_source` | 采集、来源身份、榜单事实；选题和素材负责人共同评审 |
| `kb_content` | 统一作品、身份匹配、素材文件；属于共享层，跨模块评审 |
| `kb_analysis` | 通用任务外壳和各类结构化分析；新增分析类型必须先确认Output Schema |
| `kb_decision` | 候选、评分、证据和人工决策；选题负责人主维护 |

业务模块不得直接引用对方内部代码。共享数据通过`backend/app/db/repositories/`中的小接口或明确Service边界访问；修改`kb_source / kb_content / kb_analysis`必须说明对两个模块的影响。

### 5.2 Migration顺序

SQLAlchemy Model必须声明完整Schema，外键使用完整限定名。首次迁移顺序：

```text
CREATE SCHEMA kb_source / kb_content / kb_analysis / kb_decision
→ source_batch + source_item + work
→ ranking_observation + work_source_link + content_asset
→ analysis_run
→ topic_signal + topic_candidate
→ candidate_evidence
→ CHECK / UNIQUE / INDEX / 权限
```

Alembic开启跨Schema比较并共享`alembic_version`；`public`不承载业务表。并行分支出现多个Head时新增merge migration，不改写已执行Migration。

### 5.3 服务器权限与发布

- Migration账号：创建和修改4个业务Schema、表、约束及索引，仅注入一次性迁移任务。
- 应用账号：4个Schema的`USAGE`及必要`SELECT/INSERT/UPDATE`，不授予DDL和业务硬删除权限。
- 正式部署增加`DATABASE_MIGRATION_URL`，API/Worker继续使用低权限`DATABASE_URL`。
- PostgreSQL与API/Worker分开部署；数据库仅内网访问，生产连接强制TLS并校验证书。
- 发布先以同一后端镜像执行一次`python -m alembic upgrade head`，成功后再更新API/Worker。
- 备份覆盖整个`knowledge_base`数据库；恢复演练验证4个Schema、外键、索引和`alembic_version`。

### 5.4 实现验收标准

1. 数据库不存在按前端模块命名的业务Schema；10张表全部归入4个数据域。
2. 同一平台ID、规范化URL和文件Hash可以确定性复用；标题或AI相似度不能自动合并作品。
3. 一个平台对象最多关联一个有效统一作品，错误建议可拒绝，重复作品可受控合并且不丢历史。
4. 同一来源批次可被多个分析版本复用；AI结果不覆盖原始榜单或素材数据。
5. 选题候选能下钻到榜单事实、统一作品或素材证据；素材库能复用统一作品和分析任务。
6. 相同幂等键、重复榜单排名、重复文件、非法分值和多目标分析任务均被数据库拒绝。
7. 新分析失败时不替换旧当前结果；多实例部署下同作用域最多一个运行任务。
8. AI输出必须先通过Pydantic/JSON Schema校验，再写入正式字段和原始JSONB。
9. 应用账号能够完成业务读写，但不能修改数据库结构。
10. Migration、约束和关键查询必须在真实PostgreSQL 17验证；SQLite不能替代多Schema、JSONB、部分唯一索引和跨Schema外键测试。

本文只定义Schema设计，不创建SQLAlchemy Model、Alembic Migration或生产表。
