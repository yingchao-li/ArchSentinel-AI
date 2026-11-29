from __future__ import annotations

import argparse
from pathlib import Path

from archsentinel.database import SessionLocal
from archsentinel.services.benchmark_export import export_run


def main() -> None:
    parser = argparse.ArgumentParser(description="Export one completed real benchmark run")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", type=Path, default=Path("benchmark-export"))
    args = parser.parse_args()
    with SessionLocal() as session:
        paths = export_run(session, args.run_id, args.output.resolve())
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
