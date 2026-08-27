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
methodology_reference:
  - 九门三层情绪：底层欲望、频道情绪、母题情绪
  - 九门Logline五要素：身份反差、当下危机、反套路动作、轨迹悬念、终极爽点
---

# AI漫剧知识库共享数据底座 Schema v1.0

实现状态（2026-08-26）：4 个数据域、11 张表已落为 `backend/app/db/models/` 中的 SQLAlchemy Model；首次建库入口为 `backend/alembic/versions/20260826_0001_create_shared_data_foundation.py`。

## 一、设计结论

### 1.1 数据库按数据类型划分

数据库不按“选题决策”“素材库”等前端功能划分，而按数据本身的性质划分为4个 PostgreSQL Schema：

```text
knowledge_base
├── kb_source      外部平台、采集批次和榜单记录
├── kb_content     统一作品和视频、剧本、小说等素材
├── kb_analysis    AI或规则分析任务及其结果
└── kb_decision    候选选题、判断依据和人工选择记录
```

两个模块共同使用这些数据：

| 产品模块 | 主要读取 | 主要写入 |
|---|---|---|
| 选题决策 | `kb_source + kb_content + kb_analysis + kb_decision` | 榜单分析、候选选题、证据和人工选择 |
| 素材库 | `kb_source + kb_content + kb_analysis` | 统一作品、素材文件和解析任务 |

同一部作品只在 `kb_content.work` 中保留一个系统身份。榜单里的平台作品、上传的视频、剧本和小说都关联到这个身份，避免两个模块重复保存同一作品。

### 1.2 第一版表集

第一版定义11张表：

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
kb_decision.selected_topic
```

现有10张表的数据对象和生命周期不同，继续保留。新增 `selected_topic`，专门记录编剧最终选中了哪个候选，作为后续人物、世界观和大纲设计的入口。

### 1.3 第一版不做

- 不建立名为 `topic_decision` 或 `material_library` 的 PostgreSQL Schema。
- 不把标题当作作品唯一标识，也不因标题相似就自动合并作品。
- 不建设平台、榜单、情绪和母题字典表；固定小枚举使用 `varchar + CHECK`。
- 不保存完整工作区 JSON；页面数据由当前分析任务及其关联记录组装。
- 不引入 pgvector、分区表、独立缓存、消息队列或数据库触发器。
- 不建设完整人物小传、世界观、反派体系和分集大纲表；这些属于编剧选定选题后的下一阶段。
- 不定义素材深度解析的全部结果表；第一版只固定作品、素材和通用分析任务边界。
- 不保存 API Key、数据库密码、模型密钥、大文件二进制或服务器本地绝对路径。

### 1.4 通用字段规则

| 规则 | 口径 |
|---|---|
| 主键 | 使用 `uuid`，由应用生成，不依赖PostgreSQL扩展 |
| 时间 | 使用 `timestamptz`；服务端统一使用UTC，前端按用户时区显示 |
| 命名 | Schema、表、字段、索引和约束统一使用 `snake_case` |
| 枚举 | 使用 `varchar + CHECK`，避免PostgreSQL ENUM带来的跨分支修改成本 |
| 分值 | 使用 `smallint`，统一限制在 `0～100` |
| 平台数值 | 使用 `numeric(20,4)`，不使用浮点数 |
| JSON | 原始响应、匹配依据和计算说明等易变结构使用 `jsonb` |
| 稳定字段 | 经常筛选、关联、排序和统计的数据使用正式列 |
| 文本 | 必填文本必须满足 `btrim(value) <> ''` |
| 删除 | 业务API不提供硬删除；外键默认 `ON DELETE RESTRICT` |
| 更新时间 | `updated_at`由应用维护，不使用数据库触发器 |

## 二、数据关系与选题边界

### 2.1 主要关系

```mermaid
erDiagram
    SOURCE_BATCH ||--o{ RANKING_OBSERVATION : contains
    SOURCE_ITEM ||--o{ RANKING_OBSERVATION : appears_as

    WORK ||--o{ WORK_SOURCE_LINK : has
    SOURCE_ITEM ||--o{ WORK_SOURCE_LINK : maps_to
    WORK ||--o{ CONTENT_ASSET : owns
    SOURCE_ITEM o|--o{ CONTENT_ASSET : provides

    SOURCE_BATCH o|--o{ ANALYSIS_RUN : analyzed_by
    WORK o|--o{ ANALYSIS_RUN : analyzed_by
    CONTENT_ASSET o|--o{ ANALYSIS_RUN : analyzed_by
    ANALYSIS_RUN ||--o{ TOPIC_SIGNAL : produces
    RANKING_OBSERVATION ||--o{ TOPIC_SIGNAL : labeled_as

    ANALYSIS_RUN ||--o{ TOPIC_CANDIDATE : generates
    TOPIC_CANDIDATE ||--o{ CANDIDATE_EVIDENCE : has
    RANKING_OBSERVATION o|--o{ CANDIDATE_EVIDENCE : supports
    WORK o|--o{ CANDIDATE_EVIDENCE : validates
    CONTENT_ASSET o|--o{ CANDIDATE_EVIDENCE : proves

    TOPIC_CANDIDATE ||--o{ SELECTED_TOPIC : selected_as
```

### 2.2 作品识别顺序

系统按以下顺序判断两个来源是否属于同一作品：

| 证据 | 处理方式 | `match_method` |
|---|---|---|
| 同平台公开ID一致 | 自动识别为同一平台对象 | `external_id` |
| 规范化URL一致 | 自动识别为同一平台对象 | `url` |
| 上传文件SHA-256一致 | 直接返回已有素材，不重复创建 | `file_hash` |
| 标题＋作者/出品方＋年份＋集数唯一匹配 | 生成待人工确认建议 | `metadata` |
| 标题、简介、人物和剧情语义相似 | 只生成候选，不自动合并 | `semantic` |
| 用户明确选择已有作品 | 人工确认关联 | `manual` |

只有标题相同、只有AI相似度较高或只有不稳定展示URL时，不得自动确认是同一作品。

匹配状态：

```text
auto_matched    平台ID、规范化URL或文件Hash能够确定
pending_review  系统认为可能相同，等待人工判断
confirmed       人工确认相同
rejected        人工确认不是同一作品
```

如果错误创建了两个 `work`，不直接删除。保留主作品，把重复作品标记为 `merged`，再把来源映射、素材和后续分析迁移到主作品。

### 2.3 共享数据流

```text
榜单导入
→ source_item识别平台对象
→ ranking_observation保存本次排名
→ work_source_link关联统一作品
→ topic_signal提取受众、情绪、母题和叙事标签
→ topic_candidate生成候选并计算判断指标
→ candidate_evidence关联正反证据和相似作品
→ selected_topic记录编剧最终选择
```

```text
素材上传
→ content_asset保存文件信息和对象存储位置
→ 根据链接、文件Hash或人工判断关联source_item/work
→ analysis_run记录解析过程
→ 解析结果以后可作为选题证据和创作参考
```

### 2.4 选题本体、判断依据和人工选择

选题必须分成三部分理解：

```text
选题本体
= 目标人群
× 底层欲望
× 情绪体验
× 时代母题
× 题材壳
× Logline五要素
× 差异化机制

系统判断依据
= 社会需求热度、内容市场热度、故事完整度、证据覆盖度、饱和度、未来窗口、正反证据

人工选择记录
= 选择了哪个候选、由谁选择、何时选择、为什么选择、是否撤回
```

`topic_candidate`保存“选题本体＋本次系统判断依据”，因为两者在同一次分析中生成并共同展示；字段上明确分组，不把热度或饱和度解释成选题内容。

`selected_topic`只保存人工选择记录并引用原候选。候选和证据不复制，因而编剧可以一直追溯“当时选了什么、依据是什么”。后续人物、世界观、反派体系和分集大纲应引用 `selected_topic.id`，但不在本版建表。

## 三、表结构

### 3.1 `kb_source.source_batch`

这张表记录“系统这一次导入了哪一批来源数据”。同一批数据可以用不同模型或算法重复分析，不需要重复导入。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 批次ID | `uuid` | 否 | 应用生成 | 主键 |
| `batch_type` | 批次类型 | `varchar(32)` | 否 | 无 | 第一版固定为 `ranking_snapshot` |
| `ingestion_method` | 导入方式 | `varchar(32)` | 否 | 无 | `csv / manual / adapter` |
| `source_hash` | 原始数据指纹 | `varchar(71)` | 否 | 无 | `sha256:`加64位小写十六进制；相同输入只保存一次 |
| `source_reference` | 原始数据位置 | `text` | 是 | `NULL` | 对象存储键、受控URI或外部批次ID；不保存服务器本地绝对路径 |
| `is_demo` | 是否演示数据 | `boolean` | 否 | `false` | 区分演示数据和真实数据 |
| `imported_by` | 导入人 | `varchar(100)` | 是 | `NULL` | 导入人的稳定标识 |
| `created_at` | 入库时间 | `timestamptz` | 否 | `now()` | 批次创建时间 |

唯一约束：`(batch_type, source_hash)`。

### 3.2 `kb_source.source_item`

这张表记录外部平台上的一个长期对象，例如一部红果作品、一个抖音热点或一名演员。对象标题可能变化，但平台身份不变。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 来源对象ID | `uuid` | 否 | 应用生成 | 主键 |
| `source_platform` | 来源平台 | `varchar(32)` | 否 | 无 | 当前为 `redfruit / douyin` |
| `item_type` | 对象类型 | `varchar(32)` | 否 | 无 | `work / hot_topic / actor` |
| `source_key` | 平台内稳定键 | `varchar(160)` | 否 | 无 | Adapter生成；没有可靠身份时创建新键，不按标题强行复用 |
| `identity_method` | 身份识别方式 | `varchar(24)` | 否 | 无 | `external_id / url / generated` |
| `external_id` | 平台公开ID | `varchar(160)` | 是 | `NULL` | 平台提供的稳定ID |
| `canonical_url` | 规范化链接 | `text` | 是 | `NULL` | 去掉跟踪参数后的链接 |
| `canonical_url_hash` | 链接指纹 | `char(64)` | 是 | `NULL` | 规范化链接的SHA-256，用于查重 |
| `display_title` | 当前标题 | `varchar(200)` | 否 | 无 | 当前展示标题，不作为唯一标识 |
| `summary` | 当前简介 | `varchar(1000)` | 是 | `NULL` | 当前来源摘要 |
| `metadata` | 平台扩展信息 | `jsonb` | 否 | `{}` | 平台特有且尚未固定的字段，必须为JSON对象 |
| `first_seen_at` | 首次发现时间 | `timestamptz` | 否 | 无 | 系统第一次看到该对象的时间 |
| `last_seen_at` | 最近发现时间 | `timestamptz` | 否 | 无 | 系统最近一次看到该对象的时间 |
| `created_at` | 创建时间 | `timestamptz` | 否 | `now()` | 数据库记录创建时间 |
| `updated_at` | 更新时间 | `timestamptz` | 否 | `now()` | 当前标题、简介等信息的更新时间 |

唯一约束：

- `(source_platform, source_key)`全表唯一。
- `(source_platform, item_type, external_id)`在`external_id IS NOT NULL`时唯一。
- `(source_platform, canonical_url_hash)`在URL指纹非空时唯一。
- 使用`external_id`识别时，`external_id`必须有值；使用URL识别时，规范化链接和链接指纹必须同时有值。

### 3.3 `kb_source.ranking_observation`

这张表记录某个来源对象在某次采集时位于哪个榜单、第几名、当时指标是多少。每次采集都新增记录，不覆盖历史排名。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 榜单记录ID | `uuid` | 否 | 应用生成 | 主键 |
| `source_batch_id` | 来源批次ID | `uuid` | 否 | 无 | 外键→`kb_source.source_batch.id` |
| `source_item_id` | 来源对象ID | `uuid` | 否 | 无 | 外键→`kb_source.source_item.id` |
| `record_key` | 接口记录编号 | `varchar(80)` | 否 | 无 | 对应接口`record_id`，同批次唯一 |
| `board_type` | 榜单类型 | `varchar(64)` | 否 | 无 | 当前9类榜单 |
| `rank` | 榜单名次 | `smallint` | 否 | 无 | `1～10` |
| `observed_title` | 当时标题 | `varchar(200)` | 否 | 无 | 保存采集当时看到的标题，后续标题变化不影响历史 |
| `observed_summary` | 当时简介 | `varchar(500)` | 否 | 无 | 保存采集当时看到的摘要 |
| `metric_name` | 指标名称 | `varchar(80)` | 否 | 无 | 如 `play_count / score / hot_value` |
| `metric_value` | 指标数值 | `numeric(20,4)` | 是 | `NULL` | 可计算数值；平台未提供时为空 |
| `metric_display` | 指标展示文本 | `varchar(120)` | 否 | 无 | 页面按平台原文展示的内容 |
| `observed_url` | 当时公开链接 | `text` | 是 | `NULL` | 当时真实可用的链接；没有时为空 |
| `collected_at` | 采集时间 | `timestamptz` | 否 | 无 | 数据实际采集时间，必须带时区 |
| `raw_payload` | 原始条目 | `jsonb` | 否 | `{}` | 平台返回的原始条目对象 |
| `created_at` | 入库时间 | `timestamptz` | 否 | `now()` | 数据库写入时间 |

唯一约束：`(source_batch_id, record_key)`、`(source_batch_id, board_type, rank)`、`(source_batch_id, board_type, source_item_id)`。

红果演员榜只能关联演员对象；其他榜单不得关联演员对象；平台必须与榜单前缀一致。这些规则由Service在整个批次提交前统一校验。

### 3.4 `kb_content.work`

这张表代表系统认定的“一部作品”。同一作品在不同平台的链接和不同格式的素材，都归到这条记录下面。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 作品ID | `uuid` | 否 | 应用生成 | 主键 |
| `canonical_title` | 标准标题 | `varchar(200)` | 否 | 无 | 人工确认或系统采用的标题，不唯一 |
| `normalized_title` | 检索标题 | `varchar(200)` | 否 | 无 | 去除书名号、空白和常见营销后缀后的标题，不唯一 |
| `work_type` | 作品类型 | `varchar(32)` | 否 | `unknown` | `micro_drama / drama / film / novel / other / unknown` |
| `summary` | 作品简介 | `text` | 是 | `NULL` | 统一后的作品简介 |
| `release_year` | 发行年份 | `smallint` | 是 | `NULL` | 合理区间 `1900～2100` |
| `episode_count` | 集数 | `integer` | 是 | `NULL` | 有值时必须大于0 |
| `creator_name` | 创作者 | `varchar(200)` | 是 | `NULL` | 作者、编剧或主要创作者 |
| `producer_name` | 出品方 | `varchar(200)` | 是 | `NULL` | 出品方或制作方 |
| `status` | 作品状态 | `varchar(16)` | 否 | `active` | `active / merged` |
| `merged_into_work_id` | 合并到的作品ID | `uuid` | 是 | `NULL` | 自外键→`kb_content.work.id` |
| `metadata` | 作品扩展信息 | `jsonb` | 否 | `{}` | 尚未固定的作品信息，必须为JSON对象 |
| `created_at` | 创建时间 | `timestamptz` | 否 | `now()` | 记录创建时间 |
| `updated_at` | 更新时间 | `timestamptz` | 否 | `now()` | 作品信息更新时间 |

`active`作品的`merged_into_work_id`必须为空；`merged`作品必须指向另一个`active`作品，且不能指向自己。标题不建立唯一约束。

### 3.5 `kb_content.work_source_link`

这张表记录“平台上的这个对象是不是系统里的这部作品”。系统可以先提出匹配建议，再由人工确认或否决，并保留判断过程。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 匹配记录ID | `uuid` | 否 | 应用生成 | 主键 |
| `work_id` | 作品ID | `uuid` | 否 | 无 | 外键→`kb_content.work.id` |
| `source_item_id` | 来源对象ID | `uuid` | 否 | 无 | 外键→`kb_source.source_item.id` |
| `match_status` | 匹配状态 | `varchar(24)` | 否 | 无 | `auto_matched / pending_review / confirmed / rejected` |
| `match_method` | 匹配方式 | `varchar(24)` | 否 | 无 | `external_id / url / file_hash / metadata / semantic / manual` |
| `confidence_score` | 匹配置信分 | `smallint` | 是 | `NULL` | `0～100`；只用于辅助排序，不能替代证据或人工判断 |
| `match_evidence` | 匹配依据 | `jsonb` | 否 | `{}` | 参与匹配的字段、差异和理由 |
| `decided_by` | 确认人 | `varchar(100)` | 是 | `NULL` | 人工确认或否决人的稳定标识 |
| `decided_at` | 确认时间 | `timestamptz` | 是 | `NULL` | 人工确认或否决时间 |
| `created_at` | 建议时间 | `timestamptz` | 否 | `now()` | 匹配建议创建时间 |
| `updated_at` | 更新时间 | `timestamptz` | 否 | `now()` | 匹配状态更新时间 |

同一来源对象最多只能有一个已自动确认或人工确认的作品关系。`metadata / semantic`首次只能进入`pending_review`；`confirmed / rejected`必须填写确认时间。

### 3.6 `kb_content.content_asset`

这张表记录上传的视频、剧本、小说等文件属于哪个作品、文件放在哪里。PostgreSQL只保存文件信息，大文件本身放在对象存储中。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 素材ID | `uuid` | 否 | 应用生成 | 主键 |
| `work_id` | 作品ID | `uuid` | 是 | `NULL` | 外键→`kb_content.work.id`；尚未识别作品时允许为空 |
| `source_item_id` | 来源对象ID | `uuid` | 是 | `NULL` | 外键→`kb_source.source_item.id`；有明确平台来源时填写 |
| `asset_type` | 素材类型 | `varchar(24)` | 否 | 无 | `video / script / novel / other` |
| `display_name` | 显示名称 | `varchar(240)` | 否 | 无 | 素材列表中展示的名称 |
| `original_filename` | 原始文件名 | `varchar(500)` | 是 | `NULL` | 用户上传时的文件名，不作为身份依据 |
| `object_key` | 对象存储位置 | `text` | 否 | 无 | 对象存储键，不保存公开永久URL |
| `mime_type` | 文件类型 | `varchar(160)` | 否 | 无 | MIME类型 |
| `size_bytes` | 文件大小 | `bigint` | 否 | 无 | 字节数，必须大于0 |
| `sha256` | 文件指纹 | `char(64)` | 否 | 无 | 文件内容Hash，全表唯一 |
| `source_url` | 外部来源链接 | `text` | 是 | `NULL` | 文件或素材的原始外部链接 |
| `metadata` | 素材扩展信息 | `jsonb` | 否 | `{}` | 时长、页数、分辨率等信息 |
| `created_by` | 上传人 | `varchar(100)` | 是 | `NULL` | 上传人的稳定标识 |
| `created_at` | 上传时间 | `timestamptz` | 否 | `now()` | 素材记录创建时间 |
| `updated_at` | 更新时间 | `timestamptz` | 否 | `now()` | 作品归属等信息的更新时间 |

相同SHA-256不得重复创建。若来源对象已经确认归属某部作品，素材的`work_id`必须与该作品一致。解析状态从当前`material_parse`任务中读取，不在素材表重复保存。

### 3.7 `kb_analysis.analysis_run`

这张表记录一次AI或规则处理任务：处理什么数据、使用哪个版本、是否成功、失败原因是什么。耗时任务可以据此重试和排查。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 分析任务ID | `uuid` | 否 | 应用生成 | 主键 |
| `analysis_type` | 分析类型 | `varchar(32)` | 否 | 无 | `topic_decision / material_parse / work_analysis` |
| `scope_key` | 任务作用范围 | `varchar(200)` | 否 | 无 | 如 `topic-decision:workspace` 或 `asset:<uuid>:parse` |
| `idempotency_key` | 幂等键 | `varchar(128)` | 否 | 无 | 防止同一请求重复创建任务，全表唯一 |
| `source_batch_id` | 来源批次ID | `uuid` | 是 | `NULL` | 外键→`kb_source.source_batch.id` |
| `work_id` | 作品ID | `uuid` | 是 | `NULL` | 外键→`kb_content.work.id` |
| `content_asset_id` | 素材ID | `uuid` | 是 | `NULL` | 外键→`kb_content.content_asset.id` |
| `status` | 任务状态 | `varchar(16)` | 否 | `pending` | `pending / running / succeeded / failed` |
| `calculation_version` | 计算规则版本 | `varchar(50)` | 是 | `NULL` | 选题任务当前为 `topic-mvp-v1` |
| `model_provider` | 模型服务商 | `varchar(50)` | 是 | `NULL` | 不保存密钥 |
| `model_name` | 模型名称 | `varchar(120)` | 是 | `NULL` | 本次实际使用的模型 |
| `prompt_version` | Prompt版本 | `varchar(50)` | 否 | 无 | 本次使用的Prompt集合版本 |
| `output_schema_version` | 输出契约版本 | `varchar(50)` | 否 | 无 | 本次使用的Output Schema版本 |
| `is_current` | 是否当前结果 | `boolean` | 否 | `false` | 是否为相同类型和作用范围下的当前成功结果 |
| `requested_by` | 发起人 | `varchar(100)` | 是 | `NULL` | 发起人的稳定标识 |
| `error_code` | 错误码 | `varchar(80)` | 是 | `NULL` | 脱敏错误码 |
| `error_message` | 错误摘要 | `varchar(2000)` | 是 | `NULL` | 脱敏错误说明 |
| `created_at` | 创建时间 | `timestamptz` | 否 | `now()` | 任务请求时间 |
| `started_at` | 开始时间 | `timestamptz` | 是 | `NULL` | 实际开始处理时间 |
| `heartbeat_at` | 心跳时间 | `timestamptz` | 是 | `NULL` | 运行中任务最近一次心跳 |
| `completed_at` | 完成时间 | `timestamptz` | 是 | `NULL` | 成功或失败的结束时间 |
| `activated_at` | 激活时间 | `timestamptz` | 是 | `NULL` | 成为当前结果的时间 |
| `updated_at` | 更新时间 | `timestamptz` | 否 | `now()` | 任务状态更新时间 |

一次任务只能有一个主目标：`source_batch_id / work_id / content_asset_id`三者必须且只能填写一个。选题分析必须以来源批次为目标；素材解析必须以素材为目标；作品分析必须以作品为目标。

同一`analysis_type + scope_key`最多只能有一个运行中任务和一个当前成功任务。只有成功任务可以成为当前结果。

### 3.8 `kb_analysis.topic_signal`

这张表记录AI从每一条榜单数据中提取出的目标人群、情绪、母题、冲突和叙事机制。人工可以确认、修改或否决标签，但原始AI输出始终保留。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 选题信号ID | `uuid` | 否 | 应用生成 | 主键 |
| `analysis_run_id` | 分析任务ID | `uuid` | 否 | 无 | 外键→`kb_analysis.analysis_run.id` |
| `ranking_observation_id` | 榜单记录ID | `uuid` | 否 | 无 | 外键→`kb_source.ranking_observation.id` |
| `audience` | 目标人群 | `varchar(120)` | 否 | 无 | 该榜单内容主要触达的人群 |
| `primary_emotion` | 主频道情绪 | `varchar(16)` | 否 | 无 | `仇恨/爽感/怜悯/好奇/虐恋/甜宠/共情` |
| `secondary_emotion` | 次频道情绪 | `varchar(16)` | 是 | `NULL` | 最多一个，且不能与主情绪相同 |
| `mother_theme` | 时代母题 | `varchar(80)` | 否 | 无 | 该内容对应的母题标签 |
| `mother_theme_status` | 母题状态 | `varchar(16)` | 否 | 无 | `formal / candidate` |
| `core_conflict` | 核心冲突 | `varchar(240)` | 否 | 无 | 榜单内容中最主要的对立关系 |
| `narrative_mechanism` | 叙事机制 | `varchar(160)` | 否 | 无 | 如隐藏身份、重生改命、契约关系 |
| `reasoning` | 标签依据 | `varchar(500)` | 否 | 无 | AI为什么给出这些标签 |
| `review_status` | 审核状态 | `varchar(16)` | 否 | `pending` | `pending / confirmed / edited / rejected` |
| `reviewed_by` | 审核人 | `varchar(100)` | 是 | `NULL` | 审核人的稳定标识 |
| `reviewed_at` | 审核时间 | `timestamptz` | 是 | `NULL` | 人工确认、修改或否决时间 |
| `raw_output` | AI原始输出 | `jsonb` | 否 | 无 | 首次通过契约校验的完整输出，之后不覆盖 |
| `created_at` | 创建时间 | `timestamptz` | 否 | `now()` | 信号创建时间 |
| `updated_at` | 更新时间 | `timestamptz` | 否 | `now()` | 标签或审核状态更新时间 |

唯一约束：`(analysis_run_id, ranking_observation_id)`。榜单记录必须属于分析任务的来源批次。

`pending`时审核时间为空；`confirmed / edited / rejected`时审核时间必须有值。MVP中一条信号只对应当前榜单记录，接口中的`evidence_record_ids`由该记录直接生成。

### 3.9 `kb_decision.topic_candidate`

这张表记录系统生成的一个候选选题。前半部分是“这个选题讲什么”，后半部分是“系统为什么认为它值得或不值得选择”。编剧是否最终采用，不在本表记录。

#### 3.9.1 选题本体字段

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 候选选题ID | `uuid` | 否 | 应用生成 | 主键 |
| `analysis_run_id` | 分析任务ID | `uuid` | 否 | 无 | 外键→`kb_analysis.analysis_run.id` |
| `candidate_key` | 接口候选编号 | `varchar(80)` | 否 | 无 | 格式 `topic-[a-z0-9-]+` |
| `title` | 候选标题 | `varchar(120)` | 否 | 无 | 页面展示用的短标题 |
| `audience` | 目标人群 | `varchar(120)` | 否 | 无 | 该选题主要写给谁看 |
| `base_desires` | 底层欲望 | `jsonb` | 否 | 无 | 1～4个有顺序的欲望短语，主欲望排第一，必须为JSON数组 |
| `primary_emotion` | 主频道情绪 | `varchar(16)` | 否 | 无 | 主导项目调性的标准情绪标签 |
| `secondary_emotion` | 次频道情绪 | `varchar(16)` | 是 | `NULL` | 最多一个，且不能与主情绪相同 |
| `emotion_experience` | 具体情绪体验 | `varchar(200)` | 否 | 无 | 比标准标签更具体的体验，如“压抑后的反击爽感” |
| `mother_theme` | 时代母题 | `varchar(80)` | 否 | 无 | 该选题承载的主要时代议题 |
| `genre_shell` | 题材壳 | `varchar(120)` | 否 | 无 | 承载情绪内核的故事类型，如都市职场、重生商战 |
| `narrative_mechanism` | 叙事机制 | `varchar(160)` | 否 | 无 | 用于展开故事和判断相似作品的机制 |
| `protagonist_identity` | 主角身份反差 | `varchar(200)` | 否 | 无 | Logline要素1，如“被否定的全职妈妈→竞争公司骨干” |
| `current_conflict` | 当下危机 | `varchar(240)` | 否 | 无 | Logline要素2，故事开始时正在发生的具体冲突 |
| `counter_action` | 反套路动作 | `varchar(240)` | 否 | 无 | Logline要素3，主角打破观众预判的行动 |
| `long_track` | 轨迹悬念 | `varchar(240)` | 否 | 无 | Logline要素4，观众后续持续追看的主线 |
| `ultimate_payoff` | 终极爽点暗示 | `varchar(240)` | 否 | 无 | Logline要素5，最终期待看到的具体场面 |
| `logline` | 一句话故事 | `varchar(500)` | 否 | 无 | 用五要素组合出的完整Logline |
| `differentiation_mechanism` | 差异化机制 | `varchar(300)` | 否 | 无 | 与同类作品相比，人物切口、关系或行动机制有什么不同 |

#### 3.9.2 系统判断依据字段

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `social_heat` | 社会需求热度 | `smallint` | 否 | 无 | `0～100`，由抖音榜单计算 |
| `content_heat` | 内容市场热度 | `smallint` | 否 | 无 | `0～100`，由红果榜单计算 |
| `story_completeness` | 故事完整度 | `smallint` | 否 | 无 | `0～100`，按MVP规则计算 |
| `evidence_coverage` | 证据覆盖度 | `smallint` | 否 | 无 | `0～100`，衡量正向、反向和链接证据是否齐全 |
| `saturation_score` | 市场饱和度分值 | `smallint` | 否 | 无 | `0～100` |
| `saturation_level` | 市场饱和度等级 | `varchar(16)` | 否 | 无 | `low / medium / high` |
| `priority_score` | 推荐优先级 | `smallint` | 否 | 无 | `0～100`，不得解释为成功率 |
| `future_window` | 未来行动窗口 | `varchar(24)` | 否 | 无 | `insufficient / weeks_4_8 / weeks_2_4 / weeks_0_2` |
| `future_window_reasoning` | 未来窗口依据 | `varchar(500)` | 否 | 无 | 说明结论来自历史排名还是当前榜单结构推理 |
| `counter_evidence_status` | 反证检索状态 | `varchar(16)` | 否 | 无 | `found / not_found / insufficient` |
| `eligibility_status` | 是否达到正式候选门槛 | `varchar(16)` | 否 | 无 | `eligible / ineligible` |
| `eligibility_reasons` | 门槛判断原因 | `jsonb` | 否 | `[]` | 机器可读的通过或淘汰原因数组 |
| `metric_explanations` | 指标计算说明 | `jsonb` | 否 | `[]` | 指标值、公式、理由和证据记录编号 |
| `candidate_status` | 候选处理状态 | `varchar(16)` | 否 | `generated` | `generated / shortlisted / rejected`；最终选择由`selected_topic`记录 |
| `review_note` | 候选处理说明 | `varchar(1000)` | 是 | `NULL` | 人工进入备选或否决时的说明 |
| `reviewed_by` | 候选处理人 | `varchar(100)` | 是 | `NULL` | 操作人的稳定标识 |
| `reviewed_at` | 候选处理时间 | `timestamptz` | 是 | `NULL` | 进入备选或否决的时间 |
| `raw_output` | 候选原始输出 | `jsonb` | 否 | `{}` | 通过输出契约校验的完整原始结果 |
| `created_at` | 创建时间 | `timestamptz` | 否 | `now()` | 候选生成时间 |
| `updated_at` | 更新时间 | `timestamptz` | 否 | `now()` | 候选处理状态更新时间 |

唯一约束：`(analysis_run_id, candidate_key)`。所有分值限制在`0～100`；次情绪不能与主情绪相同；`base_desires`必须是包含1～4个非空字符串的JSON数组。

`saturation_score`为`0～34 / 35～64 / 65～100`时，等级分别为`low / medium / high`。`ineligible`候选不能进入`shortlisted`或`selected_topic`。

候选本体和系统判断依据在分析任务成功后不覆盖；算法或模型重新运行时创建新的`analysis_run`和候选记录。人工只更新候选处理状态和说明。

### 3.10 `kb_decision.candidate_evidence`

这张表把候选选题和证据连起来。用户可以从候选下钻到具体榜单、相似作品、视频时间码或剧本文本位置。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 证据关联ID | `uuid` | 否 | 应用生成 | 主键 |
| `candidate_id` | 候选选题ID | `uuid` | 否 | 无 | 外键→`kb_decision.topic_candidate.id` |
| `evidence_type` | 证据类型 | `varchar(20)` | 否 | 无 | `positive / negative / similar_work` |
| `ranking_observation_id` | 榜单记录ID | `uuid` | 是 | `NULL` | 外键→`kb_source.ranking_observation.id` |
| `work_id` | 作品ID | `uuid` | 是 | `NULL` | 外键→`kb_content.work.id` |
| `content_asset_id` | 素材ID | `uuid` | 是 | `NULL` | 外键→`kb_content.content_asset.id` |
| `locator` | 证据位置 | `jsonb` | 否 | `{}` | 时间码、集数、章节或段落位置 |
| `note` | 证据说明 | `varchar(500)` | 是 | `NULL` | 该证据为什么支持、反驳或构成相似作品 |
| `sort_order` | 展示顺序 | `smallint` | 否 | `0` | 必须大于等于0 |
| `created_at` | 创建时间 | `timestamptz` | 否 | `now()` | 证据关联创建时间 |

`ranking_observation_id / work_id / content_asset_id`三者必须且只能填写一个。针对三种目标分别建立部分唯一索引，避免同一候选重复关联同一证据。

### 3.11 `kb_decision.selected_topic`

这张表记录编剧最终选择了哪个候选。它不是重新复制一份选题，而是给已选选题一个稳定ID，供下一阶段的人物、世界观和大纲引用。

| 字段 | 中文名 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---|---:|---|---|
| `id` | 已选选题ID | `uuid` | 否 | 应用生成 | 主键；后续创作阶段引用此ID |
| `candidate_id` | 来源候选ID | `uuid` | 否 | 无 | 外键→`kb_decision.topic_candidate.id` |
| `selection_status` | 选择状态 | `varchar(16)` | 否 | `active` | `active / cancelled` |
| `selected_by` | 选择人 | `varchar(100)` | 否 | 无 | 编剧或决策人的稳定标识 |
| `selected_at` | 选择时间 | `timestamptz` | 否 | `now()` | 做出选择的时间 |
| `selection_note` | 选择说明 | `varchar(1000)` | 是 | `NULL` | 人工选择该选题的原因 |
| `cancelled_by` | 撤回人 | `varchar(100)` | 是 | `NULL` | 撤回选择的人员标识 |
| `cancelled_at` | 撤回时间 | `timestamptz` | 是 | `NULL` | 撤回选择的时间 |
| `cancellation_note` | 撤回说明 | `varchar(1000)` | 是 | `NULL` | 撤回原因 |
| `updated_at` | 更新时间 | `timestamptz` | 否 | `now()` | 状态最后更新时间 |

同一候选最多只能有一条`active`选择记录。`active`时撤回字段必须为空；`cancelled`时必须填写撤回人和撤回时间。

只有`eligibility_status='eligible'`的候选可以被选择。同一分析任务最多只能有一个`active`已选选题，该跨表规则由Service在事务中校验。撤回后重新选择时新增一条记录，不覆盖旧记录。

## 四、关键约束与业务流程

### 4.1 关键索引

第一版只建立支撑身份识别、历史查询和页面读取的索引：

| 表 | 索引或唯一约束 | 用途 |
|---|---|---|
| `source_batch` | UNIQUE `(batch_type, source_hash)` | 相同原始批次不重复保存 |
| `source_item` | UNIQUE `(source_platform, source_key)` | 确认平台内稳定身份 |
| `source_item` | 部分UNIQUE `(source_platform, item_type, external_id)` | 按平台公开ID查重 |
| `source_item` | 部分UNIQUE `(source_platform, canonical_url_hash)` | 按规范化链接查重 |
| `ranking_observation` | UNIQUE `(source_batch_id, board_type, rank)` | 防止同批次同榜单出现重复名次 |
| `ranking_observation` | INDEX `(source_item_id, collected_at DESC)` | 查询对象的历史排名 |
| `work` | INDEX `(normalized_title)` | 查找可能相同的作品，不作为唯一约束 |
| `work_source_link` | 部分UNIQUE `(work_id, source_item_id)` WHERE状态未否决 | 同一匹配对只有一个当前记录 |
| `work_source_link` | 部分UNIQUE `(source_item_id)` WHERE状态已确认 | 一个平台对象只能确认到一部作品 |
| `content_asset` | UNIQUE `(sha256)` | 文件查重 |
| `analysis_run` | UNIQUE `(idempotency_key)` | 防止重复任务 |
| `analysis_run` | 部分UNIQUE `(analysis_type, scope_key)` WHERE `status='running'` | 同一范围只运行一个任务 |
| `analysis_run` | 部分UNIQUE `(analysis_type, scope_key)` WHERE `is_current` | 同一范围只有一个当前结果 |
| `topic_signal` | UNIQUE `(analysis_run_id, ranking_observation_id)` | 同一次任务不重复标注同一榜单记录 |
| `topic_candidate` | INDEX `(analysis_run_id, eligibility_status, priority_score DESC)` | 候选筛选和排序 |
| `candidate_evidence` | 针对三种证据目标分别建立部分UNIQUE | 防止候选重复引用同一证据 |
| `selected_topic` | 部分UNIQUE `(candidate_id)` WHERE `selection_status='active'` | 同一候选同时只能有一条有效选择 |
| `selected_topic` | INDEX `(selection_status, selected_at DESC)` | 查询当前和历史已选选题 |

JSONB第一版不建立通用GIN索引。只有真实查询和`EXPLAIN ANALYZE`证明需要后，才针对具体JSON路径增加索引。

### 4.2 来源和作品写入流程

```text
读取并校验来源
→ 计算source_hash，复用或创建source_batch
→ 按external_id或规范化URL查找source_item
→ 无强身份时创建新的source_item，不按标题自动合并
→ 写入ranking_observation
→ 强身份作品可自动建立work_source_link
→ 元数据或语义相似只能建立pending_review建议
→ 人工确认后再关联统一work
```

上传素材时先计算SHA-256；命中已有 `content_asset` 时直接返回。未命中时创建素材，再按来源链接、用户选择或元数据候选关联`work`。任何不确定匹配都必须人工确认。

### 4.3 分析、候选和人工选择流程

模型调用不得占用长数据库事务：

1. 创建`pending`的`analysis_run`并提交。
2. 原子更新为`running`；同一作用范围已有任务时返回冲突。
3. 在事务外读取来源、作品和素材，调用模型并通过Pydantic或JSON Schema校验。
4. 开启短事务写入`topic_signal / topic_candidate / candidate_evidence`，完成校验后激活新任务。
5. 失败时回滚业务结果，在独立事务中把任务标记为失败，旧当前结果继续可用。

选题任务激活前必须验证：每个必需榜单覆盖排名1～10；信号与榜单记录属于同一来源批次；正式候选达到当前算法门槛并至少有一条正向证据；相似作品优先指向已确认的统一`work`。

编剧选择候选时，在一个短事务中创建`selected_topic`。候选内容、指标和证据不复制，也不修改；页面通过`selected_topic → topic_candidate → candidate_evidence`还原完整的“选题本体＋判断依据＋人工选择记录”。

### 4.4 接口数据映射

`GET /api/v1/topics/workspace`读取当前成功的选题分析任务：

| API字段 | 数据来源 |
|---|---|
| `ranking_boards` | `source_batch → ranking_observation → source_item` |
| `signal_summaries` | 当前`analysis_run → topic_signal`实时聚合 |
| `candidates` | 当前`analysis_run → topic_candidate`中的正式候选 |
| `selected_id` | 当前任务候选关联的`active selected_topic`对应的`candidate_key` |
| `calculation_version` | 当前`analysis_run.calculation_version` |
| `source_hash` | 当前任务关联的`source_batch.source_hash` |
| `generated_at` | 当前`analysis_run.completed_at` |
| `stale` | 最新来源Hash与当前任务来源Hash比较得出，不落库 |
| `is_demo` | 当前任务关联的`source_batch.is_demo` |
| 正反证据和相似作品 | `candidate_evidence`下钻到榜单、作品或素材 |

已选选题列表从`selected_topic → topic_candidate`读取；详情继续关联`candidate_evidence`。下一阶段创作数据以后统一引用`selected_topic.id`。

素材库列表由`work + content_asset + 当前material_parse任务`组装，不复制选题数据，也不需要读取`kb_decision`。

## 五、迁移、协作与服务器部署

### 5.1 数据域责任

代码仍可按产品模块组织，但数据库对象按数据域维护：

| 数据域 | 负责的数据 | 变更要求 |
|---|---|---|
| `kb_source` | 采集批次、平台对象、榜单事实 | 选题和素材负责人共同评审 |
| `kb_content` | 统一作品、作品匹配、素材文件 | 两个模块共享，跨模块评审 |
| `kb_analysis` | 分析任务和结构化AI结果 | 新增分析类型前先确定输出契约 |
| `kb_decision` | 候选、判断依据、证据和人工选择 | 选题负责人主维护 |

业务模块不得直接引用对方内部代码。共享数据通过`backend/app/db/repositories/`中的小接口或明确Service边界访问。修改`kb_source / kb_content / kb_analysis`时，必须说明对两个模块的影响。

### 5.2 Migration顺序

进入建库实现前，先同步选题输出契约：为候选契约补充底层欲望、具体情绪体验、题材壳、Logline五要素和差异化机制，并新增已选选题契约。契约确认后再编写SQLAlchemy Model和Alembic Migration。

SQLAlchemy Model必须声明完整Schema，外键使用完整限定名。首次迁移顺序：

```text
CREATE SCHEMA kb_source / kb_content / kb_analysis / kb_decision
→ source_batch + source_item + work
→ ranking_observation + work_source_link + content_asset
→ analysis_run
→ topic_signal + topic_candidate
→ candidate_evidence + selected_topic
→ CHECK / UNIQUE / INDEX / 权限
```

Alembic开启跨Schema比较并共享`alembic_version`；`public`不放业务表。并行分支出现多个Head时新增merge migration，不改写已经执行的Migration。

### 5.3 服务器账号与发布

- Migration账号：只能用于创建和修改4个业务Schema、表、约束和索引，作为一次性迁移任务注入。
- 应用账号：拥有4个Schema的`USAGE`和必要的`SELECT / INSERT / UPDATE`，不授予DDL和业务硬删除权限。
- 正式部署使用`DATABASE_MIGRATION_URL`执行迁移；API和Worker使用低权限`DATABASE_URL`。
- PostgreSQL与API/Worker分开部署；数据库只允许内网访问，生产连接强制TLS并校验证书。
- 发布时先用同一后端镜像执行`python -m alembic upgrade head`，成功后再更新API和Worker。
- 备份覆盖整个`knowledge_base`数据库；恢复演练必须验证4个Schema、外键、索引和`alembic_version`。

### 5.4 实现验收标准

1. 数据库不存在按前端模块命名的业务Schema；11张表全部归入4个数据域。
2. 同一平台ID、规范化URL和文件Hash可以确定性复用；标题或AI相似度不能自动合并作品。
3. 一个平台对象最多关联一个有效统一作品；错误建议可拒绝，重复作品可受控合并且不丢历史。
4. 同一来源批次可以被多个分析版本复用；AI结果不能覆盖原始榜单或素材数据。
5. 候选选题明确区分选题本体和系统判断依据，并包含底层欲望、具体情绪体验、题材壳、Logline五要素和差异化机制。
6. 候选可以下钻到榜单、统一作品或素材证据；热度、饱和度、未来窗口和正反证据不得被解释为选题内容。
7. 编剧的最终选择单独记录在`selected_topic`；撤回选择不删除历史，下一阶段引用`selected_topic.id`。
8. 相同幂等键、重复榜单排名、重复文件、非法分值和多目标分析任务均被数据库拒绝。
9. 新分析失败时不能替换旧当前结果；多实例部署下同一作用范围最多运行一个任务。
10. AI输出必须先通过Pydantic或JSON Schema校验，再写入正式字段和原始JSONB。
11. 应用账号可以完成业务读写，但不能修改数据库结构。
12. Migration、约束和关键查询必须在真实PostgreSQL 17验证；SQLite不能替代多Schema、JSONB、部分唯一索引和跨Schema外键测试。

本文是Schema设计基线；对应SQLAlchemy Model和首次Alembic Migration已在仓库中实现，但生产表仍只能通过受控Migration创建，不能手工改表。
