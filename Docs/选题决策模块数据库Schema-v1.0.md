---
document_type: database_schema_design
project: AI漫剧知识库
module: topic_decision
version: "1.0"
status: draft_for_review
updated_at: 2026-08-26
database: PostgreSQL 17
postgres_schema: topic_decision
source_documents:
  - README.md
  - CONTRIBUTING.md
  - Docs/AI漫剧知识库-整体架构与研发方案-v1.1.md
  - Docs/选题决策模块开发文档.md
  - Docs/选题推荐算法V1.md
  - contracts/json-schema/topic-decision/
  - backend/app/modules/topic_decision/
---

# 选题决策模块数据库 Schema v1.0

## 一、设计结论与边界

### 1.1 结论

第一版使用一个 PostgreSQL 数据库、一个独立业务 Schema `topic_decision`、5 张业务表：

```text
topic_decision.analysis_run
topic_decision.ranking_item
topic_decision.signal_analysis
topic_decision.topic_candidate
topic_decision.candidate_evidence
```

这 5 张表支撑当前最小闭环：

```text
创建分析批次
→ 保存原始榜单
→ 保存经Schema校验的AI标注
→ 保存候选选题和规则分数
→ 建立候选到原始榜单的证据关系
→ 激活最新成功批次
→ 人工筛选候选
```

每次“重新分析”生成新的 `analysis_run`，不覆盖旧批次。当前工作区读取唯一的活动成功批次；新批次失败时继续提供上一批可用结果。

### 1.2 模块边界

同一个 PostgreSQL 数据库按业务域划分命名空间：

```text
knowledge_base
├── topic_decision      选题决策模块，本文件定义
├── material_library    素材库模块，由素材库负责人定义
└── app_shared          真正跨模块的公共数据，按需建设
```

本模块的 SQLAlchemy Model、Migration、外键和查询必须使用完整限定名。第一版不建立指向 `material_library` 的跨域外键；未来“候选选题转入素材库”形成稳定契约后，再新增映射表或受控跨域关系。

### 1.3 第一版不做

- 不建设平台、榜单类型、情绪、母题等字典表；固定小枚举使用 `varchar + CHECK`。
- 不持久化完整工作区 JSON；工作区由活动批次实时组装。
- 不持久化 `signal_summaries`；它由榜单记录和信号分析按算法版本计算。
- 不引入 pgvector、分区表、独立缓存、消息队列或数据库触发器。
- 不保存 API Key、数据库密码、模型密钥或服务器本地绝对路径。
- 不创建素材库、用户中心、权限中心或审计中心的表。

### 1.4 通用字段规则

| 规则 | 口径 |
|---|---|
| 主键 | `uuid`，由应用生成，不依赖 PostgreSQL 扩展 |
| 时间 | `timestamptz`，写入和服务端计算统一使用 UTC，前端按用户时区显示 |
| 命名 | Schema、表、字段、索引和约束统一使用 `snake_case` |
| 枚举 | 第一版使用 `varchar + CHECK`，避免 PostgreSQL ENUM 带来的跨分支修改成本 |
| 分值 | `smallint`，统一限制在 `0～100` |
| 金额/计数 | 原始平台指标使用 `numeric(20,4)`，不使用浮点数 |
| 易变结构 | 模型原始输出、指标说明等使用 `jsonb`，稳定筛选字段使用正式列 |
| 文本 | 必填业务文本除长度限制外，还必须满足 `btrim(value) <> ''` |
| 删除 | 第一版业务 API 不提供硬删除；外键默认 `ON DELETE RESTRICT` |
| 更新时间 | `updated_at` 由应用显式维护，不增加触发器 |

## 二、关系模型

```mermaid
erDiagram
    ANALYSIS_RUN ||--o{ RANKING_ITEM : contains
    RANKING_ITEM ||--o| SIGNAL_ANALYSIS : receives
    ANALYSIS_RUN ||--o{ TOPIC_CANDIDATE : generates
    TOPIC_CANDIDATE ||--o{ CANDIDATE_EVIDENCE : has
    RANKING_ITEM ||--o{ CANDIDATE_EVIDENCE : supports_or_challenges

    ANALYSIS_RUN {
        uuid id PK
        varchar status
        varchar source_hash
        boolean is_active
        timestamptz created_at
    }
    RANKING_ITEM {
        uuid id PK
        uuid run_id FK
        varchar record_key
        varchar board_type
        smallint rank
    }
    SIGNAL_ANALYSIS {
        uuid id PK
        uuid ranking_item_id FK
        varchar primary_emotion
        varchar mother_theme
        varchar review_status
    }
    TOPIC_CANDIDATE {
        uuid id PK
        uuid run_id FK
        varchar candidate_key
        smallint priority_score
        varchar decision_status
    }
    CANDIDATE_EVIDENCE {
        uuid id PK
        uuid run_id FK
        uuid candidate_id FK
        uuid ranking_item_id FK
        varchar evidence_type
    }
```

关系口径：

- 一个分析批次包含多条榜单记录，并生成多个候选选题。
- 一条榜单记录最多有一条当前批次的结构化 AI 标注。
- 一个候选可以关联多条正向证据、反向证据和相似作品。
- `candidate_evidence.run_id` 通过组合外键保证候选与证据属于同一批次，禁止跨批次误关联。
- 信号分析的直接事实依据是对应的 `ranking_item`；模型输出中的其他证据 ID 保留在 `raw_output`。只有出现跨记录证据查询需求后，才新增专用关联表。

## 三、表结构

### 3.1 `topic_decision.analysis_run`

用途：记录一次完整的“读取来源数据→AI标注→规则计算→候选生成”任务，是历史版本、幂等、故障回退和当前工作区的根对象。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `idempotency_key` | `varchar(128)` | 否 | 无 | 请求幂等键，全表唯一；相同请求重试必须复用同一值 |
| `status` | `varchar(16)` | 否 | `pending` | `pending / running / succeeded / failed` |
| `source_type` | `varchar(32)` | 否 | 无 | `csv / manual / adapter` |
| `source_hash` | `varchar(71)` | 是 | `NULL` | 来源读取成功后写入；固定格式 `sha256:` 加 64 位小写十六进制 |
| `source_reference` | `text` | 是 | `NULL` | 来源文件的对象存储键、受控URI或外部批次标识；生产环境不得保存本地绝对路径 |
| `calculation_version` | `varchar(50)` | 否 | 无 | 当前为 `topic-mvp-v1` |
| `model_provider` | `varchar(50)` | 是 | `NULL` | 模型配置解析成功后写入服务类型，不保存密钥 |
| `model_name` | `varchar(120)` | 是 | `NULL` | 模型配置解析成功后写入模型名 |
| `prompt_version` | `varchar(50)` | 否 | 无 | 本批次使用的工作流Prompt集合版本 |
| `output_schema_version` | `varchar(50)` | 否 | 无 | 本批次使用的模型输出契约集合版本 |
| `is_demo` | `boolean` | 否 | `false` | 是否为演示数据 |
| `is_active` | `boolean` | 否 | `false` | 是否为当前工作区使用的批次；全表最多一条为 `true` |
| `requested_by` | `varchar(100)` | 是 | `NULL` | 发起人稳定标识；用户体系落地前允许为空 |
| `error_code` | `varchar(80)` | 是 | `NULL` | 失败错误码，禁止包含密钥和完整连接串 |
| `error_message` | `varchar(2000)` | 是 | `NULL` | 脱敏后的失败摘要 |
| `created_at` | `timestamptz` | 否 | `now()` | 请求创建时间 |
| `started_at` | `timestamptz` | 是 | `NULL` | 实际开始时间 |
| `heartbeat_at` | `timestamptz` | 是 | `NULL` | 运行心跳；用于服务器进程异常后的超时恢复 |
| `completed_at` | `timestamptz` | 是 | `NULL` | 成功或失败结束时间 |
| `activated_at` | `timestamptz` | 是 | `NULL` | 成为活动批次的时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 最后状态更新时间 |

生命周期约束：

- `pending`：`started_at`、`completed_at` 均为空。
- `running`：`started_at`、`heartbeat_at` 非空，`completed_at` 为空。
- `succeeded / failed`：`started_at`、`completed_at` 非空。
- `succeeded`：`source_hash`、`model_provider`、`model_name` 非空。
- `failed`：`error_message` 非空；失败批次不得激活。
- `is_active = true`：必须同时满足 `status = 'succeeded'` 且 `activated_at` 非空。
- 同一时刻最多一个 `running` 批次、一个活动批次；超时任务需先标记为 `failed`，才能启动下一批。

### 3.2 `topic_decision.ranking_item`

用途：保存某次批次读取到的原始榜单事实。跨榜重复条目保留，因为多榜曝光本身参与热度和饱和度计算。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `run_id` | `uuid` | 否 | 无 | 外键→`analysis_run.id` |
| `record_key` | `varchar(80)` | 否 | 无 | 对应现有契约的 `record_id`，同一批次唯一 |
| `source_platform` | `varchar(32)` | 否 | 无 | `redfruit / douyin` |
| `board_type` | `varchar(64)` | 否 | 无 | 当前9类榜单，见下方约束 |
| `item_type` | `varchar(32)` | 否 | 无 | `work / hot_topic / actor` |
| `source_item_id` | `varchar(128)` | 是 | `NULL` | 平台稳定作品、话题或演员ID；没有可靠ID时为空，不得伪造 |
| `rank` | `smallint` | 否 | 无 | `1～10` |
| `title` | `varchar(120)` | 否 | 无 | 榜单标题 |
| `summary` | `varchar(500)` | 否 | 无 | 事实摘要，提供给AI分析 |
| `metric_name` | `varchar(80)` | 否 | 无 | 如 `play_count / score / hot_value` |
| `metric_value` | `numeric(20,4)` | 是 | `NULL` | 可计算原始指标；不可用时为空 |
| `metric_display` | `varchar(120)` | 否 | 无 | 页面原样展示文本 |
| `source_url` | `text` | 是 | `NULL` | 真实公开链接；无链接时为空，格式由Pydantic校验 |
| `collected_at` | `timestamptz` | 否 | 无 | 来源采集时间，必须带时区 |
| `raw_payload` | `jsonb` | 否 | `{}` | Adapter返回的原始条目对象，必须为JSON对象 |
| `ingested_at` | `timestamptz` | 否 | `now()` | 入库时间 |

`board_type` 当前允许值：

```text
redfruit_recommend
redfruit_hot_play
redfruit_rising
redfruit_new
redfruit_search
redfruit_actor
douyin_hot
douyin_social
douyin_entertainment
```

业务约束：

- `source_platform` 必须与 `board_type` 前缀一致。
- `redfruit_actor` 只能使用 `item_type = 'actor'`；其他榜单不得使用 `actor`。
- 唯一约束 `(run_id, record_key)` 防止同一来源行重复写入。
- 唯一约束 `(run_id, board_type, rank)` 保证同一批次同一榜单排名不重复。
- 保留唯一约束 `(run_id, id)`，供证据表建立同批次组合外键。

### 3.3 `topic_decision.signal_analysis`

用途：保存一条榜单记录经 JSON Schema/Pydantic 校验后的 AI 结构化标注。原始模型输出与人工确认结果分开保存：稳定字段可编辑，`raw_output` 永远保留首次合法输出。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `ranking_item_id` | `uuid` | 否 | 无 | 外键→`ranking_item.id`，全表唯一 |
| `audience` | `varchar(120)` | 否 | 无 | 目标人群 |
| `primary_emotion` | `varchar(16)` | 否 | 无 | 主情绪，固定枚举 |
| `secondary_emotion` | `varchar(16)` | 是 | `NULL` | 次情绪，最多一个且不得与主情绪相同 |
| `mother_theme` | `varchar(80)` | 否 | 无 | 时代母题 |
| `mother_theme_status` | `varchar(16)` | 否 | 无 | `formal / candidate` |
| `core_conflict` | `varchar(240)` | 否 | 无 | 核心冲突 |
| `narrative_mechanism` | `varchar(160)` | 否 | 无 | 叙事机制 |
| `reasoning` | `varchar(500)` | 否 | 无 | 标签依据，不得脱离原始记录 |
| `review_status` | `varchar(16)` | 否 | `pending` | `pending / confirmed / edited / rejected` |
| `reviewed_by` | `varchar(100)` | 是 | `NULL` | 审核人稳定标识 |
| `reviewed_at` | `timestamptz` | 是 | `NULL` | 人工审核时间 |
| `raw_output` | `jsonb` | 否 | 无 | 首次通过契约校验的模型输出，必须为JSON对象，不随人工编辑覆盖 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 稳定字段或审核状态最后更新时间 |

情绪枚举：

```text
仇恨 / 爽感 / 怜悯 / 好奇 / 虐恋 / 甜宠 / 共情
```

审核约束：`pending` 时 `reviewed_at` 为空；`confirmed / edited / rejected` 时 `reviewed_at` 非空。用户体系未落地前 `reviewed_by` 允许为空，但不得写入展示昵称以外的敏感信息。

### 3.4 `topic_decision.topic_candidate`

用途：保存某个批次生成的候选选题、MVP算法分数、展示建议和人工决策。算法是否达到正式候选门槛与人工是否选中是两个独立状态。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `run_id` | `uuid` | 否 | 无 | 外键→`analysis_run.id` |
| `candidate_key` | `varchar(80)` | 否 | 无 | 对应现有契约的候选 `id`，格式 `topic-[a-z0-9-]+`，同批次唯一 |
| `title` | `varchar(120)` | 否 | 无 | 候选标题 |
| `audience` | `varchar(120)` | 否 | 无 | 目标人群 |
| `primary_emotion` | `varchar(16)` | 否 | 无 | 主情绪 |
| `secondary_emotion` | `varchar(16)` | 是 | `NULL` | 次情绪，不得与主情绪相同 |
| `mother_theme` | `varchar(80)` | 否 | 无 | 时代母题 |
| `protagonist_identity` | `varchar(160)` | 否 | 无 | 主角身份 |
| `current_conflict` | `varchar(240)` | 否 | 无 | 当下冲突 |
| `counter_action` | `varchar(240)` | 否 | 无 | 反套路行动 |
| `long_track` | `varchar(240)` | 否 | 无 | 长线轨迹 |
| `social_heat` | `smallint` | 否 | 无 | 社会需求热度，`0～100` |
| `content_heat` | `smallint` | 否 | 无 | 内容市场热度，`0～100` |
| `story_completeness` | `smallint` | 否 | 无 | 故事完整度，`0～100` |
| `evidence_coverage` | `smallint` | 否 | 无 | 证据覆盖度，`0～100` |
| `saturation_score` | `smallint` | 否 | 无 | 饱和度，`0～100` |
| `saturation_level` | `varchar(16)` | 否 | 无 | `low / medium / high`，必须与饱和度区间一致 |
| `priority_score` | `smallint` | 否 | 无 | 推荐优先级，`0～100`，不得解释为成功率 |
| `future_window` | `varchar(24)` | 否 | 无 | 使用稳定代码，映射规则见下方 |
| `counter_evidence_status` | `varchar(16)` | 否 | 无 | `found / not_found / insufficient` |
| `eligibility_status` | `varchar(16)` | 否 | 无 | `eligible / ineligible`，表示是否通过算法正式候选门槛 |
| `eligibility_reasons` | `jsonb` | 否 | `[]` | 未通过门槛的机器可读原因数组；必须为JSON数组 |
| `decision_status` | `varchar(16)` | 否 | `generated` | `generated / shortlisted / selected / rejected` |
| `decision_note` | `varchar(1000)` | 是 | `NULL` | 人工判断说明 |
| `decided_by` | `varchar(100)` | 是 | `NULL` | 决策人稳定标识 |
| `decided_at` | `timestamptz` | 是 | `NULL` | 最近一次人工决策时间 |
| `metric_explanations` | `jsonb` | 否 | `[]` | 指标、公式、推理和证据键数组；必须为JSON数组 |
| `raw_output` | `jsonb` | 否 | `{}` | 经契约校验的原始候选输出，必须为JSON对象 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |
| `updated_at` | `timestamptz` | 否 | `now()` | 最后更新时间 |

`future_window` 数据库存储代码，API映射为中文：

| 数据库存储值 | 页面文案 |
|---|---|
| `insufficient` | 证据不足 |
| `weeks_4_8` | 未来4～8周 |
| `weeks_2_4` | 未来2～4周 |
| `weeks_0_2` | 未来0～2周 |

业务约束：

- 所有分值字段限制在 `0～100`。
- `saturation_score` 为 `0～34 / 35～64 / 65～100` 时，`saturation_level` 必须分别为 `low / medium / high`。
- `eligibility_status = 'ineligible'` 时不得进入 `shortlisted / selected`。
- `decision_status != 'generated'` 时 `decided_at` 非空。
- 每个批次最多一个 `decision_status = 'selected'` 的候选。
- 保留唯一约束 `(run_id, id)`，供证据表建立同批次组合外键。

### 3.5 `topic_decision.candidate_evidence`

用途：建立候选结论到原始榜单事实的可下钻证据链，不在候选表中复制榜单标题、链接和采集时间。

| 字段 | PostgreSQL类型 | 可空 | 默认值 | 说明与约束 |
|---|---|---:|---|---|
| `id` | `uuid` | 否 | 应用生成 | 主键 |
| `run_id` | `uuid` | 否 | 无 | 批次ID，参与两个组合外键 |
| `candidate_id` | `uuid` | 否 | 无 | 与 `run_id` 组合外键→`topic_candidate(run_id, id)` |
| `ranking_item_id` | `uuid` | 否 | 无 | 与 `run_id` 组合外键→`ranking_item(run_id, id)` |
| `evidence_type` | `varchar(20)` | 否 | 无 | `positive / negative / similar_work` |
| `note` | `varchar(500)` | 是 | `NULL` | 该证据对候选的具体支持、反驳或相似关系说明 |
| `sort_order` | `smallint` | 否 | `0` | 同类证据展示顺序，必须大于等于0 |
| `created_at` | `timestamptz` | 否 | `now()` | 创建时间 |

唯一约束 `(candidate_id, ranking_item_id, evidence_type)` 防止同一候选重复关联同类型证据。组合外键强制候选和榜单记录属于同一 `analysis_run`，不能只依赖应用层校验。

## 四、约束、索引与数据流

### 4.1 外键与删除策略

| 子表 | 外键 | 父表 | 删除策略 |
|---|---|---|---|
| `ranking_item` | `run_id` | `analysis_run.id` | `RESTRICT` |
| `signal_analysis` | `ranking_item_id` | `ranking_item.id` | `RESTRICT` |
| `topic_candidate` | `run_id` | `analysis_run.id` | `RESTRICT` |
| `candidate_evidence` | `(run_id, candidate_id)` | `topic_candidate(run_id, id)` | `RESTRICT` |
| `candidate_evidence` | `(run_id, ranking_item_id)` | `ranking_item(run_id, id)` | `RESTRICT` |

第一版历史批次默认长期保留。若未来需要清理，必须先完成备份，再由管理任务按 `candidate_evidence → signal_analysis → topic_candidate → ranking_item → analysis_run` 顺序显式删除；业务 API 不开放删除入口。

### 4.2 索引

除主键、唯一约束自动创建的索引外，第一版只建立以下索引：

| 索引名 | 表与字段 | 类型/条件 | 用途 |
|---|---|---|---|
| `uq_analysis_run_idempotency_key` | `analysis_run(idempotency_key)` | UNIQUE | 幂等重试 |
| `uq_analysis_run_single_running` | `analysis_run((1))` | UNIQUE WHERE `status='running'` | 多实例部署时限制同时只有一个重建任务 |
| `uq_analysis_run_single_active` | `analysis_run((1))` | UNIQUE WHERE `is_active` | 保证当前工作区唯一 |
| `ix_analysis_run_status_created` | `analysis_run(status, created_at DESC)` | BTREE | 任务列表和失败排查 |
| `uq_ranking_item_run_record` | `ranking_item(run_id, record_key)` | UNIQUE | 防止来源行重复 |
| `uq_ranking_item_run_board_rank` | `ranking_item(run_id, board_type, rank)` | UNIQUE | 按榜单读取TOP10并保证排名唯一 |
| `ix_ranking_item_source_item` | `ranking_item(source_platform, source_item_id)` | BTREE WHERE `source_item_id IS NOT NULL` | 跨批次识别同一平台对象 |
| `ix_ranking_item_collected_at` | `ranking_item(collected_at DESC)` | BTREE | 历史时间窗口查询 |
| `uq_signal_analysis_item` | `signal_analysis(ranking_item_id)` | UNIQUE | 每条榜单记录最多一个合法标注 |
| `ix_signal_analysis_filter` | `signal_analysis(review_status, primary_emotion, mother_theme)` | BTREE | 审核和标签筛选 |
| `uq_topic_candidate_run_key` | `topic_candidate(run_id, candidate_key)` | UNIQUE | 防止批次内候选重复 |
| `uq_topic_candidate_selected_per_run` | `topic_candidate(run_id)` | UNIQUE WHERE `decision_status='selected'` | 每批最多选中一个候选 |
| `ix_topic_candidate_workspace` | `topic_candidate(run_id, eligibility_status, priority_score DESC)` | BTREE | 工作区候选排序 |
| `ix_topic_candidate_filter` | `topic_candidate(run_id, primary_emotion, mother_theme)` | BTREE | 组合筛选 |
| `uq_candidate_evidence_relation` | `candidate_evidence(candidate_id, ranking_item_id, evidence_type)` | UNIQUE | 防止重复证据关系 |
| `ix_candidate_evidence_item` | `candidate_evidence(ranking_item_id)` | BTREE | 从原始事实反查受影响候选 |

第一版不为 JSONB 建立 GIN 索引，因为当前接口不按原始模型输出查询。只有真实慢查询证明需要后，才新增针对具体 JSON 路径的索引。

### 4.3 写入事务

模型调用不得占用长数据库事务。重建流程固定为：

1. 使用 `idempotency_key`、来源类型和版本信息创建 `pending` 批次并提交；此时允许尚未得到来源Hash和模型信息。
2. 把批次更新为 `running`，写入 `started_at / heartbeat_at`；若已有 `running` 批次，接口返回冲突。
3. 在数据库事务之外读取来源、计算并回写 `source_hash`、解析模型配置、调用模型，完成 Pydantic/JSON Schema 校验和规则计算。来源Hash按原始文件字节或Adapter规范化响应计算，同一输入必须得到同一Hash。
4. 全部结果合法后开启短事务：写入榜单、标注、候选和证据；验证正式候选至少有一条正向证据、`similar_work`只指向红果非演员作品；先取消旧活动批次并刷新，再把新批次更新为 `succeeded + is_active`。
5. 任一步失败时回滚第4步的业务数据，在独立短事务中将批次标记为 `failed`；旧活动批次保持不变。
6. Worker/API进程异常导致心跳超时后，管理流程核实任务已停止，再把该批次标记为 `failed`，解除单运行批次限制。

以下跨行规则无法用单行 `CHECK` 表达，必须在激活事务开始前由Service统一验证：每个必需榜单恰好覆盖排名1～10；每条需要分析的榜单记录都有合法 `signal_analysis`；候选证据ID全部存在且属于本批次；正式候选至少满足当前 `calculation_version` 定义的门槛。任一规则失败，整个批次不得激活。

### 4.4 工作区接口映射

`GET /api/v1/topics/workspace` 从唯一活动批次组装，不新增工作区表：

| API字段 | 数据来源 |
|---|---|
| `status` | 活动 `analysis_run.status`；无活动批次时返回空态 |
| `ranking_boards` | `ranking_item` 按 `board_type、rank` 分组 |
| `signal_summaries` | `ranking_item + signal_analysis` 按MVP算法实时聚合 |
| `candidates` | `topic_candidate` 中 `eligibility_status='eligible'` 的记录 |
| `selected_id` | `decision_status='selected'` 的 `candidate_key`；没有则为空 |
| `calculation_version` | `analysis_run.calculation_version` |
| `source_hash` | `analysis_run.source_hash` |
| `generated_at` | `analysis_run.completed_at` |
| `stale` | 当前来源Hash与活动批次 `source_hash` 比较得出，不落库 |
| `is_demo` | `analysis_run.is_demo` |
| 正反证据、相似作品 | `candidate_evidence + ranking_item` |

## 五、部署协作与验收

### 5.1 Model与Migration边界

- SQLAlchemy Model 放在 `backend/app/db/models/`，并明确 `schema='topic_decision'`。
- 外键字符串使用完整限定名，例如 `topic_decision.analysis_run.id`。
- Alembic Migration 先创建 Schema，再按依赖顺序创建5张表、约束和索引。
- Alembic需开启跨Schema比较；共享 `alembic_version`，但 `public` 不承载业务表。
- 选题决策与素材库各自新增Migration；出现多个Alembic Head时新增merge migration，不改写已执行Migration。
- 本文只定义目标结构，不创建Model、Migration或生产表。

迁移顺序：

```text
CREATE SCHEMA topic_decision
→ analysis_run
→ ranking_item
→ signal_analysis + topic_candidate
→ candidate_evidence
→ CHECK / UNIQUE / INDEX
→ 数据库权限
```

### 5.2 服务器权限

生产环境至少区分两个账号：

| 账号 | 权限 |
|---|---|
| Migration账号 | 创建/修改 `topic_decision` Schema、表、约束和索引，只注入一次性迁移任务 |
| 应用账号 | `CONNECT`、Schema `USAGE`、5张表的 `SELECT/INSERT/UPDATE`；不授予DDL和硬删除权限 |

当前后端只有 `DATABASE_URL`。进入实现阶段时，应增加仅供迁移任务使用的 `DATABASE_MIGRATION_URL`；凭证进入公司Secret系统，不写入仓库、镜像、日志或数据库。

### 5.3 容量、备份与演进

- 当前每批约90条榜单记录，第一版数据量无需分区，也不需要独立数据库集群。
- PostgreSQL与API/Worker分开部署；即使同机，也使用独立服务和持久化磁盘。
- 数据库只允许内网访问，生产连接强制TLS并校验服务端证书。
- 备份至少覆盖整个 `knowledge_base` 数据库；恢复演练必须验证Schema、外键、索引和 `alembic_version`。
- 生产发布先执行一次 `python -m alembic upgrade head`，成功后再更新API/Worker，禁止每个实例启动时并发迁移。
- 第一版不自动清理历史批次；容量数据证明有需要后，再制定保留期和归档任务。

### 5.4 实现验收标准

1. PostgreSQL 17 中只新增 `topic_decision` Schema和本文件定义的5张业务表。
2. 相同幂等键、同批次重复记录、重复榜单排名、跨批次证据和非法分值均被数据库拒绝。
3. 同一时刻最多一个运行批次和一个活动成功批次；失败重建不替换旧活动批次。
4. AI输出必须先通过现有Pydantic/JSON Schema校验，再写入正式字段与 `raw_output`。
5. 候选详情可从结论下钻到证据，再下钻到来源URL和采集时间。
6. `signal_summaries`、`stale`和工作区响应均可由5张表计算，无需复制完整工作区JSON。
7. 应用账号能完成业务读写，但不能创建、修改或删除表结构。
8. Migration、数据库约束和关键查询必须在真实PostgreSQL 17环境验证；SQLite不能替代对Schema、JSONB、组合外键和部分唯一索引的验证。
