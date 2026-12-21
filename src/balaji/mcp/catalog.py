"""Host-owned definitions and classifications for the packaged MCP server."""

from __future__ import annotations

from .types import Tool, digest

SERVER_NAME = "balaji-local"
SERVER_VERSION = "3.0"
DESTINATION = "Balaji local database/system (this device)"


def _text(limit: int, *, required: bool = False) -> dict:
    return {"type": "string", "maxLength": limit, **({"minLength": 1} if required else {})}


def _tool(
    name: str,
    description: str,
    scope: str,
    read: bool,
    properties: dict | None = None,
    required: tuple[str, ...] = (),
    hidden: bool = False,
) -> Tool:
    schema = {"type": "object", "properties": properties or {}, "additionalProperties": False}
    if required:
        schema["required"] = list(required)
    fingerprint = digest([SERVER_NAME, SERVER_VERSION, name, description, schema, scope, read])

    def handler(args, cancel):
        from balaji.tools import perform

        return perform(name, args, cancel=cancel)

    def verifier(args, result, cancel):
        from balaji.tools import verify

        return verify(name, args, result, cancel)

    output_properties = {
        "create_task": {"id": {"type": "integer"}},
        "complete_task": {"id": {"type": "integer"}},
        "remember_fact": {"id": {"type": "integer"}},
        "list_tasks": {"tasks": {"type": "array"}},
        "search_memory": {"memories": {"type": "array"}},
        "search_documents": {"hits": {"type": "array"}},
        "list_documents": {"documents": {"type": "array"}},
    }.get(name, {})
    output_schema = {"type": "object", "properties": output_properties, "required": list(output_properties)}
    return Tool(
        "builtin",
        name,
        description,
        schema,
        scope,
        read,
        fingerprint,
        DESTINATION,
        hidden,
        version=SERVER_VERSION,
        risk="LOW" if read else "MEDIUM",
        side_effect="read" if read else "reversible",
        capabilities=(scope.split(".")[0],),
        output_schema=output_schema,
        handler=handler,
        verifier=verifier,
    )


BUILTINS = {
    tool.name: tool
    for tool in (
        _tool("get_current_time", "Get current local date and time", "time.read", True),
        _tool("get_current_date", "Get the current local date", "time.read", True),
        _tool("get_timezone", "Get the configured or host timezone", "time.read", True),
        _tool("get_uptime", "Get local system uptime", "system.read", True),
        _tool("get_network_status", "Check local network interfaces and configured policy", "network.access", True),
        _tool("list_tasks", "List local tasks", "tasks.read", True, {"include_done": {"type": "boolean"}}),
        _tool(
            "create_task",
            "Create a task (requires confirmation)",
            "tasks.write",
            False,
            {"description": _text(300, required=True)},
            ("description",),
        ),
        _tool(
            "complete_task",
            "Complete a task by ID (requires confirmation)",
            "tasks.write",
            False,
            {"task_id": {"type": "integer", "minimum": 1, "maximum": 2147483647}},
            ("task_id",),
        ),
        _tool("search_memory", "Search saved memories by keyword", "memory.read", True, {"keyword": _text(150)}),
        _tool(
            "remember_fact",
            "Save a non-sensitive user fact (requires confirmation)",
            "memory.write",
            False,
            {"fact": _text(500, required=True)},
            ("fact",),
        ),
        _tool(
            "search_documents",
            "Search local uploaded documents with citations",
            "documents.read",
            True,
            {
                "query": _text(4000, required=True),
                "semantic": {"type": "boolean"},
                "top_k": {"type": "integer", "minimum": 1, "maximum": 8},
                "query_embedding": {"type": "array", "items": {"type": "number"}, "maxItems": 8192},
            },
            ("query",),
        ),
        _tool("system_status", "Check local CPU, RAM and Ollama availability", "system.read", True),
        _tool("list_documents", "List local document metadata", "documents.read", True, hidden=True),
    )
}
