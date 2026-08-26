from datetime import UTC, datetime

from app.modules.topic_decision.schemas import RankingRecord, TopicSignalAnalysis


def make_record(
    record_id: str,
    *,
    platform: str,
    board_type: str,
    rank: int,
    item_type: str | None = None,
    source_url: str | None = None,
) -> RankingRecord:
    return RankingRecord(
        record_id=record_id,
        source_platform=platform,
        board_type=board_type,
        item_type=item_type or ("hot_topic" if platform == "douyin" else "work"),
        rank=rank,
        title=f"演示条目{record_id}",
        summary=f"演示摘要{record_id}",
        metric_name="hot_value",
        metric_value=1000 - rank,
        metric_display=f"演示指数 {1000 - rank}",
        source_url=source_url or f"https://example.com/{record_id}",
        collected_at=datetime(2026, 8, 26, 8, 0, tzinfo=UTC),
    )


def make_analysis(
    record_id: str,
    *,
    emotion: str = "共情",
    audience: str = "25—40岁女性",
    mother_theme: str = "守护自己",
    narrative_mechanism: str = "公开反击",
) -> TopicSignalAnalysis:
    return TopicSignalAnalysis(
        record_id=record_id,
        audience=audience,
        primary_emotion=emotion,
        secondary_emotion=None,
        mother_theme=mother_theme,
        mother_theme_status="formal",
        core_conflict="个人边界与家庭压力冲突",
        narrative_mechanism=narrative_mechanism,
        reasoning="标题和摘要都呈现个人边界",
        evidence_record_ids=[record_id],
    )


def test_rank_points_and_relative_heat_are_deterministic() -> None:
    from app.modules.topic_decision.mvp_algorithm import calculate_signal_summaries

    records = [
        make_record(
            "dy-social-001",
            platform="douyin",
            board_type="douyin_social",
            rank=1,
        ),
        make_record(
            "dy-social-002",
            platform="douyin",
            board_type="douyin_social",
            rank=6,
        ),
    ]
    analyses = [
        make_analysis("dy-social-001", emotion="共情"),
        make_analysis("dy-social-002", emotion="爽感"),
    ]

    summaries = calculate_signal_summaries(records, analyses)
    by_emotion = {summary.primary_emotion.value: summary for summary in summaries}

    assert by_emotion["共情"].raw_social_points == 10
    assert by_emotion["共情"].social_heat == 100
    assert by_emotion["爽感"].raw_social_points == 5
    assert by_emotion["爽感"].social_heat == 50
    assert by_emotion["爽感"].content_heat == 0


def test_similarity_requires_three_labels_and_excludes_actor_board() -> None:
    from app.modules.topic_decision.mvp_algorithm import (
        calculate_saturation,
        find_similar_redfruit_records,
    )
    from app.modules.topic_decision.schemas import TopicCandidateDraft

    draft = TopicCandidateDraft(
        draft_id="draft-boundary-001",
        title="消失的家庭群管理员",
        audience="25—40岁女性",
        primary_emotion="共情",
        secondary_emotion="爽感",
        mother_theme="守护自己",
        narrative_mechanism="公开反击",
        protagonist_identity="社区网格员",
        current_conflict="拒绝替家人偿债后遭到公开指责",
        counter_action="公开家庭账目并退出无底线兜底",
        long_track="建立社区互助服务并重建个人生活",
        evidence_record_ids=["dy-social-001", "rf-rec-001"],
    )
    records = [
        make_record(
            "rf-rec-001",
            platform="redfruit",
            board_type="redfruit_recommend",
            rank=1,
        ),
        make_record(
            "rf-hot-001",
            platform="redfruit",
            board_type="redfruit_hot_play",
            rank=2,
        ),
        make_record(
            "rf-hot-002",
            platform="redfruit",
            board_type="redfruit_hot_play",
            rank=3,
        ),
        make_record(
            "rf-actor-001",
            platform="redfruit",
            board_type="redfruit_actor",
            rank=1,
            item_type="actor",
        ),
    ]
    analyses = [
        make_analysis("rf-rec-001"),
        make_analysis("rf-hot-001"),
        make_analysis("rf-hot-002", mother_theme="代际和解", narrative_mechanism="秘密揭晓"),
        make_analysis("rf-actor-001"),
    ]

    similar = find_similar_redfruit_records(records, analyses, draft)
    saturation = calculate_saturation(records, similar)

    assert [record.record_id for record in similar] == ["rf-rec-001", "rf-hot-001"]
    assert saturation.board_coverage == 1.0
    assert saturation.rank_pressure == 19 / 27
    assert saturation.score == 85


def test_future_window_covers_all_rule_branches() -> None:
    from app.modules.topic_decision.mvp_algorithm import future_window

    growth_high = {
        "redfruit_rising": 80,
        "redfruit_new": 80,
        "redfruit_search": 80,
        "redfruit_hot_play": 40,
        "redfruit_recommend": 40,
    }
    stable = {
        "redfruit_rising": 60,
        "redfruit_new": 60,
        "redfruit_search": 60,
        "redfruit_hot_play": 55,
        "redfruit_recommend": 55,
    }
    mature = {
        "redfruit_rising": 20,
        "redfruit_new": 20,
        "redfruit_search": 20,
        "redfruit_hot_play": 70,
        "redfruit_recommend": 70,
    }

    assert future_window(74, 20, growth_high).label == "证据不足"
    assert future_window(75, 30, growth_high).label == "未来4～8周"
    assert future_window(75, 40, stable).label == "未来2～4周"
    assert future_window(75, 30, mature).label == "未来0～2周"
    assert future_window(75, 65, growth_high).label == "未来0～2周"


def test_priority_applies_saturation_penalty_and_formal_gate() -> None:
    from app.modules.topic_decision.mvp_algorithm import is_formal_candidate, priority_score

    assert priority_score(80, 60, 100, 100, 70) == 80
    assert is_formal_candidate(50, 80, 75) is True
    assert is_formal_candidate(49, 100, 100) is False


def test_story_and_evidence_coverage_use_explicit_binary_rules() -> None:
    from app.modules.topic_decision.mvp_algorithm import evidence_coverage, story_completeness
    from app.modules.topic_decision.schemas import TopicCandidateDraft

    draft = TopicCandidateDraft(
        draft_id="draft-boundary-001",
        title="消失的家庭群管理员",
        audience="25—40岁女性",
        primary_emotion="共情",
        secondary_emotion=None,
        mother_theme="守护自己",
        narrative_mechanism="公开反击",
        protagonist_identity="社区网格员",
        current_conflict="拒绝替家人偿债后遭到公开指责",
        counter_action="公开家庭账目并退出无底线兜底",
        long_track="建立社区互助服务并重建个人生活",
        evidence_record_ids=["dy-social-001", "rf-rec-001"],
    )
    social = make_record(
        "dy-social-001",
        platform="douyin",
        board_type="douyin_social",
        rank=1,
    )
    content = make_record(
        "rf-rec-001",
        platform="redfruit",
        board_type="redfruit_recommend",
        rank=1,
    )

    assert story_completeness(draft) == 100
    assert evidence_coverage([social, content], counter_search_completed=True) == 100
    assert (
        evidence_coverage(
            [
                social.model_copy(update={"source_url": None}),
                content.model_copy(update={"source_url": None}),
            ],
            counter_search_completed=True,
        )
        == 75
    )
