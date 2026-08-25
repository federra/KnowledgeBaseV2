import json
import shutil
from pathlib import Path

from scripts.validate_contracts import validate_contracts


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
