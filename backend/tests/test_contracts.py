from pathlib import Path

from scripts.validate_contracts import validate_contracts


def test_all_contract_examples_match_their_schemas() -> None:
    root = Path(__file__).resolve().parents[2]

    assert validate_contracts(root) == []
