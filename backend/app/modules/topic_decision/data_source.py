import csv
from collections import Counter, defaultdict
from pathlib import Path
from typing import Final

from pydantic import ValidationError

from app.modules.topic_decision.schemas import BoardType, RankingRecord

CSV_COLUMNS: Final[tuple[str, ...]] = (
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
)


class SourceDataError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("；".join(errors))


def load_ranking_records(path: Path) -> list[RankingRecord]:
    if not path.exists():
        raise SourceDataError([f"数据源不存在: {path}"])

    records: list[RankingRecord] = []
    errors: list[str] = []
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if tuple(reader.fieldnames or ()) != CSV_COLUMNS:
            raise SourceDataError(["CSV列必须与开发文档定义完全一致"])

        for line_number, raw_row in enumerate(reader, start=2):
            row = dict(raw_row)
            row["metric_value"] = row.get("metric_value") or None
            row["source_url"] = row.get("source_url") or None
            try:
                records.append(RankingRecord.model_validate(row))
            except ValidationError as validation_error:
                for issue in validation_error.errors():
                    field = ".".join(str(part) for part in issue["loc"])
                    errors.append(f"第{line_number}行 {field}: {issue['msg']}")

    errors.extend(_validate_unique_record_ids(records))
    errors.extend(_validate_board_ranks(records))
    if errors:
        raise SourceDataError(errors)
    return records


def _validate_unique_record_ids(records: list[RankingRecord]) -> list[str]:
    counts = Counter(record.record_id for record in records)
    duplicates = sorted(record_id for record_id, count in counts.items() if count > 1)
    if not duplicates:
        return []
    return [f"record_id必须全局唯一: {', '.join(duplicates)}"]


def _validate_board_ranks(records: list[RankingRecord]) -> list[str]:
    ranks_by_board: dict[BoardType, list[int]] = defaultdict(list)
    for record in records:
        ranks_by_board[record.board_type].append(record.rank)

    expected = list(range(1, 11))
    return [
        f"{board.value}: 榜单排名必须覆盖1至10且不得重复"
        for board, ranks in sorted(ranks_by_board.items(), key=lambda item: item[0].value)
        if sorted(ranks) != expected
    ]
