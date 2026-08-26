import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError

CONTRACT_PAIRS = (
    (
        Path("contracts/json-schema/topic-decision/topic-signal-analysis.schema.json"),
        Path("contracts/examples/topic-signal-analysis.valid.json"),
    ),
    (
        Path("contracts/json-schema/topic-decision/topic-candidate-draft.schema.json"),
        Path("contracts/examples/topic-candidate-draft.valid.json"),
    ),
    (
        Path("contracts/json-schema/topic-decision/topic-workspace.schema.json"),
        Path("contracts/examples/topic-workspace.valid.json"),
    ),
    (
        Path("contracts/json-schema/topic-decision/topic-candidate.schema.json"),
        Path("contracts/examples/topic-candidate.valid.json"),
    ),
    (
        Path("contracts/json-schema/material-library/material-record.schema.json"),
        Path("contracts/examples/material-record.valid.json"),
    ),
)


def validate_contracts(root: Path) -> list[str]:
    errors: list[str] = []

    for schema_path, example_path in CONTRACT_PAIRS:
        try:
            schema: dict[str, Any] = json.loads((root / schema_path).read_text(encoding="utf-8"))
            example: Any = json.loads((root / example_path).read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
        except (OSError, json.JSONDecodeError, SchemaError) as schema_error:
            errors.append(f"{schema_path}: {schema_error}")
            continue

        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        for validation_error in sorted(
            validator.iter_errors(example), key=lambda item: list(item.path)
        ):
            location = ".".join(str(part) for part in validation_error.absolute_path) or "$"
            errors.append(f"{example_path}:{location}: {validation_error.message}")

    return errors


if __name__ == "__main__":
    repository_root = Path(__file__).resolve().parents[1]
    validation_errors = validate_contracts(repository_root)
    if validation_errors:
        print("\n".join(validation_errors))
        raise SystemExit(1)
    print(f"Validated {len(CONTRACT_PAIRS)} contract examples.")
