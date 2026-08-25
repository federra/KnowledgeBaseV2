import argparse
import json
from pathlib import Path

from app.main import app


def render_openapi() -> str:
    return json.dumps(app.openapi(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export or verify the FastAPI OpenAPI snapshot")
    parser.add_argument("--check", action="store_true", help="fail when the snapshot is stale")
    arguments = parser.parse_args()
    repository_root = Path(__file__).resolve().parents[1]
    snapshot_path = repository_root / "contracts/openapi/openapi.json"
    rendered = render_openapi()

    if arguments.check:
        if not snapshot_path.exists() or snapshot_path.read_text(encoding="utf-8") != rendered:
            print(
                "OpenAPI snapshot is stale. "
                "Run: backend/.venv/bin/python -m scripts.export_openapi"
            )
            raise SystemExit(1)
        print("OpenAPI snapshot is current.")
    else:
        snapshot_path.write_text(rendered, encoding="utf-8")
        print(f"Wrote {snapshot_path.relative_to(repository_root)}")
