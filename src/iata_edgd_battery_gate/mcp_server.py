"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for iata-edgd-battery-gate."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from . import __version__
from .engine import (
    check_soc_limit,
    compute_q_value,
    validate_battery_item,
    validate_edgd_xml,
    validate_overpack,
)
from .models import BatteryItem, OverpackPackage

MCP_PROTOCOL_VERSION = "2026-07-28"
MAX_FRAME_BYTES = 4 * 1024 * 1024  # 4 MiB guard

TOOLS: list[dict[str, Any]] = [
    {
        "name": "validate_battery_item",
        "description": (
            "Validate UN 3480/3481/3090/3091 lithium battery against PI 965-970 and SoC."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "un_number": {"type": "string"},
                "packing_instruction": {"type": "string"},
                "section": {"type": "string"},
                "aircraft_type": {"type": "string"},
                "net_weight_kg": {"type": "number"},
                "soc_percent": {"type": "number"},
                "wh_rating": {"type": "number"},
                "lithium_grams": {"type": "number"},
                "is_cell": {"type": "boolean"},
                "state_approval_ref": {"type": "string"},
            },
            "required": [
                "un_number",
                "packing_instruction",
                "section",
                "aircraft_type",
                "net_weight_kg",
            ],
        },
    },
    {
        "name": "check_soc_limit",
        "description": (
            "Check IATA <=30% State-of-Charge limit for UN3480/PI 965 and UN3481/PI 966."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "un_number": {"type": "string"},
                "packing_instruction": {"type": "string"},
                "soc_percent": {"type": "number"},
                "state_approval_ref": {"type": "string"},
            },
            "required": ["un_number", "packing_instruction"],
        },
    },
    {
        "name": "compute_q_value",
        "description": "Compute IATA DGR 5.0.2.11 Q-value <= 1.0 across consignment items.",
        "inputSchema": {
            "type": "object",
            "properties": {"items": {"type": "array", "items": {"type": "object"}}},
            "required": ["items"],
        },
    },
    {
        "name": "validate_overpack",
        "description": "Validate Overpack marking, total net weight, and Q-value.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "overpack_id": {"type": "string"},
                "packages": {"type": "array", "items": {"type": "object"}},
                "declared_total_net_kg": {"type": "number"},
                "has_overpack_marking": {"type": "boolean"},
            },
            "required": ["overpack_id", "packages"],
        },
    },
    {
        "name": "validate_edgd_xml",
        "description": "Safely parse and validate an IATA e-DGD XML payload.",
        "inputSchema": {
            "type": "object",
            "properties": {"xml_text": {"type": "string"}},
            "required": ["xml_text"],
        },
    },
]


def _item_from_dict(raw: dict[str, Any]) -> BatteryItem:
    return BatteryItem(
        un_number=str(raw["un_number"]),
        packing_instruction=str(raw["packing_instruction"]),
        section=str(raw["section"]),
        aircraft_type=str(raw["aircraft_type"]),
        net_weight_kg=float(raw["net_weight_kg"]),
        soc_percent=float(raw["soc_percent"]) if raw.get("soc_percent") is not None else None,
        wh_rating=float(raw["wh_rating"]) if raw.get("wh_rating") is not None else None,
        lithium_grams=(
            float(raw["lithium_grams"]) if raw.get("lithium_grams") is not None else None
        ),
        is_cell=bool(raw.get("is_cell", False)),
        state_approval_ref=str(raw.get("state_approval_ref", "")),
    )


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "validate_battery_item":
        return validate_battery_item(_item_from_dict(args)).to_dict()

    if name == "check_soc_limit":
        soc = float(args["soc_percent"]) if args.get("soc_percent") is not None else None
        issues = check_soc_limit(
            un_number=str(args["un_number"]),
            packing_instruction=str(args["packing_instruction"]),
            soc_percent=soc,
            state_approval_ref=str(args.get("state_approval_ref", "")),
        )
        return {"valid": len(issues) == 0, "issues": [i.to_dict() for i in issues]}

    if name == "compute_q_value":
        raw_items = args.get("items")
        if not isinstance(raw_items, list):
            raise ValueError("'items' must be a list")
        items = [_item_from_dict(obj) for obj in raw_items]
        return compute_q_value(items).to_dict()

    if name == "validate_overpack":
        raw_pkgs = args.get("packages")
        if not isinstance(raw_pkgs, list):
            raise ValueError("'packages' must be a list")
        pkgs = [
            OverpackPackage(
                package_id=str(p.get("package_id", "")),
                item=_item_from_dict(p["item"]),
                quantity=int(p.get("quantity", 1)),
            )
            for p in raw_pkgs
        ]
        declared = (
            float(args["declared_total_net_kg"])
            if args.get("declared_total_net_kg") is not None
            else None
        )
        return validate_overpack(
            overpack_id=str(args["overpack_id"]),
            packages=pkgs,
            declared_total_net_kg=declared,
            has_overpack_marking=bool(args.get("has_overpack_marking", True)),
        ).to_dict()

    if name == "validate_edgd_xml":
        return validate_edgd_xml(str(args["xml_text"])).to_dict()

    raise KeyError(f"Unknown tool: {name}")


def handle_request(raw_line: str) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request line."""
    if len(raw_line.encode("utf-8")) > MAX_FRAME_BYTES:
        return _jsonrpc_error(None, -32000, "Frame exceeds 4 MiB limit")

    try:
        msg = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        return _jsonrpc_error(None, -32700, f"Parse error: {exc}")

    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _jsonrpc_error(None, -32600, "Invalid JSON-RPC 2.0 request")

    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {
                    "name": "iata-edgd-battery-gate-mcp",
                    "version": __version__,
                },
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        if not isinstance(params, dict) or "name" not in params:
            return _jsonrpc_error(req_id, -32602, "Missing tool name")
        tool_name = str(params["name"])
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Tool arguments must be an object")
        try:
            payload = _call_tool(tool_name, arguments)
        except KeyError as exc:
            return _jsonrpc_error(req_id, -32601, str(exc))
        except (ValueError, TypeError) as exc:
            return _jsonrpc_error(req_id, -32602, f"Invalid arguments: {exc}")
        return _jsonrpc_result(
            req_id,
            {
                "content": [{"type": "text", "text": json.dumps(payload)}],
                "structuredContent": payload,
                "isError": False,
            },
        )

    if req_id is None:
        return None
    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def serve_stdio(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    """Run MCP 2026-07-28 stdio loop until EOF."""
    while True:
        line = stdin.readline(MAX_FRAME_BYTES + 2)
        if not line:
            break
        stripped = line.rstrip("\r\n")
        if not stripped:
            continue
        response = handle_request(stripped)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
    return 0


def main() -> int:
    """Entrypoint for iata-edgd-battery-gate-mcp."""
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
