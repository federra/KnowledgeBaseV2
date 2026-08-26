import json
import shutil
from pathlib import Path

from scripts.validate_contracts import CONTRACT_PAIRS, validate_contracts


def test_all_topic_decision_contracts_are_registered() -> None:
    registered = {str(schema) for schema, _ in CONTRACT_PAIRS}

    assert (
        "contracts/json-schema/topic-decision/topic-signal-analysis.schema.json"
        in registered
    )
    assert (
        "contracts/json-schema/topic-decision/topic-candidate-draft.schema.json"
        in registered
    )
    assert "contracts/json-schema/topic-decision/topic-workspace.schema.json" in registered


def test_all_contract_examples_match_their_schemas() -> None:
    root = Path(__file__).resolve().parents[2]

    assert validate_contracts(root) == []


def test_contract_validation_rejects_invalid_date_time(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shutil.copytree(root / "contracts", tmp_path / "contracts")
    example_path = tmp_path / "contracts/examples/material-record.valid.json"
    example = json.loads(example_path.read_text(encoding="utf-8"))
    example["created_at"] = "not-a-date"
    example_path.write_text(json.dumps(example), encoding="utf-8")

    errors = validate_contracts(tmp_path)

    assert any("created_at" in error and "date-time" in error for error in errors)


def test_contract_validation_rejects_invalid_uri(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shutil.copytree(root / "contracts", tmp_path / "contracts")
    example_path = tmp_path / "contracts/examples/topic-candidate.valid.json"
    example = json.loads(example_path.read_text(encoding="utf-8"))
    example["positive_evidence"][0]["source_url"] = "not-a-uri"
    example_path.write_text(json.dumps(example), encoding="utf-8")

    errors = validate_contracts(tmp_path)

    assert any("source_url" in error and "uri" in error for error in errors)


def test_topic_signal_contract_rejects_unknown_emotion(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shutil.copytree(root / "contracts", tmp_path / "contracts")
    example_path = tmp_path / "contracts/examples/topic-signal-analysis.valid.json"
    example = json.loads(example_path.read_text(encoding="utf-8"))
    example["primary_emotion"] = "焦虑"
    example_path.write_text(json.dumps(example, ensure_ascii=False), encoding="utf-8")

    errors = validate_contracts(tmp_path)

    assert any("primary_emotion" in error and "焦虑" in error for error in errors)


def test_topic_candidate_draft_requires_counter_action(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shutil.copytree(root / "contracts", tmp_path / "contracts")
    example_path = tmp_path / "contracts/examples/topic-candidate-draft.valid.json"
    example = json.loads(example_path.read_text(encoding="utf-8"))
    del example["counter_action"]
    example_path.write_text(json.dumps(example, ensure_ascii=False), encoding="utf-8")

    errors = validate_contracts(tmp_path)

    assert any("counter_action" in error and "required" in error for error in errors)


def test_topic_candidate_draft_rejects_undeclared_fields(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shutil.copytree(root / "contracts", tmp_path / "contracts")
    example_path = tmp_path / "contracts/examples/topic-candidate-draft.valid.json"
    example = json.loads(example_path.read_text(encoding="utf-8"))
    example["invented_score"] = 99
    example_path.write_text(json.dumps(example, ensure_ascii=False), encoding="utf-8")

    errors = validate_contracts(tmp_path)

    assert any("invented_score" in error and "not allowed" in error for error in errors)


def test_topic_workspace_requires_calculation_version(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shutil.copytree(root / "contracts", tmp_path / "contracts")
    example_path = tmp_path / "contracts/examples/topic-workspace.valid.json"
    example = json.loads(example_path.read_text(encoding="utf-8"))
    del example["calculation_version"]
    example_path.write_text(json.dumps(example, ensure_ascii=False), encoding="utf-8")

    errors = validate_contracts(tmp_path)

    assert any("calculation_version" in error and "required" in error for error in errors)
