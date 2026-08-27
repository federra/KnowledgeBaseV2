import csv
from pathlib import Path

import pytest

HEADERS = [
    "record_id",
    "source_platform",
    "board_type",
    "item_type",
    "rank",
    "title",
    "summary",
    "metric_name",
    "metric_value",
    "metric_display",
    "source_url",
    "collected_at",
]


def write_board_csv(
    path: Path,
    *,
    ranks: list[int],
    board_type: str = "redfruit_hot_play",
    item_type: str = "work",
    source_url: str = "https://example.com/source",
    collected_at: str = "2026-08-26T08:00:00+08:00",
) -> None:
    with path.open("w", encoding="utf-8", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=HEADERS)
        writer.writeheader()
        for index, rank in enumerate(ranks, start=1):
            writer.writerow(
                {
                    "record_id": f"record-{index}",
                    "source_platform": "redfruit",
                    "board_type": board_type,
                    "item_type": item_type,
                    "rank": rank,
                    "title": f"演示条目{index}",
                    "summary": f"演示摘要{index}",
                    "metric_name": "play_count",
                    "metric_value": 1000 - index,
                    "metric_display": f"演示指数 {1000 - index}",
                    "source_url": source_url,
                    "collected_at": collected_at,
                }
            )


def test_load_ranking_records_reads_ten_valid_rows(tmp_path: Path) -> None:
    from app.modules.topic_decision.data_source import load_ranking_records

    source = tmp_path / "source.csv"
    write_board_csv(source, ranks=list(range(1, 11)))

    records = load_ranking_records(source)

    assert len(records) == 10
    assert records[0].rank == 1
    assert str(records[0].source_url) == "https://example.com/source"


def test_repository_source_has_varied_content_without_demo_labels() -> None:
    from app.modules.topic_decision.data_source import load_ranking_records

    source = Path(__file__).parents[3] / "backend/data/topic_decision/mvp_source.csv"
    source_text = source.read_text(encoding="utf-8")

    records = load_ranking_records(source)

    assert len(records) == 90
    assert "演示" not in source_text
    assert len({record.title for record in records}) >= 50


def test_load_ranking_records_requires_ten_unique_ranks_per_board(tmp_path: Path) -> None:
    from app.modules.topic_decision.data_source import SourceDataError, load_ranking_records

    source = tmp_path / "source.csv"
    write_board_csv(source, ranks=[1, 2, 3, 4, 5, 6, 7, 8, 9, 9])

    with pytest.raises(SourceDataError, match="榜单排名必须覆盖1至10且不得重复"):
        load_ranking_records(source)


def test_load_ranking_records_reports_url_and_timezone_errors(tmp_path: Path) -> None:
    from app.modules.topic_decision.data_source import SourceDataError, load_ranking_records

    source = tmp_path / "source.csv"
    write_board_csv(
        source,
        ranks=list(range(1, 11)),
        source_url="not-a-url",
        collected_at="2026-08-26T08:00:00",
    )

    with pytest.raises(SourceDataError) as raised:
        load_ranking_records(source)

    assert "source_url" in str(raised.value)
    assert "collected_at" in str(raised.value)


def test_actor_board_only_accepts_actor_items(tmp_path: Path) -> None:
    from app.modules.topic_decision.data_source import SourceDataError, load_ranking_records

    source = tmp_path / "source.csv"
    write_board_csv(
        source,
        ranks=list(range(1, 11)),
        board_type="redfruit_actor",
        item_type="work",
    )

    with pytest.raises(SourceDataError, match="演员榜只能包含actor条目"):
        load_ranking_records(source)
