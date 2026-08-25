---
document_type: database_schema_spec
project: AI漫剧知识库
schema_name: AI内容生产知识库融合Schema
schema_version: "1.0"
status: ready_for_review
target_database: PostgreSQL + pgvector
postgresql_schemas:
  - kb_governance
  - kb_source
  - kb_content
  - kb_project
  - kb_narrative
  - kb_audience
  - kb_knowledge
updated_at: 2026-08-21
source_documents:
  - AI漫剧知识库-剧本拆解元数据架构-v0.4.md
  - 云笔AI小说写作助手-模板构建.md
---

# AI漫剧知识库融合数据库 Schema 字段说明 v1.0

## 一、融合结论与建模规则

### 1.1 融合结论

文件1提供“外部内容如何进入知识库”的主链：`来源与证据 → 内容对象 → 结构拆解 → 观众洞察 → 知识资产 → 创作调用与反馈`。文件2提供“新作品如何被系统化设计”的补充链：`创作配置 → 人物与世界 → 力量/能力/资源 → 情节结构 → 大纲与生成约束`。

两者不能直接拼成一张大表。融合后的数据库分为七个稳定领域：

1. **字典与治理域**：可配置分类、状态和版本。
2. **来源与证据域**：来源、原始文件、版权、证据定位。
3. **内容与版本域**：作品、版本、故事内核、跨媒介内容单元和改编映射。
4. **创作项目与故事圣经域**：创作配置、人物、关系、世界、势力、地点、力量体系、能力与资源。
5. **叙事与表达域**：故事线、事件、冲突、钩子/反转/伏笔、独立素材。
6. **观众反馈域**：评论、内容锚定、信号簇、洞察和行为指标。
7. **分析、知识与调用域**：AI分析、字段级证据、知识资产、向量、调用和生产反馈。

“原作品分析”和“待生成作品设定”必须分开：前者进入`analysis_run/analysis_assertion`，后者进入`creative_project/story_bible`；经过审核的分析结论可提炼为`knowledge_asset`，再被创作项目调用。

### 1.2 字段级别

| 标记 | 含义 | PostgreSQL处理 |
|---|---|---|
| `M` | 系统稳定必需字段 | 建正式列，原则上`NOT NULL` |
| `C` | 跨媒介重要但条件性存在 | 建正式列，允许`NULL`；到对应业务阶段再校验必填 |
| `D` | 可配置分类 | 存`taxonomy_term`并通过关联表使用，不写死为列或数据库枚举 |
| `X` | 低频、媒介特有或尚未稳定 | 首版写入`extra JSONB`；达到晋升条件后再建正式列 |

正式列晋升条件：连续两个Schema版本稳定、超过20%的同类对象有值、经常参与筛选/关联/统计、需要唯一性/外键/范围约束，四项满足两项以上即可评估晋升。`extra`不得存已有正式列的镜像副本。

### 1.3 PostgreSQL通用约定

- 主键统一`uuid`，默认`gen_random_uuid()`；时间统一`timestamptz`；时长和媒体定位统一毫秒整数。
- 状态、类型、阶段使用`text + CHECK`或字典表，不使用难演进的PostgreSQL Enum。
- 所有业务主表默认包含：`id uuid PK`、`workspace_id uuid NOT NULL`、`created_at timestamptz NOT NULL DEFAULT now()`、`updated_at timestamptz NOT NULL DEFAULT now()`、`created_by uuid NULL`、`updated_by uuid NULL`、`deleted_at timestamptz NULL`、`extra jsonb NOT NULL DEFAULT '{}'`。为使本文可直接作为物理建库依据，这些通用字段会在每张业务主表中完整重复列出，并在“字段归类”列标记为`通用字段`。
- `workspace_id`首版可只有一个默认值，但必须保留，避免未来团队/项目数据隔离时重构全部表。
- 软删除表的唯一索引使用`WHERE deleted_at IS NULL`；JSONB只为明确查询路径建立表达式索引，不默认给所有`extra`建GIN索引。
- 多选分类采用关联表，禁止把“类型、流派、风格、标签”保存为逗号字符串。
- 所有`*_term_id`必须指向指定`taxonomy_code`下的分类项；首版可由服务层校验，批量导入和生产写入应增加数据库触发器或等价约束，防止把“题材”分类项写入“内容形态”字段。
- AI字段的状态、置信度和证据不散落到每个业务表，统一保存在`analysis_assertion`；人工确认后才把确定值提升为业务表当前值。
- 原始文件进入对象存储，数据库只存对象键、hash、MIME、大小和定位；Embedding进入pgvector，不存JSON数组。

所有业务主表默认继承以下通用字段；后续每张表仍会完整展开，以保证逐表字段清单就是最终物理落库字段全集：

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`kb_governance.workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |

### 1.4 可配置分类字典

文件2中的选项全部进入字典，不成为表字段或数据库枚举。

| taxonomy_code | 用途 | 初始示例 |
|---|---|---|
| `content_format` | 内容形态 | 小说、漫剧、真人剧、电影、播客、广告 |
| `genre` | 一级类型 | 玄幻、仙侠、都市、科幻、历史、言情、悬疑、武侠、奇幻、末世、游戏、军事 |
| `narrative_trope` | 叙事套路 | 系统流、升级流、无敌流、种田流、技术流、经营流、模拟器流 |
| `protagonist_situation` | 主角处境 | 重生、穿越、废柴逆袭、退隐强者、赘婿、皇族 |
| `subject_direction` | 题材方向 | 宫斗、探险、末日求生、星际、盗墓、校园、职场、电竞、医术 |
| `pacing_style` | 节奏/关系风格 | 慢热、快节奏、日常、群像、单女主、争霸、复仇、阴谋 |
| `audience_segment` | 受众 | 男频青年向、女频青年向、全年龄向、青少年向 |
| `length_class` | 篇幅档位 | 短篇、中篇、长篇、超长篇 |
| `structure_pattern` | 情节结构 | 三幕式、五幕式、英雄之旅、起承转合、序破急 |
| `tone_style` | 风格偏好 | 轻松搞笑、热血燃向、严肃深沉、细腻温情、黑暗压抑、史诗磅礴 |
| `world_system_type` | 世界体系 | 修仙、武道、魔法、异能、科技、职业、气运、因果、无力量体系 |
| `capability_type` | 主角独特能力/金手指 | 系统、签到、任务、血脉、复制、进化、道具、身份、预知、无金手指 |
| `design_stage` | AI共创阶段 | 开篇、世界观、主角、独特能力、冲突、势力、力量、经济、地图、情节、自由讨论 |
| `unit_type` | 内容单元 | 卷、章、幕、集、场、节拍、镜头、片段、段落 |
| `device_type` | 叙事装置 | 钩子、反转、爽点、悬念、伏笔、回收、神秘、卡点 |
| `material_type` | 创作素材 | 金句、台词、段子、梗、桥段、视觉动作、声音梗、传播语言 |

表中为非穷举示例。首批数据迁移应将文件2的全部选项写入`taxonomy_term`：修仙类、超凡类、职业类、科技类、特殊类等分组作为父级分类项，具体体系和金手指作为子级分类项，保留原始分组和显示顺序。

### 1.5 文件2中非表单内容的落位

| 文件2功能 | 数据落位 | 规则 |
|---|---|---|
| 导入大纲 | `raw_asset` + `work_version(version_type='outline')` + `content_unit` | 原文件可追溯，解析后的幕/章/情节点进入统一内容单元 |
| 11阶段探讨模式 | `design_stage_state` | 对话只保存引用和接受结论，确认结果进入正式人物、世界、冲突等表 |
| 各题材模板构建池 | `knowledge_asset(asset_type='template')` + `knowledge_asset_term` | 模板按题材、受众、结构和风格打标签，不为每个题材另建表 |
| 自由讨论与补全 | `design_stage_state.structured_result` | 未确认结果暂存JSONB，确认后同步到正式业务表并保留版本 |

### 1.6 PostgreSQL领域Schema命名规范

53张表按七个稳定领域分别存入七个PostgreSQL Schema。物理表完整名称统一采用`schema_name.table_name`；Schema使用`kb_`前缀和完整英文领域名，表名继续使用单数形式与`snake_case`。T01～T53仅为文档编号，不进入物理表名。

| 文档简称 | 中文领域 | PostgreSQL Schema | 表编号范围 | 代表性完整表名 |
|---|---|---|---|---|
| `GOV` | 字典与治理域 | `kb_governance` | T01～T03 | `kb_governance.workspace` |
| `SRC` | 来源与证据域 | `kb_source` | T04～T07 | `kb_source.raw_asset` |
| `CNT` | 内容与版本域 | `kb_content` | T08～T12 | `kb_content.content_work` |
| `PRJ` | 创作项目与故事圣经域 | `kb_project` | T13～T28 | `kb_project.character` |
| `NAR` | 叙事与表达域 | `kb_narrative` | T29～T35 | `kb_narrative.narrative_event` |
| `AUD` | 观众反馈域 | `kb_audience` | T36～T42 | `kb_audience.audience_insight` |
| `KNW` | 分析、知识与调用域 | `kb_knowledge` | T43～T53 | `kb_knowledge.knowledge_asset` |

建库时先执行七个`CREATE SCHEMA`；生产SQL、迁移脚本、外键和数据库视图必须使用完整限定名，不依赖会造成歧义的`search_path`。`public`不承载业务表，只保留批准的公共扩展或技术对象。跨域外键允许直接引用其他领域Schema，例如`kb_narrative.narrative_event.primary_unit_id → kb_content.content_unit.id`。正文讲解业务概念时允许使用`content_work`等短表名，但表定义、DDL、SQL、外键和图中的正式名称必须使用完整限定名。

## 二、详细表与字段

以下每张表均完整列出最终物理落库字段。`通用字段`表示各业务主表重复继承的基础字段；`业务字段`表示该表专属列；`复合主键字段`表示关联表中共同组成主键的业务外键。`M/C`字段建正式列；`D`通过字典关联；`X`表示JSONB扩展字段。形如`extra.media_info`的内容是JSONB路径约定，不是独立数据库列，因此合并写入本表`extra`字段的说明中。

### 2.1 GOV · 字典与治理域（`kb_governance`）

#### T01 · `kb_governance.workspace`：数据隔离与默认配置

**大白话说明：** 这张表代表一个独立使用知识库的团队或业务空间。其他业务数据都归属于某个工作空间，它负责数据隔离，并保存这个空间的默认语言和基础配置。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 工作空间名称 |
| `code` | `text` | M | 业务字段 | 稳定业务编码 | 稳定编码，唯一 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | active/archived |
| `default_language` | `text` | M | 业务字段 | 默认语言 | 默认zh-CN |
| `settings` | `jsonb` | X | 业务字段 | 工作空间默认配置 | 模型、默认平台等非核心配置 |

索引：`UNIQUE(code) WHERE deleted_at IS NULL`。

#### T02 · `kb_governance.taxonomy`：分类体系

**大白话说明：** 这张表保存一整套分类规则，例如题材、风格或内容形态。产品人员先在这里定义“有哪些分类”，系统才能在不同作品和项目中使用同一套分类口径。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `code` | `text` | M | 业务字段 | 稳定业务编码 | 如genre，同workspace唯一 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 中文名称 |
| `scope` | `text` | M | 业务字段 | 适用范围 | global/work/project/knowledge/material |
| `allows_multiple` | `boolean` | M | 业务字段 | 是否允许多选 | 是否允许多选 |
| `is_hierarchical` | `boolean` | M | 业务字段 | 是否有父子级 | 是否有父子级 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | active/disabled |

#### T03 · `kb_governance.taxonomy_term`：分类项

**大白话说明：** 这张表保存分类体系里的具体选项，例如“都市”“玄幻”“快节奏”。它支持父子层级、别名和停用状态，方便运营人员随时扩充选项而不用修改数据库结构。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.examples`：示例、UI说明、图标（示例、UI说明、图标） |
| `taxonomy_id` | `uuid FK` | M | 业务字段 | 分类体系标识 | →`kb_governance.taxonomy.id` |
| `parent_id` | `uuid FK` | C | 业务字段 | 上级记录标识 | →`kb_governance.taxonomy_term.id` |
| `code` | `text` | M | 业务字段 | 稳定业务编码 | 稳定编码，不随显示名变化 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 显示名称 |
| `aliases` | `text[]` | C | 业务字段 | 搜索别名，不承担正式关系 | 搜索别名，不承担正式关系 |
| `definition` | `text` | C | 业务字段 | 概念定义与语义边界 | 语义边界与用法 |
| `sort_order` | `integer` | M | 业务字段 | 显示排序值 | 默认0 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | active/disabled |

索引：`UNIQUE(taxonomy_id, code)`、`INDEX(parent_id)`。

### 2.2 SRC · 来源与证据域（`kb_source`）

#### T04 · `kb_source.source`：发现或获得内容的来源

**大白话说明：** 这张表记录一份内容最初从哪里获得，例如上传文件、榜单、平台或人工录入。它让后续每条内容和结论都能追溯到原始出处。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.platform_payload`：平台特有字段原样保存（平台特有字段原样保存） |
| `source_type` | `text` | M | 业务字段 | 来源类型 | upload/platform/ranking/competitor/manual/import |
| `platform` | `text` | C | 业务字段 | 来源或发布平台 | 红果、抖音、网站等 |
| `url` | `text` | C | 业务字段 | 原始访问链接 | 原始链接 |
| `account_name` | `text` | C | 业务字段 | 作者或竞品账号 | 作者或竞品账号 |
| `ranking_name` | `text` | C | 业务字段 | 榜单名称 | 榜单名称 |
| `ranking_position` | `integer` | C | 业务字段 | 榜单名次 | 榜单名次，>0 |
| `published_at` | `timestamptz` | C | 业务字段 | 原内容发布时间 | 原内容发布时间 |
| `collected_at` | `timestamptz` | M | 业务字段 | 采集时间 | 采集时间 |
| `collection_method` | `text` | M | 业务字段 | 采集方式 | manual/upload/api/crawl/import |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | active/unavailable/deleted |

索引：`INDEX(platform, collected_at DESC)`；URL非空时建立局部唯一索引。

#### T05 · `kb_source.raw_asset`：原始文件与数据批次

**大白话说明：** 这张表登记真正进入系统的原始文件或数据批次，例如视频、音频、字幕和评论文件。文件本体放在对象存储，这里只保存文件名、地址、大小、哈希和处理状态。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.media_info`：帧率、分辨率、编码、声道等（帧率、分辨率、编码、声道等） |
| `source_id` | `uuid FK` | M | 业务字段 | 内容来源标识 | →`kb_source.source.id` |
| `asset_type` | `text` | M | 业务字段 | 资产类型 | video/audio/image/text/subtitle/comment_batch/metric_file |
| `file_name` | `text` | M | 业务字段 | 原文件名 | 原文件名 |
| `object_key` | `text` | M | 业务字段 | 对象存储键 | 对象存储键，不存临时签名URL |
| `mime_type` | `text` | M | 业务字段 | 文件MIME类型 | MIME类型 |
| `byte_size` | `bigint` | M | 业务字段 | 文件字节大小 | >=0 |
| `sha256` | `char(64)` | M | 业务字段 | 去重与证据完整性 | 去重与证据完整性 |
| `duration_ms` | `bigint` | C | 业务字段 | 音视频时长 | 音视频时长 |
| `language` | `text` | C | 业务字段 | 主要语言 | 主要语言 |
| `ingest_status` | `text` | M | 业务字段 | 入库状态 | uploaded/validated/quarantined/failed |

索引：`UNIQUE(workspace_id, sha256)`、`INDEX(source_id)`。

#### T06 · `kb_source.rights_record`：版权、授权与隐私状态

**大白话说明：** 这张表说明某份来源或文件能不能使用、可以怎么使用以及授权到什么时候。生成、训练或对外发布前，系统可以先查它来避免版权和隐私风险。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `source_id` | `uuid FK` | C | 业务字段 | 内容来源标识 | →`kb_source.source.id` |
| `raw_asset_id` | `uuid FK` | C | 业务字段 | 原始资产标识 | →`kb_source.raw_asset.id`；二者至少一个非空 |
| `rights_status` | `text` | M | 业务字段 | 版权状态 | unknown/owned/licensed/public/reference_only/restricted |
| `allowed_usage` | `text[]` | C | 业务字段 | 分析、内部展示、训练、生成参考等 | 分析、内部展示、训练、生成参考等 |
| `privacy_status` | `text` | M | 业务字段 | 隐私状态 | none/anonymized/personal_sensitive/restricted |
| `valid_from` | `date` | C | 业务字段 | 授权开始 | 授权开始 |
| `valid_until` | `date` | C | 业务字段 | 授权截止 | 授权截止 |
| `evidence_note` | `text` | C | 业务字段 | 合同或人工核验说明 | 合同或人工核验说明 |
| `reviewed_by` | `uuid` | C | 业务字段 | 审核人标识 | 审核人 |
| `reviewed_at` | `timestamptz` | C | 业务字段 | 人工审核时间 | 审核时间 |

约束：`CHECK(source_id IS NOT NULL OR raw_asset_id IS NOT NULL)`。

#### T07 · `kb_source.evidence_ref`：统一证据定位

**大白话说明：** 这张表保存一条可以被精确引用的证据位置，例如视频时间码、页码、段落或评论。AI结论和知识资产引用它后，产品人员能直接回到原文核对，而不是只相信模型总结。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.visual_snapshot`：截图、帧图等对象键（截图、帧图等对象键） |
| `evidence_type` | `text` | M | 业务字段 | 证据类型 | asset_range/comment/metric/human_note/external_link |
| `raw_asset_id` | `uuid FK` | C | 业务字段 | 原始资产标识 | →`kb_source.raw_asset.id` |
| `locator` | `jsonb` | M | 业务字段 | 证据结构化定位 | 时间码、页码、段落、bbox、评论ID等结构化定位 |
| `excerpt` | `text` | C | 业务字段 | 短证据摘录，非原文件替代 | 短证据摘录，非原文件替代 |
| `content_hash` | `text` | C | 业务字段 | 内容完整性哈希 | 摘录或片段hash |
| `source_url` | `text` | C | 业务字段 | 外部证据链接 | 外部证据链接 |
| `captured_at` | `timestamptz` | M | 业务字段 | 证据采集时间 | 证据采集时间 |

索引：`INDEX(raw_asset_id)`；`locator`按实际高频路径建立表达式索引。

### 2.3 CNT · 内容与版本域（`kb_content`）

#### T08 · `kb_content.content_work`：跨媒介作品主实体

**大白话说明：** 这张表代表一部完整作品，是小说、剧本、漫剧或视频在业务上的总入口。作品的标题、作者、形态和当前版本都从这里统一管理。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.market_info`：订阅、榜单快照等低频信息（订阅、榜单快照等低频信息） |
| `work_kind` | `text` | M | 业务字段 | 作品用途类型 | external/original/adaptation/generated |
| `content_format_term_id` | `uuid FK` | M | 业务字段 | 内容形态分类项标识 | →`kb_governance.taxonomy_term.id` |
| `title` | `text` | M | 业务字段 | 业务对象标题 | 当前规范标题 |
| `original_title` | `text` | C | 业务字段 | 来源标题 | 来源标题 |
| `language` | `text` | M | 业务字段 | 主要语言 | 默认zh-CN |
| `author_name` | `text` | C | 业务字段 | 作者名称 | 作者/主创 |
| `release_status` | `text` | M | 业务字段 | 发布状态 | draft/serializing/completed/unknown |
| `summary` | `text` | C | 业务字段 | 业务对象摘要 | 人工确认后的作品摘要 |
| `canonical_source_id` | `uuid FK` | C | 业务字段 | 规范来源标识 | →`kb_source.source.id` |
| `current_version_id` | `uuid FK` | C | 业务字段 | 当前作品版本标识 | 延迟外键→`kb_content.work_version.id` |

索引：`INDEX(content_format_term_id, release_status)`、标题全文检索索引。

#### T09 · `kb_content.work_version`：源稿、改编稿、草稿与定稿

**大白话说明：** 这张表保存同一作品的不同稿本，例如源稿、改编稿、草稿和定稿。每次重要修改都形成新版本，避免覆盖历史内容，也方便比较版本差异。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.change_summary`：版本差异摘要（版本差异摘要） |
| `work_id` | `uuid FK` | M | 业务字段 | 内容作品标识 | →`kb_content.content_work.id` |
| `version_type` | `text` | M | 业务字段 | 版本类型 | source/adaptation/outline/script/final/published |
| `version_no` | `integer` | M | 业务字段 | 业务版本序号 | 同作品递增 |
| `parent_version_id` | `uuid FK` | C | 业务字段 | 上级版本标识 | →`kb_content.work_version.id` |
| `label` | `text` | C | 业务字段 | 人类可读版本名 | 人类可读版本名 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | draft/reviewed/approved/archived |
| `content_asset_id` | `uuid FK` | C | 业务字段 | 内容资产标识 | →`kb_source.raw_asset.id` |
| `schema_version` | `text` | M | 业务字段 | 所用Schema版本 | 该版本使用的内容Schema |
| `approved_at` | `timestamptz` | C | 业务字段 | 审核通过时间 | 审批时间 |

索引：`UNIQUE(work_id, version_type, version_no)`。

#### T10 · `kb_content.story_core`：跨媒介共享故事内核

**大白话说明：** 这张表保存一部作品跨媒介都不会轻易变化的故事底座，例如一句话梗概、核心欲望、核心冲突和主题。小说改成漫剧时可以改表达方式，但这部分帮助系统守住故事的根。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.cross_media_notes`：不同媒介迁移说明（不同媒介迁移说明） |
| `work_id` | `uuid FK` | C | 业务字段 | 内容作品标识 | →`kb_content.content_work.id`；纯创意项目可暂空 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 内核名称 |
| `logline` | `text` | C | 业务字段 | 一句话故事，发布前必填 | 一句话故事，发布前必填 |
| `premise` | `text` | C | 业务字段 | 前提与核心设问 | 前提与核心设问 |
| `core_desire` | `text` | C | 业务字段 | 主角核心欲望 | 主角核心欲望 |
| `core_conflict` | `text` | C | 业务字段 | 总冲突摘要 | 总冲突摘要 |
| `theme` | `text` | C | 业务字段 | 主题 | 母题/价值表达 |
| `primary_emotion` | `text` | C | 业务字段 | 主情绪 | 主情绪 |
| `ending_direction` | `text` | C | 业务字段 | 圆满、悲壮、开放等 | 圆满、悲壮、开放等 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | candidate/confirmed/archived |

#### T11 · `kb_content.content_unit`：统一卷、章、幕、集、场、节拍、镜头和片段

**大白话说明：** 这张表把作品拆成卷、章、集、场、节拍、镜头或片段等可处理的小单元。它既保存层级和顺序，也让分析、改编和评论都能落到具体内容位置。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.media_expression`：构图、运镜、BGM等媒介特有信息（构图、运镜、BGM等媒介特有信息） |
| `work_version_id` | `uuid FK` | M | 业务字段 | 作品版本标识 | →`kb_content.work_version.id` |
| `parent_id` | `uuid FK` | C | 业务字段 | 上级记录标识 | →`kb_content.content_unit.id` |
| `unit_type_term_id` | `uuid FK` | M | 业务字段 | 单元类型分类项标识 | →`kb_governance.taxonomy_term.id` |
| `ordinal` | `integer` | M | 业务字段 | 同级排列序号 | 同父节点顺序，>=1 |
| `title` | `text` | C | 业务字段 | 业务对象标题 | 单元标题 |
| `summary` | `text` | C | 业务字段 | 业务对象摘要 | 人工确认摘要 |
| `content_text` | `text` | C | 业务字段 | 小型文本单元 | 小型文本单元的正文；大正文仍进对象存储 |
| `start_ms` | `bigint` | C | 业务字段 | 开始毫秒 | 视频/音频起点 |
| `end_ms` | `bigint` | C | 业务字段 | 结束毫秒 | 视频/音频终点 |
| `start_offset` | `bigint` | C | 业务字段 | 文本字符起点 | 文本字符起点 |
| `end_offset` | `bigint` | C | 业务字段 | 文本字符终点 | 文本字符终点 |
| `narrative_purpose` | `text` | C | 业务字段 | 该单元承担的职责 | 该单元承担的职责 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | raw/analyzed/confirmed/archived |

约束：时间与字符范围分别成对出现；`UNIQUE(work_version_id, parent_id, unit_type_term_id, ordinal)`。

#### T12 · `kb_content.adaptation_mapping`：源稿到目标稿的映射

**大白话说明：** 这张表记录改编前后内容之间怎么对应，例如小说某章变成漫剧哪几集、哪些事件被合并或拆分。它用于追踪改编动作和判断内容是否遗漏或重复。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `source_version_id` | `uuid FK` | M | 业务字段 | 来源版本标识 | →`kb_content.work_version.id` |
| `target_version_id` | `uuid FK` | M | 业务字段 | 目标版本标识 | →`kb_content.work_version.id` |
| `source_unit_id` | `uuid FK` | C | 业务字段 | 来源单元标识 | →`kb_content.content_unit.id` |
| `target_unit_id` | `uuid FK` | C | 业务字段 | 目标单元标识 | →`kb_content.content_unit.id` |
| `source_event_id` | `uuid FK` | C | 业务字段 | 来源叙事事件标识 | 延迟外键→`kb_narrative.narrative_event.id` |
| `target_event_id` | `uuid FK` | C | 业务字段 | 目标叙事事件标识 | 延迟外键→`kb_narrative.narrative_event.id` |
| `mapping_action` | `text` | M | 业务字段 | 映射动作 | retain/delete/split/merge/reorder/character_merge/expression_transform/original_add |
| `reason` | `text` | C | 业务字段 | 产生该结果的原因 | 改编原因 |
| `confidence` | `smallint` | M | 业务字段 | 结论可信度 | 0～100 |
| `review_status` | `text` | M | 业务字段 | 人工审核状态 | ai/confirmed/edited/rejected |

约束：源端和目标端至少各有一个unit/event引用。

### 2.4 PRJ · 创作项目与故事圣经域（`kb_project`）

#### T13 · `kb_project.creative_project`：一次待生产内容项目

**大白话说明：** 这张表代表一次正在推进的内容生产项目，例如“把某小说改成60集漫剧”。它汇总项目状态、负责人、目标平台以及当前采用的配置和故事圣经版本。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.production_config`：画幅、分辨率、模型等生产参数（画幅、分辨率、模型等生产参数） |
| `project_code` | `text` | M | 业务字段 | 项目唯一业务编码 | workspace内唯一 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 项目名；可先使用工作名 |
| `content_format_term_id` | `uuid FK` | M | 业务字段 | 目标内容形态 | →`kb_governance.taxonomy_term.id`；目标内容形态 |
| `project_type` | `text` | M | 业务字段 | 项目类型 | original/adaptation/remake/experiment |
| `source_work_id` | `uuid FK` | C | 业务字段 | 改编来源作品标识 | 改编项目→`kb_content.content_work.id` |
| `target_work_id` | `uuid FK` | C | 业务字段 | 改编目标作品标识 | 形成作品后→`kb_content.content_work.id` |
| `story_core_id` | `uuid FK` | C | 业务字段 | 故事内核标识 | →`kb_content.story_core.id` |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | idea/designing/outlined/writing/review/producing/completed/archived |
| `owner_id` | `uuid` | C | 业务字段 | 项目负责人 | 项目负责人 |
| `target_platform` | `text` | C | 业务字段 | 发布平台 | 发布平台 |
| `active_profile_id` | `uuid FK` | C | 业务字段 | 当前启用配置标识 | 延迟外键→`kb_project.project_profile.id` |
| `active_bible_id` | `uuid FK` | C | 业务字段 | 当前启用故事圣经标识 | 延迟外键→`kb_project.story_bible.id` |

#### T14 · `kb_project.project_profile`：文件2“构建配置”的版本化快照

**大白话说明：** 这张表保存项目创建时选择的题材、受众、篇幅、结构和风格等配置快照。配置每次批准后不覆盖旧版，让团队知道某一版剧本究竟依据了哪套创作要求。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.ui_preferences`：一键构建、展示偏好等UI状态（一键构建、展示偏好等UI状态） |
| `project_id` | `uuid FK` | M | 业务字段 | 创作项目标识 | →`kb_project.creative_project.id` |
| `version_no` | `integer` | M | 业务字段 | 业务版本序号 | 项目内递增；历史版本只读 |
| `schema_version` | `text` | M | 业务字段 | 所用Schema版本 | 配置Schema版本 |
| `creative_direction` | `text` | C | 业务字段 | 用户的核心创意 | 用户的核心创意 |
| `protagonist_name_hint` | `text` | C | 业务字段 | 未建立角色前的名称提示 | 未建立角色前的名称提示 |
| `audience_summary` | `text` | C | 业务字段 | 受众补充描述 | 受众补充描述；分类走project_term |
| `planned_length_value` | `integer` | C | 业务字段 | 计划篇幅数值 | 预计字数/章数/集数/分钟数 |
| `planned_length_unit` | `text` | C | 业务字段 | 计划篇幅单位 | word/chapter/episode/minute |
| `structure_pattern_term_id` | `uuid FK` | C | 业务字段 | 结构模式分类项标识 | →`kb_governance.taxonomy_term.id` |
| `style_summary` | `text` | C | 业务字段 | 风格补充 | 风格补充；多选走字典 |
| `main_conflict_summary` | `text` | C | 业务字段 | 项目级核心冲突 | 项目级核心冲突 |
| `original_naming_required` | `boolean` | M | 业务字段 | 是否要求原创命名 | 默认true |
| `naming_policy` | `text` | C | 业务字段 | 禁止名称、命名语感、地域规则 | 禁止名称、命名语感、地域规则 |
| `publish_readiness` | `smallint` | M | 业务字段 | 发布准备度评分 | 0～100，由完整度规则计算 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | draft/review/approved/archived |
| `approved_at` | `timestamptz` | C | 业务字段 | 审核通过时间 | 批准时间 |

索引：`UNIQUE(project_id, version_no)`；项目当前配置由`creative_project.active_profile_id`指向，禁止覆盖已批准版本。

#### T15 · `kb_project.project_term`：项目配置版本的多选分类

**大白话说明：** 这张关联表把项目配置与多个分类选项连起来，例如同时选择都市、逆袭和快节奏。它还记录主次、偏好或禁用关系，供检索和生成时使用。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `profile_id` | `uuid FK` | M | 业务字段 | 配置档案标识 | →`kb_project.project_profile.id` |
| `term_id` | `uuid FK` | M | 业务字段 | 分类项标识 | →`kb_governance.taxonomy_term.id` |
| `role` | `text` | M | 业务字段 | 关联对象承担的角色 | primary/secondary/preferred/forbidden |
| `weight` | `numeric(5,2)` | M | 业务字段 | 业务权重 | 默认1.0，用于推荐而非客观概率 |

索引：`UNIQUE(profile_id, term_id, role)`。

#### T16 · `kb_project.project_constraint`：项目配置版本的生成约束与偏好

**大白话说明：** 这张表保存生成内容时必须遵守、尽量遵守或禁止出现的规则。规则可以来自人工、知识资产或合规政策，生成和质检阶段都会读取它。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `profile_id` | `uuid FK` | M | 业务字段 | 配置档案标识 | →`kb_project.project_profile.id` |
| `constraint_type` | `text` | M | 业务字段 | 约束类型 | required/forbidden/preferred/limit/compliance |
| `scope` | `text` | M | 业务字段 | 适用范围 | global/world/character/plot/dialogue/visual/audio |
| `rule_text` | `text` | M | 业务字段 | 人类可读规则 | 人类可读规则 |
| `structured_rule` | `jsonb` | C | 业务字段 | 机器执行条件 | 机器执行条件 |
| `priority` | `smallint` | M | 业务字段 | 处理优先级 | 1～100 |
| `constraint_source_type` | `text` | M | 业务字段 | 约束来源类型 | human/knowledge/policy/model |
| `knowledge_asset_id` | `uuid FK` | C | 业务字段 | 知识资产标识 | 延迟外键→`kb_knowledge.knowledge_asset.id` |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | active/disabled/conflicted |

#### T17 · `kb_project.design_stage_state`：11阶段AI共创状态

**大白话说明：** 这张表记录AI共创各阶段推进到了哪里，以及当前已经确认了什么结论。它主要服务产品流程，避免世界观、人物和冲突等讨论反复从头开始。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `project_id` | `uuid FK` | M | 业务字段 | 创作项目标识 | →`kb_project.creative_project.id` |
| `stage_term_id` | `uuid FK` | M | 业务字段 | 阶段分类项标识 | →`kb_governance.taxonomy_term.id` |
| `sequence_no` | `integer` | M | 业务字段 | 业务顺序号 | 阶段顺序 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | not_started/discussing/candidate/accepted/reopen |
| `decision_summary` | `text` | C | 业务字段 | 当前已接受结论 | 当前已接受结论 |
| `structured_result` | `jsonb` | C | 业务字段 | 阶段特有结果 | 阶段特有结果；确认后同步到正式业务表 |
| `conversation_ref` | `text` | C | 业务字段 | 对话或任务引用 | 对话或任务引用 |
| `accepted_at` | `timestamptz` | C | 业务字段 | 接受时间 | 接受时间 |

索引：`UNIQUE(project_id, stage_term_id)`。

#### T18 · `kb_project.story_bible`：某一版本的故事圣经

**大白话说明：** 这张表是一份版本化的故事总设定入口，汇总世界基调、核心规则和时间线等内容。人物、势力、地点和力量体系都挂在某个故事圣经版本下，保证创作口径统一。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.visual_bible`：美术、画面风格、声音基调等媒介特有设定（美术、画面风格、声音基调等媒介特有设定） |
| `project_id` | `uuid FK` | M | 业务字段 | 创作项目标识 | →`kb_project.creative_project.id` |
| `version_no` | `integer` | M | 业务字段 | 业务版本序号 | 项目内递增 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 版本名 |
| `world_tone` | `text` | C | 业务字段 | 光明、黑暗、末世、盛世等描述 | 光明、黑暗、末世、盛世等描述 |
| `core_rules_summary` | `text` | C | 业务字段 | 世界核心规则摘要 | 世界核心规则摘要 |
| `timeline_summary` | `text` | C | 业务字段 | 时间线基线 | 时间线基线 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | draft/review/approved/archived |
| `approved_at` | `timestamptz` | C | 业务字段 | 审核通过时间 | 批准时间 |

索引：`UNIQUE(project_id, version_no)`。

#### T19 · `kb_project.character`：人物

**大白话说明：** 这张表保存故事中的人物设定，包括身份、性格、目标、需求、弱点、人物弧和视觉锚点。剧本生成、人物关系分析和角色一致性质检都会使用它。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.media_traits`：声线、表演、服饰等特有字段（声线、表演、服饰等特有字段） |
| `story_bible_id` | `uuid FK` | M | 业务字段 | 故事圣经标识 | →`kb_project.story_bible.id` |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 当前正式名 |
| `role_type` | `text` | M | 业务字段 | 角色类型 | protagonist/antagonist/supporting/group |
| `gender` | `text` | C | 业务字段 | 可选且允许未知 | 可选且允许未知 |
| `age_text` | `text` | C | 业务字段 | 年龄或年龄段 | 年龄或年龄段 |
| `identity` | `text` | C | 业务字段 | 出身与社会身份 | 出身与社会身份 |
| `surface_personality` | `text` | C | 业务字段 | 表面性格 | 表面性格 |
| `inner_core` | `text` | C | 业务字段 | 真实内核 | 真实内核 |
| `surface_goal` | `text` | C | 业务字段 | 显性目标 | 显性目标 |
| `deep_need` | `text` | C | 业务字段 | 深层需求 | 深层需求 |
| `fear_or_weakness` | `text` | C | 业务字段 | 人物恐惧或弱点 | 恐惧/弱点 |
| `arc_summary` | `text` | C | 业务字段 | 人物弧 | 人物弧 |
| `visual_anchor` | `text` | C | 业务字段 | 人物视觉识别锚点 | 漫剧/视频识别锚点 |
| `is_main` | `boolean` | M | 业务字段 | 是否主角 | 默认false |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | draft/confirmed/merged/archived |

索引：`UNIQUE(story_bible_id, name) WHERE deleted_at IS NULL`。

#### T20 · `kb_project.character_relationship`：人物关系及阶段变化

**大白话说明：** 这张表记录两个人物之间是什么关系，以及关系如何随剧情变化。它能表达亲属、爱恋、师徒、敌对等关系，还能标记关系在什么内容阶段开始或结束。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_bible_id` | `uuid FK` | M | 业务字段 | 故事圣经标识 | →`kb_project.story_bible.id` |
| `from_character_id` | `uuid FK` | M | 业务字段 | 起始人物标识 | →`kb_project.character.id` |
| `to_character_id` | `uuid FK` | M | 业务字段 | 目标人物标识 | →`kb_project.character.id` |
| `relation_type` | `text` | M | 业务字段 | 亲属、爱恋、师徒、敌对等 | 亲属、爱恋、师徒、敌对等 |
| `initial_state` | `text` | C | 业务字段 | 初始关系 | 初始关系 |
| `desired_state` | `text` | C | 业务字段 | 计划变化方向 | 计划变化方向 |
| `power_balance` | `text` | C | 业务字段 | 权力位置 | 权力位置 |
| `conflict_summary` | `text` | C | 业务字段 | 关系冲突 | 关系冲突 |
| `valid_from_unit_id` | `uuid FK` | C | 业务字段 | 有效起始单元标识 | →`kb_content.content_unit.id` |
| `valid_to_unit_id` | `uuid FK` | C | 业务字段 | 有效目标单元标识 | →`kb_content.content_unit.id` |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | active/ended/hidden |

约束：两端人物不能相同。

#### T21 · `kb_project.faction`：势力与组织

**大白话说明：** 这张表保存故事中的组织、阵营、家族、公司或门派。它记录势力的目标、资源、立场和上下级结构，帮助AI理解群体冲突和权力格局。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_bible_id` | `uuid FK` | M | 业务字段 | 故事圣经标识 | →`kb_project.story_bible.id` |
| `parent_id` | `uuid FK` | C | 业务字段 | 上级记录标识 | →`kb_project.faction.id` |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 势力名称 |
| `faction_type` | `text` | M | 业务字段 | 家族、门派、公司、政府、阵营等 | 家族、门派、公司、政府、阵营等 |
| `position` | `text` | C | 业务字段 | 内容中的定位位置 | 世界中的位置 |
| `goal` | `text` | C | 业务字段 | 核心目标 | 核心目标 |
| `resources` | `text` | C | 业务字段 | 掌握资源摘要 | 掌握资源摘要 |
| `constraints` | `text` | C | 业务字段 | 限制与弱点 | 限制与弱点 |
| `stance` | `text` | C | 业务字段 | 观众态度立场 | 立场 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | active/dissolved/hidden |

人物与势力多对多首版放关联表`character_faction(character_id, faction_id, role, joined_at_unit_id, left_at_unit_id)`，四个字段均为正式列。

#### T23 · `kb_project.world_rule`：世界规则、禁忌与基本矛盾

**大白话说明：** 这张表保存世界里必须成立的规则、禁忌和例外，例如力量使用限制或社会运行规则。生成新情节前读取它，可以减少前后设定打架。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_bible_id` | `uuid FK` | M | 业务字段 | 故事圣经标识 | →`kb_project.story_bible.id` |
| `rule_type` | `text` | M | 业务字段 | 规则类型 | physical/social/power/economic/taboo/historical/narrative |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 规则名 |
| `description` | `text` | M | 业务字段 | 业务对象详细说明 | 规则内容 |
| `scope` | `text` | C | 业务字段 | 适用范围 | 生效范围 |
| `exceptions` | `text` | C | 业务字段 | 例外 | 例外 |
| `story_consequence` | `text` | C | 业务字段 | 违反后的剧情后果 | 违反后的剧情后果 |
| `priority` | `smallint` | M | 业务字段 | 处理优先级 | 1～100 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | draft/confirmed/deprecated |

#### T24 · `kb_project.location`：世界→大陆→区域→城市→地点→路线

**大白话说明：** 这张表保存世界中的大陆、区域、城市、具体地点和路线，并支持父子层级。场景设计、人物行动和空间连续性质检都可以从这里获得统一地点信息。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_bible_id` | `uuid FK` | M | 业务字段 | 故事圣经标识 | →`kb_project.story_bible.id` |
| `parent_id` | `uuid FK` | C | 业务字段 | 上级记录标识 | →`kb_project.location.id` |
| `location_type` | `text` | M | 业务字段 | 地点类型 | world/continent/region/city/place/route/secret_area |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 名称 |
| `description` | `text` | C | 业务字段 | 业务对象详细说明 | 环境与功能 |
| `controlling_faction_id` | `uuid FK` | C | 业务字段 | 控制该对象的势力标识 | →`kb_project.faction.id` |
| `story_function` | `text` | C | 业务字段 | 剧情作用 | 剧情作用 |
| `risk_level` | `smallint` | C | 业务字段 | 规则风险等级 | 0～100 |
| `coordinates` | `jsonb` | X | 业务字段 | 虚构地图坐标、几何形状 | 虚构地图坐标、几何形状 |

索引：`INDEX(parent_id)`；层级查询成为瓶颈后再引入`ltree`。

#### T25 · `kb_project.world_system`：力量、魔法、科技、职业或经济体系

**大白话说明：** 这张表定义故事中的力量、魔法、科技、职业或经济体系如何运作。它说明体系的基础、成长逻辑、代价和限制，是能力与等级设定的上层规则。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_bible_id` | `uuid FK` | M | 业务字段 | 故事圣经标识 | →`kb_project.story_bible.id` |
| `system_type_term_id` | `uuid FK` | M | 业务字段 | 体系类型分类项标识 | →`kb_governance.taxonomy_term.id` |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 体系名称 |
| `description` | `text` | C | 业务字段 | 业务对象详细说明 | 总体说明 |
| `energy_or_basis` | `text` | C | 业务字段 | 灵气、科技、规则、资源等基础 | 灵气、科技、规则、资源等基础 |
| `acquisition_method` | `text` | C | 业务字段 | 如何进入体系 | 如何进入体系 |
| `growth_logic` | `text` | C | 业务字段 | 成长路径 | 成长路径 |
| `limits_and_costs` | `text` | C | 业务字段 | 限制、代价、副作用 | 限制、代价、副作用 |
| `relation_to_world_rules` | `text` | C | 业务字段 | 与世界规则如何自洽 | 与世界规则如何自洽 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | draft/confirmed/deprecated |

#### T26 · `kb_project.world_system_level`：体系等级/境界/职业层级

**大白话说明：** 这张表保存某套体系里的具体等级、境界或职业层级。它记录顺序、进入条件、可获得能力和升级风险，方便控制角色成长速度。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `world_system_id` | `uuid FK` | M | 业务字段 | 世界体系标识 | →`kb_project.world_system.id` |
| `parent_id` | `uuid FK` | C | 业务字段 | 上级记录标识 | →`kb_project.world_system_level.id`；支持分支等级 |
| `ordinal` | `integer` | M | 业务字段 | 同级排列序号 | 层级顺序 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 境界或等级名 |
| `entry_condition` | `text` | C | 业务字段 | 进入条件 | 进入条件 |
| `capabilities` | `text` | C | 业务字段 | 可获得能力 | 可获得能力 |
| `cost_or_risk` | `text` | C | 业务字段 | 代价与风险 | 代价与风险 |

索引：`UNIQUE(world_system_id, ordinal, name)`。

#### T27 · `kb_project.character_capability`：能力、金手指、身份优势和关键外物

**大白话说明：** 这张表保存人物拥有的能力、金手指、特殊身份或关键外物。它说明能力机制、成长曲线、限制和副作用，防止角色能力忽强忽弱。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.interface_rules`：系统面板、任务、商城等细分机制（系统面板、任务、商城等细分机制） |
| `character_id` | `uuid FK` | M | 业务字段 | 人物标识 | →`kb_project.character.id` |
| `capability_type_term_id` | `uuid FK` | M | 业务字段 | 能力类型分类项标识 | →`kb_governance.taxonomy_term.id` |
| `world_system_id` | `uuid FK` | C | 业务字段 | 世界体系标识 | →`kb_project.world_system.id` |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 能力/系统/道具/身份名称 |
| `mechanism` | `text` | M | 业务字段 | 如何运作 | 如何运作 |
| `acquisition` | `text` | C | 业务字段 | 获得方式 | 获得方式 |
| `growth_curve` | `text` | C | 业务字段 | 初期强度与成长曲线 | 初期强度与成长曲线 |
| `limits` | `text` | C | 业务字段 | 使用限制 | 使用限制 |
| `cost_or_side_effect` | `text` | C | 业务字段 | 能力代价或副作用 | 代价/副作用 |
| `plot_function` | `text` | C | 业务字段 | 对主线的作用 | 对主线的作用 |
| `is_unique` | `boolean` | M | 业务字段 | 是否人物专属能力 | 默认false |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | hidden/active/lost/evolved |

#### T28 · `kb_project.world_resource`：货币、修炼资源、物品和关键道具

**大白话说明：** 这张表保存世界里的货币、材料、物品、领地和关键信息等资源。它说明稀缺度、计量单位、交换规则和控制势力，为经济与争夺情节提供依据。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.numeric_exchange`：多级货币兑换矩阵（多级货币兑换矩阵） |
| `story_bible_id` | `uuid FK` | M | 业务字段 | 故事圣经标识 | →`kb_project.story_bible.id` |
| `resource_type` | `text` | M | 业务字段 | 资源类型 | currency/material/item/artifact/information/territory |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 资源名 |
| `description` | `text` | C | 业务字段 | 业务对象详细说明 | 定义与用途 |
| `rarity` | `text` | C | 业务字段 | 稀缺度 | 稀缺度 |
| `unit_name` | `text` | C | 业务字段 | 计量单位 | 计量单位 |
| `exchange_rule` | `text` | C | 业务字段 | 资源交换规则 | 兑换/流通规则 |
| `linked_system_id` | `uuid FK` | C | 业务字段 | 关联世界体系标识 | →`kb_project.world_system.id` |
| `controlling_faction_id` | `uuid FK` | C | 业务字段 | 控制该对象的势力标识 | →`kb_project.faction.id` |
| `story_function` | `text` | C | 业务字段 | 冲突、成长或身份作用 | 冲突、成长或身份作用 |

### 2.5 NAR · 叙事与表达域（`kb_narrative`）

#### T29 · `kb_narrative.storyline`：主线、支线和人物线

**大白话说明：** 这张表保存主线、支线或人物线的目标、起点、终点和优先级。它帮助系统在大量事件中看清每条故事线是否持续推进。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_core_id` | `uuid FK` | M | 业务字段 | 故事内核标识 | →`kb_content.story_core.id` |
| `story_bible_id` | `uuid FK` | C | 业务字段 | 故事圣经标识 | →`kb_project.story_bible.id` |
| `line_type` | `text` | M | 业务字段 | 线类型 | main/sub/character/romance/mystery/growth |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 线索名称 |
| `goal` | `text` | C | 业务字段 | 目标 | 目标 |
| `initial_state` | `text` | C | 业务字段 | 起点 | 起点 |
| `final_state` | `text` | C | 业务字段 | 终点 | 终点 |
| `priority` | `smallint` | M | 业务字段 | 处理优先级 | 1～100 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | planned/active/resolved/abandoned |

#### T30 · `kb_narrative.narrative_event`：章节与剧集之间的最小改编桥梁

**大白话说明：** 这张表保存推动故事发生变化的关键事件，是章节、剧集和不同媒介之间的共同桥梁。事件记录目标、阻碍、行动、结果、代价和状态变化。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_core_id` | `uuid FK` | M | 业务字段 | 故事内核标识 | →`kb_content.story_core.id` |
| `work_version_id` | `uuid FK` | C | 业务字段 | 作品版本标识 | →`kb_content.work_version.id`；分析具体版本时使用 |
| `primary_unit_id` | `uuid FK` | C | 业务字段 | 主要单元标识 | →`kb_content.content_unit.id` |
| `storyline_id` | `uuid FK` | C | 业务字段 | 故事线标识 | →`kb_narrative.storyline.id` |
| `event_code` | `text` | M | 业务字段 | 故事内稳定编码 | 故事内稳定编码 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 事件名 |
| `goal` | `text` | C | 业务字段 | 参与者目标 | 参与者目标 |
| `obstacle` | `text` | C | 业务字段 | 阻碍 | 阻碍 |
| `action` | `text` | C | 业务字段 | 关键行为 | 关键行为 |
| `result` | `text` | C | 业务字段 | 处理结果 | 直接结果 |
| `state_change` | `text` | C | 业务字段 | 状态变化 | 人物/关系/资源/信息变化 |
| `stakes` | `text` | C | 业务字段 | 赌注 | 赌注 |
| `information_gain` | `text` | C | 业务字段 | 信息增量 | 信息增量 |
| `emotional_change` | `text` | C | 业务字段 | 情绪变化 | 情绪变化 |
| `causal_order` | `integer` | C | 业务字段 | 故事因果顺序 | 故事因果顺序 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | raw/inferred/confirmed/planned/removed |

参与者通过`event_character(event_id, character_id, role, goal, state_before, state_after)`关联；`event_id + character_id + role`唯一。

#### T32 · `kb_narrative.conflict`：冲突对象

**大白话说明：** 这张表把一个可持续发展的冲突单独记录下来，包括冲突双方、赌注、升级路径和解决方式。它用于检查剧情是否有足够张力，以及冲突是否得到合理收束。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_core_id` | `uuid FK` | M | 业务字段 | 故事内核标识 | →`kb_content.story_core.id` |
| `event_id` | `uuid FK` | C | 业务字段 | 叙事事件标识 | →`kb_narrative.narrative_event.id` |
| `conflict_type` | `text` | M | 业务字段 | 冲突类型 | person/person_self/system/society/nature/value/resource |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 冲突名 |
| `side_a` | `text` | M | 业务字段 | 一方诉求 | 一方诉求 |
| `side_b` | `text` | M | 业务字段 | 另一方诉求 | 另一方诉求 |
| `stakes` | `text` | C | 业务字段 | 失败代价 | 失败代价 |
| `escalation_path` | `text` | C | 业务字段 | 升级方式 | 升级方式 |
| `resolution` | `text` | C | 业务字段 | 解决方式 | 解决方式 |
| `intensity` | `smallint` | C | 业务字段 | 冲突强度评分 | 0～100，分析值需标来源 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | planned/active/resolved/abandoned |

#### T33 · `kb_narrative.narrative_device`：钩子、反转、爽点、悬念、伏笔与回收

**大白话说明：** 这张表保存钩子、反转、爽点、悬念、伏笔和回收等叙事装置。它记录装置何时铺设、何时兑现和预期效果，方便控制每集节奏。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `story_core_id` | `uuid FK` | M | 业务字段 | 故事内核标识 | →`kb_content.story_core.id` |
| `device_type_term_id` | `uuid FK` | M | 业务字段 | 叙事装置类型分类项标识 | →`kb_governance.taxonomy_term.id` |
| `setup_event_id` | `uuid FK` | C | 业务字段 | 铺设事件 | →`kb_narrative.narrative_event.id`；铺设事件 |
| `payoff_event_id` | `uuid FK` | C | 业务字段 | 回收事件标识 | →`kb_narrative.narrative_event.id`；回收/兑现事件 |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 名称 |
| `description` | `text` | M | 业务字段 | 业务对象详细说明 | 内容 |
| `expected_effect` | `text` | C | 业务字段 | 期待、焦虑、爽感等 | 期待、焦虑、爽感等 |
| `setup_requirements` | `text` | C | 业务字段 | 生效条件 | 生效条件 |
| `failure_risk` | `text` | C | 业务字段 | 失效风险 | 失效风险 |
| `strength` | `smallint` | C | 业务字段 | 关系或证据强度评分 | 0～100 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | planned/set/paid_off/abandoned |

#### T34 · `kb_narrative.creative_material`：可独立调用的创作素材

**大白话说明：** 这张表保存可以被单独检索和复用的台词、金句、段子、梗、桥段或视听动作。它既可以来自优秀样本，也可以由团队沉淀后供新项目调用。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `material_type_term_id` | `uuid FK` | M | 业务字段 | 创作素材类型分类项标识 | →`kb_governance.taxonomy_term.id` |
| `title` | `text` | M | 业务字段 | 业务对象标题 | 素材名 |
| `content_text` | `text` | C | 业务字段 | 台词、金句、梗等文本 | 台词、金句、梗等文本 |
| `media_asset_id` | `uuid FK` | C | 业务字段 | 媒体资产标识 | 视觉/声音素材→`kb_source.raw_asset.id` |
| `source_unit_id` | `uuid FK` | C | 业务字段 | 来源单元标识 | →`kb_content.content_unit.id`；独立采集可空 |
| `source_event_id` | `uuid FK` | C | 业务字段 | 来源叙事事件标识 | →`kb_narrative.narrative_event.id` |
| `emotion` | `text` | C | 业务字段 | 主要情绪 | 主要情绪 |
| `mechanism` | `text` | C | 业务字段 | 为什么有效 | 为什么有效 |
| `applicable_context` | `text` | C | 业务字段 | 使用场景 | 使用场景 |
| `rewrite_variables` | `jsonb` | C | 业务字段 | 可替换变量，结构稳定但内容多变 | 可替换变量，结构稳定但内容多变 |
| `usage_risk` | `text` | C | 业务字段 | 抄袭、俗套、语境等风险 | 抄袭、俗套、语境等风险 |
| `maturity_status` | `text` | M | 业务字段 | 成熟度状态 | raw/deduplicated/analyzed/validated/retired |

分类多选通过`material_term(material_id, term_id, role)`关联。

### 2.6 AUD · 观众反馈域（`kb_audience`）

#### T36 · `kb_audience.audience_comment`：评论、弹幕与用户原话

**大白话说明：** 这张表保存观众的原始评论、弹幕或反馈话术，同时记录平台、时间和互动量。它保留用户原话，是后续分析观众需求的事实基础。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.platform_fields`：平台特有互动字段（平台特有互动字段） |
| `source_id` | `uuid FK` | M | 业务字段 | 内容来源标识 | →`kb_source.source.id` |
| `work_id` | `uuid FK` | M | 业务字段 | 内容作品标识 | →`kb_content.content_work.id` |
| `platform_comment_id` | `text` | C | 业务字段 | 平台原始评论标识 | 平台评论ID |
| `parent_comment_id` | `uuid FK` | C | 业务字段 | 上级评论标识 | →`kb_audience.audience_comment.id` |
| `comment_type` | `text` | M | 业务字段 | 评论类型 | comment/reply/danmaku/post/interview |
| `raw_text` | `text` | M | 业务字段 | 原文 | 原文 |
| `anonymous_user_key` | `text` | C | 业务字段 | 匿名化用户键 | 匿名化用户键 |
| `published_at` | `timestamptz` | C | 业务字段 | 发布时间 | 发布时间 |
| `like_count` | `bigint` | C | 业务字段 | 评论点赞数 | >=0 |
| `reply_count` | `bigint` | C | 业务字段 | 评论回复数 | >=0 |
| `deleted_status` | `text` | M | 业务字段 | 平台评论删除状态 | active/deleted/unavailable |
| `collection_batch` | `text` | M | 业务字段 | 采集批次 | 采集批次 |

索引：`UNIQUE(source_id, platform_comment_id) WHERE platform_comment_id IS NOT NULL`、`INDEX(work_id, published_at)`。

#### T37 · `kb_audience.comment_anchor`：评论对应的内容位置

**大白话说明：** 这张表说明一条评论具体在评价哪部作品、哪个内容单元、事件、人物或素材。没有这层定位，评论就只能停留在泛泛的好坏评价。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `comment_id` | `uuid FK` | M | 业务字段 | 评论标识 | →`kb_audience.audience_comment.id` |
| `content_unit_id` | `uuid FK` | C | 业务字段 | 内容单元标识 | →`kb_content.content_unit.id` |
| `event_id` | `uuid FK` | C | 业务字段 | 叙事事件标识 | →`kb_narrative.narrative_event.id` |
| `character_id` | `uuid FK` | C | 业务字段 | 人物标识 | →`kb_project.character.id` |
| `material_id` | `uuid FK` | C | 业务字段 | 创作素材标识 | →`kb_narrative.creative_material.id` |
| `start_ms` | `bigint` | C | 业务字段 | 开始毫秒 | 弹幕/视频时间码 |
| `anchor_method` | `text` | M | 业务字段 | 锚定方式 | explicit/timecode/semantic/ai/manual |
| `confidence` | `smallint` | M | 业务字段 | 结论可信度 | 0～100 |
| `review_status` | `text` | M | 业务字段 | 人工审核状态 | ai/confirmed/edited/rejected |

约束：至少一个目标字段非空。

#### T38 · `kb_audience.audience_signal`：同类评论聚类信号

**大白话说明：** 这张表把大量相似评论聚成一个可统计的观众信号，例如“开头慢”或“反派太弱”。它保存样本数、平台覆盖和趋势方向，避免被单条高赞评论误导。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `work_id` | `uuid FK` | C | 业务字段 | 内容作品标识 | 单作品信号→`kb_content.content_work.id` |
| `signal_scope` | `text` | M | 业务字段 | 信号范围 | work/cross_work/platform/project |
| `name` | `text` | M | 业务字段 | 业务对象名称 | 信号名称 |
| `summary` | `text` | M | 业务字段 | 业务对象摘要 | 观众表达了什么 |
| `emotion` | `text` | C | 业务字段 | 情绪 | 情绪 |
| `stance` | `text` | C | 业务字段 | 观众态度立场 | 支持/反对/期待等 |
| `sample_count` | `integer` | M | 业务字段 | 去重后样本量 | 去重后样本量 |
| `platform_count` | `integer` | M | 业务字段 | 涉及平台数 | 涉及平台数 |
| `trend_direction` | `text` | C | 业务字段 | 趋势方向 | rising/stable/falling/unknown |
| `creative_value` | `smallint` | M | 业务字段 | 创作价值评分 | 0～100 |
| `representativeness` | `smallint` | M | 业务字段 | 样本代表性评分 | 0～100，必须与创作价值分开 |
| `quality_risk` | `text` | C | 业务字段 | 水军、控评、偏差等 | 水军、控评、偏差等 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | candidate/validated/rejected/expired |

评论通过`signal_comment(signal_id, comment_id, similarity, is_representative)`关联。

#### T40 · `kb_audience.audience_insight`：可调用的观众洞察

**大白话说明：** 这张表把多个观众信号提炼成可用于创作的洞察，例如观众真正期待什么、哪里存在创作机会或风险。它比评论更抽象，但仍保留适用人群、时效和证据。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `title` | `text` | M | 业务字段 | 业务对象标题 | 洞察标题 |
| `conclusion` | `text` | M | 业务字段 | 可验证结论 | 可验证结论 |
| `audience_context` | `jsonb` | C | 业务字段 | 适用人群与情境 | 结构化保存人群、平台、场景和观看情境 |
| `emotion_or_need` | `text` | C | 业务字段 | 观众情绪或需求 | 情绪/需求 |
| `unmet_expectation` | `text` | C | 业务字段 | 未满足期待 | 未满足期待 |
| `creative_opportunity` | `text` | C | 业务字段 | 创作机会 | 创作机会 |
| `creative_risk` | `text` | C | 业务字段 | 创作风险 | 创作风险 |
| `behavior_support` | `text` | C | 业务字段 | 行为数据印证摘要 | 行为数据印证摘要 |
| `counter_evidence` | `text` | C | 业务字段 | 反向证据 | 反例/反证 |
| `confidence` | `smallint` | M | 业务字段 | 结论可信度 | 0～100 |
| `representativeness` | `smallint` | M | 业务字段 | 样本代表性评分 | 0～100 |
| `review_status` | `text` | M | 业务字段 | 人工审核状态 | ai/confirmed/edited/rejected |
| `valid_from` | `date` | C | 业务字段 | 时效开始 | 时效开始 |
| `valid_until` | `date` | C | 业务字段 | 时效结束 | 时效结束 |

信号通过`insight_signal(audience_insight_id, signal_id, evidence_role)`关联。

#### T42 · `kb_audience.metric_observation`：榜单、留存、播放、订阅等事实

**大白话说明：** 这张表保存播放、留存、订阅、榜单等可量化事实，并记录统计时间窗口和指标口径。它用于验证评论洞察和知识规律是否真的反映市场结果。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `source_id` | `uuid FK` | M | 业务字段 | 内容来源标识 | →`kb_source.source.id` |
| `work_id` | `uuid FK` | C | 业务字段 | 内容作品标识 | →`kb_content.content_work.id` |
| `content_unit_id` | `uuid FK` | C | 业务字段 | 内容单元标识 | →`kb_content.content_unit.id` |
| `metric_code` | `text` | M | 业务字段 | 指标稳定编码 | 指标稳定编码 |
| `metric_value` | `numeric` | M | 业务字段 | 原值 | 原值 |
| `metric_unit` | `text` | M | 业务字段 | 指标单元 | count/percent/second/rank/currency |
| `observed_at` | `timestamptz` | M | 业务字段 | 观察时间 | 观察时间 |
| `window_start` | `timestamptz` | C | 业务字段 | 统计窗口开始时间 | 指标统计区间的起点 |
| `window_end` | `timestamptz` | C | 业务字段 | 统计窗口结束时间 | 指标统计区间的终点 |
| `definition` | `text` | M | 业务字段 | 概念定义与语义边界 | 指标口径，防止跨平台误比 |
| `quality_status` | `text` | M | 业务字段 | 质量状态 | raw/validated/questionable |

索引：`INDEX(metric_code, observed_at)`、`INDEX(work_id, metric_code)`。

### 2.7 KNW · 分析、知识与调用域（`kb_knowledge`）

#### T43 · `kb_knowledge.analysis_run`：一次可复现的解析任务

**大白话说明：** 这张表记录一次AI解析任务用了什么输入、模型、Prompt、参数和Schema版本，以及运行成本和结果状态。出现错误或结论争议时，可以据此完整复现。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `subject_type` | `text` | M | 业务字段 | 主体类型 | work/version/unit/comment/signal/project |
| `subject_id` | `uuid` | M | 业务字段 | 被描述业务对象标识 | 由服务层校验目标存在 |
| `analysis_type` | `text` | M | 业务字段 | 分析类型 | video/text/world/audience/knowledge_candidate/schema_mapping |
| `input_asset_ids` | `uuid[]` | C | 业务字段 | 输入资产标识集合 | 输入资产ID集合 |
| `schema_version` | `text` | M | 业务字段 | 所用Schema版本 | 输出Schema版本 |
| `model_provider` | `text` | M | 业务字段 | 模型服务提供方 | 模型供应方 |
| `model_id` | `text` | M | 业务字段 | 所用模型标识 | 模型ID |
| `prompt_version` | `text` | M | 业务字段 | 所用提示词版本 | Prompt版本 |
| `parameters` | `jsonb` | M | 业务字段 | 采样、帧数、温度等 | 采样、帧数、温度等 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | queued/running/completed/failed/cancelled |
| `started_at` | `timestamptz` | C | 业务字段 | 开始时间 | 开始时间 |
| `finished_at` | `timestamptz` | C | 业务字段 | 结束时间 | 结束时间 |
| `input_tokens` | `bigint` | C | 业务字段 | 输入Token数量 | 输入Token |
| `output_tokens` | `bigint` | C | 业务字段 | 输出Token数量 | 输出Token |
| `cost_amount` | `numeric(14,6)` | C | 业务字段 | 成本 | 成本 |
| `latency_ms` | `bigint` | C | 业务字段 | 总耗时 | 总耗时 |
| `error_code` | `text` | C | 业务字段 | 失败码 | 失败码 |
| `error_summary` | `text` | C | 业务字段 | 脱敏错误摘要 | 脱敏错误摘要 |
| `raw_output_asset_id` | `uuid FK` | C | 业务字段 | 原始模型响应资产标识 | 原始响应→`kb_source.raw_asset.id` |

索引：`INDEX(subject_type, subject_id, created_at DESC)`、`INDEX(status, created_at)`。

#### T44 · `kb_knowledge.analysis_assertion`：字段级AI结论与状态

**大白话说明：** 这张表保存AI对某个对象某个字段给出的具体结论、置信度和审核状态。模型原值、人工修改值和被替代版本都保留，避免直接覆盖事实。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `analysis_run_id` | `uuid FK` | M | 业务字段 | 分析任务标识 | →`kb_knowledge.analysis_run.id` |
| `subject_type` | `text` | M | 业务字段 | 被描述对象类型 | 被描述对象类型 |
| `subject_id` | `uuid` | M | 业务字段 | 被描述业务对象标识 | 被描述对象ID |
| `field_path` | `text` | M | 业务字段 | 断言对应字段路径 | 如character.arc_summary或video.first_30s_hook |
| `value_json` | `jsonb` | M | 业务字段 | 结论值，保持原类型 | 结论值，保持原类型 |
| `summary` | `text` | C | 业务字段 | 业务对象摘要 | 人类可读解释 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | known/ai/confirmed/edited/rejected/unknown/not_applicable |
| `confidence` | `smallint` | M | 业务字段 | 结论可信度 | 0～100 |
| `applicability` | `text` | C | 业务字段 | 适用场景 | 适用场景 |
| `boundary` | `text` | C | 业务字段 | 失效边界 | 失效边界 |
| `reviewed_by` | `uuid` | C | 业务字段 | 审核人标识 | 审核人 |
| `reviewed_at` | `timestamptz` | C | 业务字段 | 人工审核时间 | 审核时间 |
| `supersedes_id` | `uuid FK` | C | 业务字段 | 被替代结论 | →`kb_knowledge.analysis_assertion.id`；被替代结论 |

索引：`INDEX(subject_type, subject_id, field_path)`、`INDEX(status, confidence)`。

证据通过`assertion_evidence(assertion_id, evidence_ref_id, evidence_role, weight)`关联；`evidence_role`为`support/counter/context`。

#### T46 · `kb_knowledge.knowledge_asset`：可迁移、可调用的知识单元

**大白话说明：** 这张表保存已经提炼、可跨项目调用的知识，例如规律、规则、模板、案例和禁忌。它不仅写结论，还保存为什么有效、适用条件、边界和反例。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本；本表约定路径：`extra.prompt_examples`：示例Prompt，不作为知识本体（示例Prompt，不作为知识本体） |
| `asset_type` | `text` | M | 业务字段 | 资产类型 | rule/template/case/counterexample/audience_insight/adaptation_method/quality_rule |
| `title` | `text` | M | 业务字段 | 业务对象标题 | 知识标题 |
| `insight` | `text` | M | 业务字段 | 一句话规律 | 一句话规律 |
| `mechanism` | `text` | C | 业务字段 | 机制 | 为什么有效/无效，发布前必填 |
| `conditions` | `jsonb` | C | 业务字段 | 适用条件数组 | 适用条件数组 |
| `variables` | `jsonb` | C | 业务字段 | 可迁移变量 | 可迁移变量 |
| `application` | `jsonb` | C | 业务字段 | 适用任务、触发时机和调用方式 | 适用任务、触发时机和调用方式 |
| `boundaries` | `jsonb` | C | 业务字段 | 失效边界与风险 | 失效边界与风险 |
| `counterexamples` | `jsonb` | C | 业务字段 | 反例摘要 | 反例摘要；正式证据仍走关联表 |
| `audience_context` | `jsonb` | C | 业务字段 | 适用人群与情境 | 适用人群与情境 |
| `creative_value` | `smallint` | M | 业务字段 | 创作价值评分 | 0～100 |
| `representativeness` | `smallint` | C | 业务字段 | 样本代表性评分 | 仅观众型资产需要 |
| `confidence` | `smallint` | M | 业务字段 | 结论可信度 | 0～100 |
| `review_status` | `text` | M | 业务字段 | 人工审核状态 | candidate/confirmed/edited/rejected/retired |
| `version_no` | `integer` | M | 业务字段 | 业务版本序号 | 同知识链递增 |
| `parent_asset_id` | `uuid FK` | C | 业务字段 | 上一版本或上位知识 | →`kb_knowledge.knowledge_asset.id`；上一版本或上位知识 |
| `valid_from` | `date` | C | 业务字段 | 生效时间 | 生效时间 |
| `valid_until` | `date` | C | 业务字段 | 失效时间 | 失效时间 |

索引：`INDEX(asset_type, review_status, confidence DESC)`；分类通过`knowledge_asset_term(knowledge_asset_id, term_id, role)`关联。

#### T48 · `kb_knowledge.knowledge_evidence`：知识与证据

**大白话说明：** 这张表连接知识资产与原始证据、AI断言或观众洞察。它回答“这条知识凭什么成立”，是知识审核和可信度计算的依据。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `knowledge_asset_id` | `uuid FK` | M | 业务字段 | 知识资产标识 | →`kb_knowledge.knowledge_asset.id` |
| `evidence_ref_id` | `uuid FK` | C | 业务字段 | 证据引用标识 | →`kb_source.evidence_ref.id` |
| `assertion_id` | `uuid FK` | C | 业务字段 | 断言标识 | →`kb_knowledge.analysis_assertion.id` |
| `audience_insight_id` | `uuid FK` | C | 业务字段 | 观众洞察标识 | →`kb_audience.audience_insight.id` |
| `evidence_role` | `text` | M | 业务字段 | 证据角色 | support/counter/example/context/validation |
| `weight` | `numeric(5,2)` | M | 业务字段 | 业务权重 | 默认1.0 |
| `note` | `text` | C | 业务字段 | 补充说明 | 证明关系说明 |

约束：三个证据来源至少一个非空。

#### T49 · `kb_knowledge.knowledge_relation`：知识网络

**大白话说明：** 这张表记录知识资产之间的依赖、互补、冲突、上下位或相似关系。调用知识时可以沿这些关系补充前置规则或排除矛盾建议。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `from_asset_id` | `uuid FK` | M | 业务字段 | 起始资产标识 | →`kb_knowledge.knowledge_asset.id` |
| `to_asset_id` | `uuid FK` | M | 业务字段 | 目标资产标识 | →`kb_knowledge.knowledge_asset.id` |
| `relation_type` | `text` | M | 业务字段 | 关系类型 | requires/complements/conflicts/generalizes/specializes/derived_from/similar_to |
| `strength` | `smallint` | M | 业务字段 | 关系或证据强度评分 | 0～100 |
| `reason` | `text` | C | 业务字段 | 产生该结果的原因 | 关系依据 |
| `review_status` | `text` | M | 业务字段 | 人工审核状态 | ai/confirmed/rejected |

#### T50 · `kb_knowledge.knowledge_embedding`：知识向量版本

**大白话说明：** 这张表保存知识资产在不同向量模型和版本下生成的向量。语义检索先用它找到意思相近的知识，再结合分类和规则做筛选。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `knowledge_asset_id` | `uuid FK` | M | 业务字段 | 知识资产标识 | →`kb_knowledge.knowledge_asset.id` |
| `embedding_model` | `text` | M | 业务字段 | 向量模型标识 | 模型ID |
| `embedding_version` | `text` | M | 业务字段 | 处理版本 | 处理版本 |
| `content_hash` | `text` | M | 业务字段 | 内容完整性哈希 | 被向量化文本hash |
| `dimensions` | `integer` | M | 业务字段 | 向量维度 | 向量维度 |
| `embedding` | `vector` | M | 业务字段 | 知识内容向量 | 建库时按选定模型固定维度，如vector(1536) |
| `is_active` | `boolean` | M | 业务字段 | 是否当前有效向量 | 默认true |

索引：`UNIQUE(knowledge_asset_id, embedding_model, embedding_version)`；每个生产维度单独建立HNSW/IVFFlat索引。

#### T51 · `kb_knowledge.knowledge_usage`：一次知识调用

**大白话说明：** 这张表记录一次创作任务检索并编译知识上下文的全过程。它保存用户意图、查询、约束、最终上下文和生成结果引用，便于复盘知识是否用对。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `project_id` | `uuid FK` | M | 业务字段 | 创作项目标识 | →`kb_project.creative_project.id` |
| `task_type` | `text` | M | 业务字段 | 知识调用任务类型 | topic/character/world/outline/episode/dialogue/storyboard/review |
| `consumer` | `text` | M | 业务字段 | 知识调用方 | 用户、编剧Agent、导演Agent、质检Agent等 |
| `query_text` | `text` | M | 业务字段 | 原始任务 | 原始任务 |
| `intent_json` | `jsonb` | M | 业务字段 | 受控意图解析结果 | 受控意图解析结果 |
| `compiled_context` | `text` | C | 业务字段 | 编译后的模型上下文 | 编译后的Context |
| `compiled_constraints` | `jsonb` | C | 业务字段 | 约束 | 约束 |
| `compiled_evaluation` | `jsonb` | C | 业务字段 | 评价规则 | 评价规则 |
| `output_ref` | `text` | C | 业务字段 | 生成结果或版本引用 | 生成结果或版本引用 |
| `status` | `text` | M | 业务字段 | 业务对象当前状态 | retrieved/compiled/used/failed |
| `token_count` | `integer` | C | 业务字段 | 知识上下文Token数量 | 知识占用Token |

召回明细通过`usage_asset(usage_id, knowledge_asset_id, rank, score, selection_reason, adopted, rewrite_degree)`关联。

#### T53 · `kb_knowledge.production_feedback`：人工与市场结果回流

**大白话说明：** 这张表保存人工评分、采用、改写、拒绝、质量检查和市场指标等生产结果。反馈会回流到知识资产，用来调整置信度、适用条件和版本。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `id` | `uuid PK` | M | 通用字段 | 记录唯一标识 | 默认`gen_random_uuid()` |
| `workspace_id` | `uuid FK` | M | 通用字段 | 所属工作空间标识 | →`kb_governance.workspace.id`；`workspace`表自身不包含此字段 |
| `created_at` | `timestamptz` | M | 通用字段 | 记录创建时间 | 默认`now()`，创建后不可改写 |
| `updated_at` | `timestamptz` | M | 通用字段 | 记录最后更新时间 | 默认`now()`，每次更新时同步刷新 |
| `created_by` | `uuid` | C | 通用字段 | 记录创建人标识 | 为空表示系统任务或历史导入创建 |
| `updated_by` | `uuid` | C | 通用字段 | 记录最后更新人标识 | 为空表示系统任务或历史导入更新 |
| `deleted_at` | `timestamptz` | C | 通用字段 | 记录软删除时间 | 非空表示已软删除；业务查询默认排除 |
| `extra` | `jsonb` | X | 通用字段 | 未稳定扩展属性 | 默认`{}`；不得保存正式列的镜像副本 |
| `project_id` | `uuid FK` | M | 业务字段 | 创作项目标识 | →`kb_project.creative_project.id` |
| `usage_id` | `uuid FK` | C | 业务字段 | 知识调用标识 | →`kb_knowledge.knowledge_usage.id` |
| `target_type` | `text` | M | 业务字段 | 目标类型 | knowledge/project/work/version/unit/output |
| `target_id` | `uuid` | M | 业务字段 | 被反馈对象 | 被反馈对象 |
| `feedback_type` | `text` | M | 业务字段 | 反馈类型 | human_rating/adopt/edit/reject/quality_result/market_metric/comment_validation |
| `score` | `numeric(6,2)` | C | 业务字段 | 业务评分 | 分数，必须配口径 |
| `decision` | `text` | C | 业务字段 | 决策 | 采用/改写/拒绝 |
| `comment` | `text` | C | 业务字段 | 人工说明 | 人工说明 |
| `metric_observation_id` | `uuid FK` | C | 业务字段 | 指标观测记录标识 | →`kb_audience.metric_observation.id` |
| `suggested_update` | `jsonb` | C | 业务字段 | 对知识置信度、条件和边界的建议 | 对知识置信度、条件和边界的建议 |
| `review_status` | `text` | M | 业务字段 | 人工审核状态 | raw/reviewed/applied/rejected |

### 2.8 多对多关联表

以下关联表采用业务外键复合主键，不单独设置`id`和`workspace_id`；所属工作空间由两端主表确定。若后续需要独立审核、软删除或历史版本，再升级为带通用字段的业务主表。

#### T22 · `kb_project.character_faction`：人物与势力成员关系

**大白话说明：** 这张关联表说明某个人物属于哪个势力、在里面担任什么身份，以及何时加入或离开。它把人物线和势力线连接起来。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `character_id` | `uuid FK` | M | 复合主键字段 | 人物标识 | →`kb_project.character.id`；复合主键组成字段 |
| `faction_id` | `uuid FK` | M | 复合主键字段 | 势力或组织标识 | →`kb_project.faction.id`；复合主键组成字段 |
| `role` | `text` | M | 业务字段 | 人物在势力中的身份 | 如首领、成员、卧底、盟友 |
| `joined_at_unit_id` | `uuid FK` | C | 业务字段 | 加入势力时的内容单元标识 | →`kb_content.content_unit.id` |
| `left_at_unit_id` | `uuid FK` | C | 业务字段 | 离开势力时的内容单元标识 | →`kb_content.content_unit.id` |

#### T31 · `kb_narrative.event_character`：事件参与者与前后状态

**大白话说明：** 这张关联表记录哪些人物参加了某个事件、各自扮演什么角色，以及事件前后发生了什么变化。它让事件不只是摘要，还能落到具体人物行动。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `event_id` | `uuid FK` | M | 复合主键字段 | 叙事事件标识 | →`kb_narrative.narrative_event.id`；复合主键组成字段 |
| `character_id` | `uuid FK` | M | 复合主键字段 | 人物标识 | →`kb_project.character.id`；复合主键组成字段 |
| `role` | `text` | M | 业务字段 | 人物在事件中的参与角色 | 如发起者、阻碍者、受益者、见证者 |
| `goal` | `text` | C | 业务字段 | 人物在事件中的目标 | 只描述本事件内目标，不替代人物长期目标 |
| `state_before` | `text` | C | 业务字段 | 人物进入事件前的状态 | 用于比较事件造成的变化 |
| `state_after` | `text` | C | 业务字段 | 人物离开事件后的状态 | 应与事件结果和状态变化一致 |

#### T35 · `kb_narrative.material_term`：创作素材多选分类

**大白话说明：** 这张关联表给创作素材挂上题材、风格、场景和用途等分类。分类后，系统才能在具体创作任务中快速找到合适素材。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `material_id` | `uuid FK` | M | 复合主键字段 | 创作素材标识 | →`kb_narrative.creative_material.id`；复合主键组成字段 |
| `term_id` | `uuid FK` | M | 复合主键字段 | 分类项标识 | →`kb_governance.taxonomy_term.id`；复合主键组成字段 |
| `role` | `text` | M | 业务字段 | 分类项对素材的作用 | 如主分类、次分类、适用、禁用 |

#### T39 · `kb_audience.signal_comment`：观众信号与评论样本

**大白话说明：** 这张关联表记录一个观众信号由哪些原始评论组成，以及哪些评论最有代表性。产品人员可以从聚类结论直接下钻查看原话。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `signal_id` | `uuid FK` | M | 复合主键字段 | 观众信号标识 | →`kb_audience.audience_signal.id`；复合主键组成字段 |
| `comment_id` | `uuid FK` | M | 复合主键字段 | 观众评论标识 | →`kb_audience.audience_comment.id`；复合主键组成字段 |
| `similarity` | `numeric` | C | 业务字段 | 评论与信号簇的相似度 | 取值范围由聚类模型统一定义 |
| `is_representative` | `boolean` | M | 业务字段 | 是否为代表性评论样本 | 代表样本用于洞察解释，不等同于高赞评论 |

#### T41 · `kb_audience.insight_signal`：洞察与信号证据

**大白话说明：** 这张关联表说明某条观众洞察由哪些信号支持、反驳或补充。它让洞察的形成过程可以复核，而不是只保存一句模型结论。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `audience_insight_id` | `uuid FK` | M | 复合主键字段 | 观众洞察标识 | →`kb_audience.audience_insight.id`；复合主键组成字段 |
| `signal_id` | `uuid FK` | M | 复合主键字段 | 观众信号标识 | →`kb_audience.audience_signal.id`；复合主键组成字段 |
| `evidence_role` | `text` | M | 业务字段 | 信号对洞察的证据作用 | support/counter/context |

#### T45 · `kb_knowledge.assertion_evidence`：AI断言与证据

**大白话说明：** 这张关联表把AI字段结论与支撑或反驳它的原文证据连接起来，并记录证据权重。审核人员可以据此判断结论是否可信。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `assertion_id` | `uuid FK` | M | 复合主键字段 | AI字段断言标识 | →`kb_knowledge.analysis_assertion.id`；复合主键组成字段 |
| `evidence_ref_id` | `uuid FK` | M | 复合主键字段 | 证据引用标识 | →`kb_source.evidence_ref.id`；复合主键组成字段 |
| `evidence_role` | `text` | M | 业务字段 | 证据对断言的作用 | support/counter/context |
| `weight` | `numeric(5,2)` | M | 业务字段 | 证据在断言中的权重 | 同一断言下用于证据排序与汇总 |

#### T47 · `kb_knowledge.knowledge_asset_term`：知识资产多选分类

**大白话说明：** 这张关联表给知识资产挂上题材、受众、结构、任务和适用范围等分类。检索系统依靠这些分类筛掉不适合当前项目的知识。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `knowledge_asset_id` | `uuid FK` | M | 复合主键字段 | 知识资产标识 | →`kb_knowledge.knowledge_asset.id`；复合主键组成字段 |
| `term_id` | `uuid FK` | M | 复合主键字段 | 分类项标识 | →`kb_governance.taxonomy_term.id`；复合主键组成字段 |
| `role` | `text` | M | 业务字段 | 分类项对知识资产的作用 | 如主分类、适用条件、禁用条件 |

#### T52 · `kb_knowledge.usage_asset`：一次调用的知识召回明细

**大白话说明：** 这张关联表记录一次知识调用具体召回了哪些知识、排序和分数如何、最终有没有采用以及改写了多少。它用于评估每条知识的实际价值。

| 字段 | 类型 | 级别 | 字段归类 | 中文释义 | 说明/约束 |
|---|---|---|---|---|---|
| `usage_id` | `uuid FK` | M | 复合主键字段 | 知识调用标识 | →`kb_knowledge.knowledge_usage.id`；复合主键组成字段 |
| `knowledge_asset_id` | `uuid FK` | M | 复合主键字段 | 被召回知识资产标识 | →`kb_knowledge.knowledge_asset.id`；复合主键组成字段 |
| `rank` | `integer` | M | 业务字段 | 知识资产召回排序 | 从1开始，同一次调用内不重复 |
| `score` | `numeric` | M | 业务字段 | 知识资产召回分数 | 保留召回算法原始分数及口径 |
| `selection_reason` | `text` | C | 业务字段 | 选择该知识资产的原因 | 说明与任务、条件和约束的匹配关系 |
| `adopted` | `boolean` | M | 业务字段 | 生成结果是否采用该知识 | 由生成后反馈或人工确认写入 |
| `rewrite_degree` | `numeric` | C | 业务字段 | 知识被改写的程度 | 建议统一为0～1或0～100并固化口径 |

## 三、正式列与JSONB边界

### 3.1 必须首版建正式列

以下字段不得只放JSONB：所有主外键、workspace、对象类型和状态、标题/名称、版本号、层级顺序、来源与hash、时间/字符范围、版权状态、人物及关系两端、事件目标/结果/状态变化、评论原文和互动量、分析模型/Schema/Prompt版本、字段状态/置信度、知识类型/洞察/机制/条件/边界、调用项目/任务/采用结果。

### 3.2 首版适合放扩展字段

以下内容先放`extra`：平台原始返回、媒体编码细节、镜头构图/运镜/BGM的低频细项、虚构地图坐标、复杂多级兑换矩阵、系统面板UI、模型供应商特有参数、生成器界面状态、媒介特有美术/声线参数、Prompt示例。它们必须带路径规范和Schema版本，不能成为无定义数据桶。

### 3.3 不应直接存储的内容

- 文件2的选项列表：进入字典，不建`is_system_flow/is_rebirth/...`布尔列。
- 大模型临时推理过程：只保留最终结构化结论、必要原始响应和可审计日志，不把隐藏思维链作为知识。
- 临时签名URL、明文密钥、未匿名化用户身份、未经授权的完整外部作品正文。
- 从单条评论直接推导的“群体需求”；必须先经过`comment → signal → insight`。

## 四、约束、索引与建库顺序

### 4.1 关键约束

1. 内容层级由`content_unit.parent_id`表达，章节不能直接等同于剧集；改编通过`narrative_event + adaptation_mapping`完成。
2. `project_profile`和`story_bible`均采用不可覆盖的版本化快照；`story_bible`批准前应至少存在故事内核、主角、核心冲突和主要世界规则，力量体系、金手指和货币按题材条件校验，不对现实题材强制。
3. `knowledge_asset`进入生产召回前必须`review_status IN ('confirmed','edited')`，且至少一条支持证据；规则/模板型资产还必须填写机制、适用条件和边界。
4. 评论代表性不得由互动量单独决定；需要保存样本量、平台数、质量风险和行为印证。
5. 所有AI结果保留旧版本；人工编辑生成新assertion或新知识版本，不覆盖原始模型输出。

### 4.2 推荐索引

- B-tree：全部外键、状态+时间、作品类型、项目状态、版本号、层级parent_id。
- 全文索引：作品标题/摘要、内容单元文本、评论原文、知识标题/洞察/机制。
- pgvector：只对已确认且active的知识向量建立生产索引。
- JSONB表达式索引：只对已经进入稳定查询的`extra`路径建立；出现高频后应晋升正式列。
- 分区：评论和指标达到千万级前不分区；达到后优先按`collected_at/observed_at`月度分区。

### 4.3 建库顺序

`workspace/taxonomy → source/raw_asset/rights/evidence → content_work/work_version/story_core/content_unit → creative_project/profile/story_bible → character/world/narrative → audience → analysis → knowledge/embedding → usage/feedback`。

首个可运行版本优先建：字典、来源、原始资产、作品、版本、故事内核、内容单元、创作项目、项目配置、故事圣经、人物、关系、世界规则、事件、冲突、分析任务、字段结论、证据、知识资产、知识向量。观众反馈、复杂改编映射、力量等级和生产反馈可在第二批迁移加入，但字段定义现在固定，避免未来命名冲突。

## 五、验收清单

1. 文件2所有类型、流派、风格、体系和金手指选项均能通过字典新增，不需要ALTER TABLE。
2. 同一故事可同时保存小说源稿、漫剧改编稿、剧本稿和视频稿，且章节与剧集通过事件映射而非强行一一对应。
3. 原作品分析与新作品创作设定物理分离，知识资产能引用两者但不能混淆证据来源。
4. 任一AI结论可定位到模型、Prompt、Schema、原文/时间码/评论及审核人。
5. 现实题材可以不建力量体系；玄幻、科幻、游戏等题材可以扩展多套体系、等级和能力，均不修改核心表。
6. Knowledge Asset可被检索、编译、调用并通过人工与市场反馈更新版本、置信度、适用条件和失效边界。
7. PostgreSQL建表时可直接依据本文确定表、列、类型、外键、唯一约束和主要索引；所有延迟外键在相关表创建后补齐。
