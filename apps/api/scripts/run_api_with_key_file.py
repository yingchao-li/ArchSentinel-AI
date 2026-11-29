from __future__ import annotations

import argparse
import ast
import os
from pathlib import Path


def read_key(path: Path) -> str:
    source = path.read_text(encoding="utf-8").strip()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        tree = None
    if tree is not None:
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            value = node.value
            for target in targets:
                normalized_name = target.id.lower().replace("_", "") if isinstance(target, ast.Name) else ""
                if (
                    isinstance(target, ast.Name)
                    and normalized_name in {"deepseekapikey", "apikey", "key"}
                    and isinstance(value, ast.Constant)
                    and isinstance(value.value, str)
                    and value.value.strip()
                ):
                    return value.value.strip()
    if "\n" not in source and "=" not in source and len(source) >= 20:
        return source
    raise ValueError("Key file must contain a string assignment or a single raw key")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local API with a backend-only DeepSeek key file")
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8011)
    args = parser.parse_args()
    os.environ["DEEPSEEK_API_KEY"] = read_key(args.key_file.resolve(strict=True))
    os.environ.setdefault(
        "ARCHSENTINEL_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
    )
    import uvicorn

    uvicorn.run("archsentinel.main:app", app_dir="apps/api", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
