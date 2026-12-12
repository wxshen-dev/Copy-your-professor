"""Keep transport code separate as new course workflows are added."""

import ast
from pathlib import Path


APP = Path(__file__).resolve().parents[1] / "app"


def imports(tree: ast.Module) -> list[str]:
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def test_backend_dependency_direction() -> None:
    for path in APP.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        relative = path.relative_to(APP)
        module_imports = imports(tree)
        if relative.parts[0] in {"services", "contracts", "core", "persistence", "integrations"}:
            assert not any(name == "fastapi" or name.startswith("fastapi.") for name in module_imports), relative
            assert not any(name == "app.api" or name.startswith("app.api.") for name in module_imports), relative
        if relative.parts[0] == "api":
            assert not any(name == "sqlalchemy" or name.startswith("sqlalchemy.sql") for name in module_imports), relative
            assert "app.persistence.models" not in module_imports, relative
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    assert node.func.attr not in {"execute", "scalar", "scalars", "commit", "flush", "add", "add_all"}, relative
