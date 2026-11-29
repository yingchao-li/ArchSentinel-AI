from __future__ import annotations

from typing import Any


def _schema_type(schema: dict[str, Any]) -> str | None:
    return schema.get("type") or schema.get("$ref")


def compare_openapi(baseline: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
    """Return only deterministic backward-incompatible changes supported by this MVP."""
    changes: list[dict[str, Any]] = []
    old_paths = baseline.get("paths", {})
    new_paths = current.get("paths", {})
    for path, old_operations in old_paths.items():
        if path not in new_paths:
            changes.append({"kind": "removed_endpoint", "path": path, "method": "*"})
            continue
        for method, old_operation in old_operations.items():
            method_lower = method.lower()
            if method_lower not in {"get", "post", "put", "patch", "delete", "options", "head"}:
                continue
            if method not in new_paths[path]:
                changes.append({"kind": "removed_endpoint", "path": path, "method": method.upper()})
                continue
            new_operation = new_paths[path][method]
            old_required = {item.get("name") for item in old_operation.get("parameters", []) if item.get("required")}
            for parameter in new_operation.get("parameters", []):
                if parameter.get("required") and parameter.get("name") not in old_required:
                    changes.append(
                        {
                            "kind": "new_required_parameter",
                            "path": path,
                            "method": method.upper(),
                            "field": parameter.get("name"),
                        }
                    )

    old_schemas = baseline.get("components", {}).get("schemas", {})
    new_schemas = current.get("components", {}).get("schemas", {})
    for schema_name, old_schema in old_schemas.items():
        new_schema = new_schemas.get(schema_name)
        if not new_schema:
            continue
        old_properties = old_schema.get("properties", {})
        new_properties = new_schema.get("properties", {})
        for field, old_field in old_properties.items():
            if field not in new_properties:
                changes.append({"kind": "removed_response_field", "schema": schema_name, "field": field})
            elif _schema_type(old_field) != _schema_type(new_properties[field]):
                changes.append(
                    {
                        "kind": "incompatible_schema_type",
                        "schema": schema_name,
                        "field": field,
                        "from": _schema_type(old_field),
                        "to": _schema_type(new_properties[field]),
                    }
                )
        old_required = set(old_schema.get("required", []))
        for field in set(new_schema.get("required", [])) - old_required:
            changes.append({"kind": "new_required_field", "schema": schema_name, "field": field})
    return changes
