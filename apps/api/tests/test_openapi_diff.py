from archsentinel.services.openapi_diff import compare_openapi


def test_detects_supported_breaking_changes() -> None:
    baseline = {
        "paths": {"/orders": {"get": {"parameters": []}}, "/inventory": {"get": {}}},
        "components": {
            "schemas": {
                "Order": {"required": ["id"], "properties": {"id": {"type": "string"}, "total": {"type": "integer"}}}
            }
        },
    }
    current = {
        "paths": {"/orders": {"get": {"parameters": [{"name": "tenant", "required": True}]}}},
        "components": {
            "schemas": {
                "Order": {
                    "required": ["id", "currency"],
                    "properties": {"id": {"type": "integer"}, "currency": {"type": "string"}},
                }
            }
        },
    }
    kinds = {change["kind"] for change in compare_openapi(baseline, current)}
    assert kinds == {
        "removed_endpoint",
        "new_required_parameter",
        "removed_response_field",
        "incompatible_schema_type",
        "new_required_field",
    }
