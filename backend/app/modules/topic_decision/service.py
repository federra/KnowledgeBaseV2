import hashlib
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from app.core.ai_config import AIConfigStore, ResolvedAIConfig, resolve_ai_config
from app.core.config import settings
from app.integrations.llm import LLMClient, OpenAICompatibleClient
from app.modules.topic_decision.analysis_service import (
    analyze_records,
    generate_candidate_drafts,
)
from app.modules.topic_decision.data_source import load_ranking_records
from app.modules.topic_decision.mvp_algorithm import (
    build_topic_candidate,
    calculate_signal_summaries,
    select_candidate_groups,
)
from app.modules.topic_decision.schemas import (
    BoardType,
    ModuleOverview,
    RankingBoard,
    RankingBoardItem,
    RankingRecord,
    TopicWorkspace,
)

ALGORITHM_VERSION = "topic-mvp-v1"
BOARD_LABELS = {
    BoardType.REDFRUIT_RECOMMEND: "红果推荐榜",
    BoardType.REDFRUIT_HOT_PLAY: "红果热播榜",
    BoardType.REDFRUIT_RISING: "红果飙升榜",
    BoardType.REDFRUIT_NEW: "红果新剧榜",
    BoardType.REDFRUIT_SEARCH: "红果搜索榜",
    BoardType.REDFRUIT_ACTOR: "红果演员榜",
    BoardType.DOUYIN_HOT: "抖音热榜",
    BoardType.DOUYIN_SOCIAL: "抖音社会榜",
    BoardType.DOUYIN_ENTERTAINMENT: "抖音娱乐榜",
}


class AIConfigMissingError(RuntimeError):
    pass


class TopicDecisionService:
    def __init__(
        self,
        *,
        source_path: Path,
        cache_path: Path,
        config_provider: Callable[[], ResolvedAIConfig | None],
        llm_factory: Callable[[ResolvedAIConfig], LLMClient],
    ) -> None:
        self.source_path = source_path
        self.cache_path = cache_path
        self.config_provider = config_provider
        self.llm_factory = llm_factory

    def get_workspace(self) -> TopicWorkspace:
        records = load_ranking_records(self.source_path)
        config = self.config_provider()
        source_hash = self._source_hash(config)
        boards = build_ranking_boards(records)
        if not self.cache_path.exists():
            return TopicWorkspace(
                status="empty",
                ranking_boards=boards,
                signal_summaries=[],
                candidates=[],
                selected_id=None,
                source_hash=source_hash,
                generated_at=None,
                stale=False,
                is_demo=True,
            )

        cached = TopicWorkspace.model_validate_json(
            self.cache_path.read_text(encoding="utf-8")
        )
        return cached.model_copy(
            update={
                "ranking_boards": boards,
                "source_hash": cached.source_hash,
                "stale": cached.source_hash != source_hash,
            }
        )

    async def rebuild_workspace(self) -> TopicWorkspace:
        config = self.config_provider()
        if config is None:
            raise AIConfigMissingError("AI模型尚未配置")
        records = load_ranking_records(self.source_path)
        client = self.llm_factory(config)
        analyses = await analyze_records(records, client)
        summaries = calculate_signal_summaries(records, analyses)
        groups = select_candidate_groups(summaries)
        drafts = await generate_candidate_drafts(groups, records, client) if groups else []
        summaries_by_key = {
            (summary.audience, summary.primary_emotion, summary.mother_theme): summary
            for summary in groups
        }
        candidates = []
        for draft in drafts:
            group_key = (draft.audience, draft.primary_emotion, draft.mother_theme)
            candidate = build_topic_candidate(
                records,
                analyses,
                draft,
                summaries_by_key[group_key],
            )
            if candidate is not None:
                candidates.append(candidate)
        candidates.sort(key=lambda item: (-item.priority_score, item.id))
        workspace = TopicWorkspace(
            status="ready" if candidates else "empty",
            ranking_boards=build_ranking_boards(records),
            signal_summaries=summaries,
            candidates=candidates,
            selected_id=candidates[0].id if candidates else None,
            source_hash=self._source_hash(config),
            generated_at=datetime.now(UTC),
            stale=False,
            is_demo=True,
        )
        self._write_cache(workspace)
        return workspace

    def _source_hash(self, config: ResolvedAIConfig | None) -> str:
        digest = hashlib.sha256()
        digest.update(self.source_path.read_bytes())
        digest.update(ALGORITHM_VERSION.encode())
        if config is None:
            digest.update(b"unconfigured")
        else:
            digest.update(config.provider.encode())
            digest.update(str(config.base_url).encode())
            digest.update(config.model.encode())
        return f"sha256:{digest.hexdigest()}"

    def _write_cache(self, workspace: TopicWorkspace) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.cache_path.with_name(f"{self.cache_path.name}.tmp")
        temporary.write_text(workspace.model_dump_json(indent=2), encoding="utf-8")
        temporary.replace(self.cache_path)


def build_ranking_boards(records: list[RankingRecord]) -> list[RankingBoard]:
    records_by_board: dict[BoardType, list[RankingRecord]] = defaultdict(list)
    for record in records:
        records_by_board[record.board_type].append(record)
    return [
        RankingBoard(
            board_type=board,
            label=BOARD_LABELS[board],
            items=[
                RankingBoardItem(
                    record_id=record.record_id,
                    rank=record.rank,
                    title=record.title,
                    summary=record.summary,
                    metric_display=record.metric_display,
                    source_url=record.source_url,
                    collected_at=record.collected_at,
                    is_demo=True,
                )
                for record in sorted(records_by_board[board], key=lambda item: item.rank)
            ],
        )
        for board in BoardType
        if board in records_by_board
    ]


def _default_config_provider() -> ResolvedAIConfig | None:
    return resolve_ai_config(settings, AIConfigStore(settings.ai_local_config_path))


default_topic_decision_service = TopicDecisionService(
    source_path=settings.topic_source_path,
    cache_path=settings.topic_cache_path,
    config_provider=_default_config_provider,
    llm_factory=OpenAICompatibleClient,
)


def get_overview() -> ModuleOverview:
    return ModuleOverview(module="topic-decision", status="ready")
