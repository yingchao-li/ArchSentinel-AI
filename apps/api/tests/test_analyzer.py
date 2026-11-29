from pathlib import Path

from archsentinel.services.analyzer import analyze_repository


def test_extracts_python_and_typescript_dependencies(tmp_path: Path) -> None:
    (tmp_path / "orders.py").write_text("from inventory.service import InventoryService\n\nclass Orders: pass\n")
    (tmp_path / "panel.ts").write_text("import { createOrder } from './client'\nexport function Panel() {}\n")
    results = analyze_repository(tmp_path)
    assert len(results) == 2
    python = next(item for item in results if item.path == "orders.py")
    typescript = next(item for item in results if item.path == "panel.ts")
    assert ("inventory.service", 1) in python.imports
    assert any(symbol.name == "Orders" and symbol.kind == "class" for symbol in python.symbols)
    assert ("./client", 1) in typescript.imports
    assert any(symbol.name == "Panel" for symbol in typescript.symbols)


def test_skips_symlinks(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.py"
    outside.write_text("print('not analyzed')")
    (tmp_path / "linked.py").symlink_to(outside)
    assert analyze_repository(tmp_path) == []
