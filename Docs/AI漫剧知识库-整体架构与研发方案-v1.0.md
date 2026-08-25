---
document_type: product_rd_architecture
project: AI漫剧知识库
version: "1.0"
status: ready_for_review
updated_at: 2026-08-14
source_documents:
  - AI漫剧知识库-MVP产品文档-V1.md
  - AI漫剧知识库-剧本拆解元数据架构-v0.4.md
  - creative-library-qwen-mvp/docs/design.md
---

# AI漫剧知识库整体架构与研发方案 v1.0

## 一、产品判断与建设范围

### 1.1 产品定位

本系统不是“收集作品并提供问答”的传统 RAG 资料库，而是支撑 AI 内容生产的知识中间层：把优秀视频、小说、剧本、网文、榜单、竞品内容和观众反馈，转化为可追溯、可审核、可迁移、可被创作系统调用的知识资产。

目标链路为：`多源内容 → 结构化理解 → 人工校正 → 知识提炼 → 跨作品归纳 → 创作调用 → 成片与市场反馈 → 知识迭代`。

短期聚焦 AI 漫剧，优先解决作品拆解、知识提炼、知识检索和创作调用；底层对象与服务保持跨媒介通用，后续可扩展至真人短剧、AI 电影、播客、小说及其他内容形态。

### 1.2 产品价值与成功标准

系统价值不以“存了多少作品”为主要标准，而以知识是否提高内容生产成功率衡量：能否减少编剧修改次数、提高人物和剧情的具体性、增强情绪强度与连续性、降低重复套路和风格漂移，并让每条建议说明“引用了什么知识、为什么适用、什么情况下会失效”。

知识库必须同时服务三类使用方式：

1. **Context（参考）**：向选题、人物、剧情、台词、分镜等创作任务提供相关规律、案例和观众洞察。
2. **Constraint（约束）**：把知识编译成当前任务必须满足的创作规则和风险边界。
3. **Evaluation（评价）**：把知识编译成质检标准，诊断生成内容并给出证据化修改建议。

知识资产不是 Prompt；Prompt、规则、评价标准只是知识资产针对特定任务的编译结果。

### 1.3 建设原则

1. `Schema > Prompt > 模型 > 检索框架`：先定义知识对象、证据和粒度，再选择模型与工具。
2. `Analysis ≠ Knowledge`：作品拆解属于分析结果，经过人工审核、跨作品比较和机制提炼后，才能进入长期知识库。
3. `事实与推论分离`：原文、画面、对白、时间码、评论属于证据；人物动机、叙事作用、观众需求属于推论，必须保存置信度和依据。
4. `内容与来源分离`：同一作品可对应人工上传、榜单、竞品账号、原著、评论批次等多个来源。
5. `单体优先、边界清晰`：现阶段采用模块化单体应用与独立异步 Worker，不提前建设微服务、独立向量库、图数据库、Kafka 或多 Agent 平台。

### 1.4 当前基础、目标状态与非目标

当前 MVP 已实现：浏览器上传视频 → FastAPI → Qwen3.5 Omni API → Pydantic 结构校验 → 本地 JSON 持久化，并支持 54 项视频字段、人物与世界观专项解析、时间码证据、置信度及人工审核状态。

目标状态为：`多源适配器 + 统一任务编排 + Video IR + 可替换模型路由 + PostgreSQL/JSONB/pgvector + 对象存储 + 知识审核与编译 API + 创作反馈闭环`。

首期非目标：自动化平台爬虫、多租户商业化系统、独立搜索集群、完整知识图数据库、全自动无人工审核的知识入库、替代现有漫剧创作系统。知识库负责“看、选、审、管、供给知识”，现有创作系统继续负责“写和生产”。

## 二、整体产品与技术架构

### 2.1 分层架构

系统采用六层逻辑架构，横向由治理与可观测能力贯穿：

| 层级 | 核心组件 | 职责 |
|---|---|---|
| 用户与系统入口 | 创意库、选题册/选题雷达、知识资产库、方法论实验室、创作系统 API | 完成采集审核、知识消费、选题共创、规则管理和系统集成 |
| 应用服务 | 内容与来源中心、任务中心、人工审核、知识运营、检索与 Knowledge Compiler、反馈服务 | 编排业务流程，不直接绑定具体模型 |
| 内容理解 | 视频解析、文本解析、评论解析、跨作品归纳、Schema 映射 | 把不同媒介转成统一分析对象和知识候选 |
| 智能与路由 | 确定性工具/专用模型、本地 VLM、文本 LLM、Embedding/Reranker、云端 Omni | 按成本、置信度和任务难度选择能力 |
| 数据底座 | PostgreSQL、JSONB、pgvector、对象存储、缓存/任务队列 | 保存对象关系、易变分析结果、向量、大文件和任务状态 |
| 创作与反馈 | 编剧/导演/质检 Agent、人工选择与改写、成片表现、评论与行为反馈 | 使用知识并把效果回流为知识证据 |

横向治理包括：Schema/Prompt/模型版本、字段状态、证据追溯、版权与隐私、数据质量、成本与性能、审计与回滚。

### 2.2 核心业务闭环

1. **单作品知识提炼**：`上传/采集 → 内容识别 → 解析 → 证据化 Analysis → 人工审核 → Knowledge Asset`。
2. **跨作品归纳**：`案例资产 → 相似案例聚合 → 模式 → 机制 → 模板/方法论规则 → 人工确认`。
3. **知识调用**：`创作任务 → 意图 JSON → SQL 硬筛选 + pgvector 语义召回 → 重排 → Knowledge Compiler → Agent Context/Constraint/Evaluation`。
4. **反馈进化**：`知识被调用 → 人工采用/改写 → 生成结果 → 成片数据与评论 → 更新置信度、适用条件和失效边界`。

## 三、核心对象、服务与数据设计

### 3.1 核心对象

| 对象 | 定义 | 关键关系与字段 |
|---|---|---|
| Content | 作品或内容实体，不等同于某个文件 | 类型、标题、媒介、层级、父子关系、Story Core、版本 |
| Source | 内容从哪里被发现或获得 | 平台、URL、账号、榜单、排名、采集方式、时间、版权状态；一个 Content 可有多个 Source |
| Raw Asset | 实际取得的原始文件或数据批次 | 文件地址、MIME、大小、hash、来源、采集时间、对象存储键 |
| Analysis Run | 一次可重放的解析任务 | 输入版本、Schema、Prompt、模型、参数、成本、耗时、状态、错误 |
| Analysis Item | 对某个对象或字段的分析结论 | summary、evidence、time range、confidence、status、适用条件、边界 |
| Video IR | 视频的统一时间轴中间表示 | 元信息、镜头/场景、ASR、OCR、关键帧、人物轨迹、声音事件、VLM 语义、证据引用 |
| Audience Comment | 原始观众表达 | 原文、平台、回复链、互动量、锚点、匿名标识、批次 |
| Audience Signal/Insight | 评论聚类信号及其解释 | 情绪、需求、规模、代表性、创作价值、行为印证、反例、置信度 |
| Knowledge Asset | 可调用的最小创作规律单元 | insight、mechanism、conditions、variables、application、evidence、boundary、relations、confidence、version |
| Methodology Rule/Version | 已被提升为方法论的稳定知识 | 规则内容、适用任务、证据集合、版本、启停状态、变更原因 |
| Creative Task/Usage | 一次知识调用及结果 | 任务意图、召回资产、编译结果、消费者、采用/改写情况、产出版本 |
| Feedback | 人工或市场对知识有效性的验证 | 反馈类型、对象、指标/评论、归因、更新建议、审核结果 |

稳定且常被筛选、关联和统计的字段进入 PostgreSQL 正式列；仍在快速演进的 Schema、模型原始输出和专项分析进入 JSONB；视频、图片、字幕、小说、评论文件和关键帧进入对象存储；Knowledge Asset 与查询文本的 Embedding 存入 pgvector。

### 3.2 状态、证据与版本规则

所有 AI 字段统一使用：`known（客观已知）/ ai（AI推断）/ confirmed（人工确认）/ edited（人工修订）/ rejected（驳回）/ unknown（未知）/ not_applicable（不适用）`。任何 `ai` 结论必须记录 `confidence + evidence_refs + producer + schema_version + model_version + prompt_version + created_at`。

证据引用不复制大文件，只保存稳定引用：`raw_asset_id + segment_id/time_range/paragraph_range/comment_id + hash`。知识资产必须至少有一条证据才能进入候选池，只有人工确认或满足明确自动准入规则后才能进入生产召回。

Schema、Prompt、模型和知识资产分别版本化；重新解析生成新 Analysis Run，不覆盖旧结果。Schema 升级时先判断 Video IR 是否已有所需信息：有则只重跑 `IR → Analysis`，没有才重跑对应片段，不默认重跑整段原视频。

### 3.3 模块边界与接口

第一阶段采用一个 FastAPI 代码库，按领域拆模块；异步任务 Worker 与 Web 进程分离，模型通过统一 Adapter 调用。建议接口边界如下：

- 内容摄取：`POST /contents`、`POST /contents/{id}/sources`、`POST /raw-assets`。
- 解析任务：`POST /analysis-jobs`、`GET /analysis-jobs/{id}`、`POST /analysis-jobs/{id}/retry`。
- 审核：`GET /analyses/{id}`、`PATCH /analysis-items/{id}`、`POST /analysis-items/{id}/confirm|reject`。
- 知识：`POST /knowledge-assets/candidates`、`PATCH /knowledge-assets/{id}`、`POST /knowledge-assets/{id}/publish`。
- 检索与编译：`POST /knowledge/retrieve`、`POST /knowledge/compile`；输入是任务意图 JSON，输出包含资产、理由、证据和编译后的三种用途。
- 反馈：`POST /knowledge-usages`、`POST /feedback`，记录采用、改写、质检和市场验证。

模型 Adapter 统一实现 `analyze(input, schema, options) -> AnalysisResult`，上层只依赖结构化协议，不依赖 Qwen、InternVL、MiniCPM 或云端厂商 SDK。

### 3.4 检索与 Knowledge Compiler

用户自然语言先由 LLM 解析为受控 JSON，后端校验后用固定模板生成参数化 SQL；明确条件由 PostgreSQL 筛选，软语义由 pgvector 排序，必要时由 Reranker 重排。生产查询不允许模型直接生成并执行任意 SQL。

标准输出应包含：`selected_assets + selection_reason + evidence_refs + conflicts + compiled_context + compiled_constraints + compiled_evaluation + token_budget`。Compiler 负责去重、冲突检测、优先级和长度控制，防止一次注入过多知识挤占创作上下文。

## 四、视频解析混合技术方案

### 4.1 技术结论

不采用“纯 Video IR”或“本地大模型直接输出最终 Schema”的单一路线，而采用：`确定性工具生成基础事实 + 本地 VLM 生成连续视听语义 + 统一 Video IR 缓存 + 文本模型映射 Schema + 云端 Omni 处理疑难片段`。

Video IR 是稳定中间层，本地 VLM 是其主要智能引擎。这样既保留 ASR、OCR、镜头和时间码等可验证事实，也避免把视频拆碎后丢失表演、无对白动作、镜头关系和情绪变化；Schema 改版时可复用 IR，降低重复解析成本。

### 4.2 处理步骤

1. **接收与预检**：校验格式、时长、分辨率、音轨和文件 hash；相同 hash 直接复用已有资产和 IR。
2. **基础事实 IR**：ffprobe 提取媒体信息，镜头检测切分，FFmpeg 抽取关键帧和音轨，ASR 生成带时间戳对白，OCR 提取字幕和画面文字；人物追踪、声音事件和场景分类按 POC 价值逐步加入。
3. **时轴对齐与分段**：按镜头/场景构建 segment，统一对白、OCR、关键帧、人物、声音和证据引用，形成 `base_ir`。
4. **本地 VLM 语义理解**：对 segment 或滑动窗口理解事件、动作、关系变化、情绪、镜头功能和叙事作用，形成 `semantic_ir`；长视频采用“片段理解 → 单集归纳 → 整剧归纳”，不一次塞入整剧。
5. **Schema 映射**：文本 LLM/规则将 `base_ir + semantic_ir` 映射到当前 Schema，执行 JSON Schema/Pydantic 校验、证据完整性校验和字段级置信度计算。
6. **质量路由**：高置信度结果进入人工抽检；低置信度、证据冲突、复杂剪辑、微表情、无对白关键动作、长程因果或高价值作品，定位 10～30 秒问题片段交给云端 Omni 复核。
7. **合并与审核**：结果按“证据优先、人工优先、复核优先、版本可追溯”合并，进入 Analysis Review；确认后再提炼 Knowledge Asset。

### 4.3 模型与推理框架候选

模型不写死在业务代码中，先以 20～50 个真实漫剧片段进行 POC。候选池与定位如下：

| 候选 | 定位 | 当前建议 |
|---|---|---|
| Qwen3-VL 8B 级 | 视频 OCR、时序理解、视频定位与结构化输出 | 主候选，优先验证常规剧情和字段覆盖 |
| InternVL3.5 8B 级 | 跨帧视觉理解与质量对照 | 质量对照候选；vLLM 文档明确列出 InternVL3/3.5 视频输入支持 |
| MiniCPM-V 4.6 | 轻量、低显存、视频理解 | 低成本/边缘候选；替代原讨论中的 MiniCPM-V 4.5 进行新一轮验证 |
| Qwen3-Omni-30B-A3B | 本地音频+视频综合理解 | 高质量本地对照，不作为首个单机 MVP；适合在硬件预算明确后验证 |
| Qwen3.5 Omni API | 当前 MVP 的云端强模型基线 | 疑难片段、高价值内容及低置信度字段兜底 |

推理服务优先采用 OpenAI-compatible API，主路径评估 vLLM；Qwen3-Omni 可评估 vLLM-Omni。模型、框架、量化方式和采样参数必须随 Analysis Run 记录，升级前先回归测试，不能直接替换生产模型。

POC 不比较“通用榜单谁最高”，而比较现有 Schema 上的业务指标：字段准确率、漏字段率、JSON 合法率、证据/时间码准确率、幻觉率、单小时视频耗时、峰值显存、吞吐、单位成本和云端升级率。建议准入门槛（需用首批数据校准）：关键字段准确率不低于 85%，JSON 合法率不低于 99%，证据覆盖率不低于 95%，常规片段本地覆盖率达到 80% 左右。

### 4.4 Video IR 最小结构

```json
{
  "video_id": "video_xxx",
  "asset_hash": "sha256:...",
  "ir_version": "video-ir-v1",
  "source": {"duration_ms": 92000, "fps": 25, "resolution": "1080x1920"},
  "segments": [
    {
      "segment_id": "seg_001",
      "start_ms": 0,
      "end_ms": 8200,
      "shot_ids": ["shot_001", "shot_002"],
      "speech": [{"start_ms": 600, "end_ms": 2400, "speaker": "人物A", "text": "……", "confidence": 0.94}],
      "ocr": [{"time_ms": 1200, "text": "解除合作通知", "bbox": [0, 0, 0, 0], "confidence": 0.91}],
      "keyframes": [{"time_ms": 1000, "asset_ref": "frame_xxx"}],
      "entities": [{"entity_ref": "character_A", "evidence_refs": ["frame_xxx"]}],
      "events": [{"summary": "主角被剥夺项目控制权", "confidence": 0.86, "evidence_refs": ["speech_001", "frame_xxx"]}],
      "semantics": {"conflict": "职业权力冲突", "emotion": ["压抑", "愤怒"], "narrative_function": "建立核心损失"}
    }
  ],
  "producer": {"tools": [], "model": "", "prompt_version": "", "created_at": ""}
}
```

正式实现时应把大对象和证据文件放对象存储，IR 中只保留引用；时间统一存毫秒整数，展示层再格式化；置信度内部沿用当前 MVP 的 0～100 整数，避免两套格式并存。

### 4.5 异常处理与可观测性

- 上传失败：分片/断点重试；hash 已存在时幂等返回已有资产。
- 工具失败：记录组件、输入、版本和 stderr 摘要，按步骤重试，不整条链路从头再跑。
- 模型失败：超时或显存不足则降低并发/帧数或切小片段；结构错误允许一次受控修复，仍失败进入隔离队列。
- 证据冲突：保留多个候选，不以高置信度文本覆盖原始事实；进入人工审核或云端复核。
- Schema 缺失：字段标记 unknown，不为了完整而编造。
- 可观测指标：队列时长、各阶段耗时、GPU 利用率、失败率、重试率、单小时成本、字段质量、云端升级率、人工修订率、缓存命中率。

## 五、研发路线、验收与决策门

### 5.1 分阶段路线

| 阶段 | 目标 | 主要交付 | 决策门 |
|---|---|---|---|
| Phase 0：基线冻结 | 让现有 MVP 成为可比较基线 | 固定 54 项 Schema、样本集、Qwen3.5 Omni 输出、质量评分规则和成本记录 | 20～50 个真实片段具备人工金标 |
| Phase 1：数据底座 | 从本地 JSON 迁移到可长期演进的数据模型 | PostgreSQL/JSONB、对象存储适配、Content/Source/Raw Asset/Analysis、迁移脚本、任务幂等 | 现有结果无损迁移，可回溯文件和旧版本 |
| Phase 2：混合视频解析 | 验证本地模型能否承担大部分解析 | Video IR v1、预处理流水线、本地 VLM 服务、质量路由、云端片段复核、模型 POC 报告 | 达到校准后的质量/成本/覆盖门槛 |
| Phase 3：知识生产与调用 | 从“分析报告”升级为“创作知识服务” | 审核工作台、Knowledge Asset、跨作品归纳、Embedding、混合检索、Knowledge Compiler API | 创作任务能返回可解释知识并被编剧采用 |
| Phase 4：观众与反馈闭环 | 用市场证据验证知识 | 评论 CSV 导入、锚定/聚类/洞察、知识使用记录、创作与成片反馈 | 能更新资产置信度、适用条件与失效边界 |

平台榜单与竞品自动监测放在 Phase 4 之后；前期先用人工录入 URL、榜单信息和评论文件验证数据价值，再决定是否承担爬虫、登录态、平台规则与合规成本。

### 5.2 验收指标

| 维度 | 指标 |
|---|---|
| 解析质量 | 关键字段准确率、漏字段率、幻觉率、JSON 合法率、证据覆盖率、时间码准确率、人工修订率 |
| 效率成本 | 单小时视频处理时长、吞吐、峰值显存、单位成本、缓存命中率、本地覆盖率、云端升级率 |
| 知识质量 | 资产确认率、跨作品证据数、反例覆盖、重复资产率、版本可追溯率、过期/冲突率 |
| 检索调用 | Top-K 相关性、知识采用率、被改写比例、引用可解释性、Context token 占用、冲突规则发现率 |
| 业务效果 | 编剧完成时间、修改轮次、人工评分、人物/剧情连续性、情绪强度、可拍性及成片反馈变化 |

### 5.3 首个研发迭代建议

首个迭代只完成一条可验证纵切：`同一批样本 → 云端基线解析 → 基础 IR → 本地 VLM → 统一 Schema → 人工逐字段评分 → 成本/质量对比报告`。在 POC 数据出来前，不先建设完整 Video IR 字段全集，也不先重写全部前端。

POC 结束后按字段做路由，而不是按模型做“全量替换”：例如 ASR/OCR/镜头等事实字段固定走低成本工具，常规人物/场景/事件走本地 VLM，微表情、复杂剪辑和长程因果保留云端复核。最终目标不是让本地模型击败云端模型，而是让昂贵模型只处理不可替代的少数任务。

### 5.4 关键风险与控制

1. **Schema 过度膨胀**：公司框架与外部网站框架先做 Mapping，按重复、近义、粒度差、新增价值和推论层处理，不直接相加。
2. **分析冒充知识**：强制经过证据、审核、机制和迁移边界，剧情摘要不能直接发布为 Knowledge Asset。
3. **模型与硬件绑定**：统一 Adapter 和 POC 准入机制，保留可替换候选池；硬件采购放在真实吞吐与显存测试之后。
4. **评论过度解读**：保存原评论与评论簇，创作价值和群体代表性分开，必须结合行为数据或跨平台一致性验证群体需求。
5. **单人研发范围失控**：模块化单体、人工优先、爬虫延后、Agent 延后；每阶段都以可运行、可测量的闭环作为退出条件。

## 参考与依据

- 本项目现有文档：`AI漫剧知识库-MVP产品文档-V1.md`、`AI漫剧知识库-剧本拆解元数据架构-v0.4.md`、`creative-library-qwen-mvp/docs/design.md`。
- Qwen3-VL 官方仓库：<https://github.com/QwenLM/Qwen3-VL>，说明其视频理解能力及 vLLM 部署路径。
- vLLM 支持模型文档：<https://docs.vllm.ai/en/latest/models/supported_models/>，用于核验多模态模型与视频输入支持。
- MiniCPM-V 官方仓库：<https://github.com/OpenBMB/MiniCPM-V>，当前将 MiniCPM-V 4.6 作为轻量候选。
- Qwen3-Omni 官方仓库：<https://github.com/QwenLM/Qwen3-Omni>；vLLM-Omni 部署参考：<https://github.com/vllm-project/vllm-omni/blob/main/recipes/Qwen/Qwen3-Omni.md>。
