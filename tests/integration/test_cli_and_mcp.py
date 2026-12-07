"""Integration tests for CLI subcommands and MCP 2026-07-28 stdio server."""

from __future__ import annotations

import io
import json
from pathlib import Path

from iata_edgd_battery_gate.cli import main as cli_main
from iata_edgd_battery_gate.mcp_server import MCP_PROTOCOL_VERSION, serve_stdio


def test_integration_cli_end_to_end(tmp_path: Path) -> None:
    assert (
        cli_main(
            [
                "check-battery",
                "--un",
                "UN3480",
                "--pi",
                "965",
                "--section",
                "IA",
                "--aircraft",
                "CAO",
                "--net-kg",
                "10.0",
                "--soc",
                "25.0",
            ]
        )
        == 0
    )
    assert (
        cli_main(
            [
                "check-battery",
                "--un",
                "UN3480",
                "--pi",
                "965",
                "--section",
                "IA",
                "--aircraft",
                "PAX",
                "--net-kg",
                "10.0",
                "--soc",
                "25.0",
            ]
        )
        == 1
    )

    xml_path = tmp_path / "edgd.xml"
    xml_path.write_text(
        """<DangerousGoodsDeclaration>
          <DeclarationID>D-100</DeclarationID>
          <AircraftType>CAO</AircraftType>
          <ConsignmentItem>
            <UNNumber>UN3480</UNNumber>
            <PackingInstruction>965</PackingInstruction>
            <Section>IA</Section>
            <NetWeightKg>10.0</NetWeightKg>
            <StateOfChargePercent>25.0</StateOfChargePercent>
          </ConsignmentItem>
        </DangerousGoodsDeclaration>""",
        encoding="utf-8",
    )
    assert cli_main(["validate-edgd", "--xml-file", str(xml_path)]) == 0

    ov_path = tmp_path / "overpack.json"
    ov_path.write_text(
        json.dumps(
            {
                "overpack_id": "OP-1",
                "declared_total_net_kg": 2.0,
                "has_overpack_marking": True,
                "packages": [
                    {
                        "package_id": "P-1",
                        "quantity": 1,
                        "item": {
                            "un_number": "UN3481",
                            "packing_instruction": "966",
                            "section": "I",
                            "aircraft_type": "PAX",
                            "net_weight_kg": 2.0,
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    assert cli_main(["check-overpack", "--overpack-json", str(ov_path)]) == 0
    assert cli_main(["check-license"]) == 0


def test_integration_mcp_stdio_session() -> None:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "validate_battery_item",
                "arguments": {
                    "un_number": "UN3480",
                    "packing_instruction": "965",
                    "section": "IA",
                    "aircraft_type": "CAO",
                    "net_weight_kg": 15.0,
                    "soc_percent": 29.0,
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "check_soc_limit",
                "arguments": {
                    "un_number": "UN3480",
                    "packing_instruction": "965",
                    "soc_percent": 40.0,
                },
            },
        },
    ]
    stdin = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
    stdout = io.StringIO()
    assert serve_stdio(stdin=stdin, stdout=stdout) == 0

    lines = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
    assert len(lines) == 5
    assert lines[0]["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    assert lines[1]["result"] == {}
    assert len(lines[2]["result"]["tools"]) >= 4
    assert lines[3]["result"]["structuredContent"]["valid"] is True
    assert lines[4]["result"]["structuredContent"]["valid"] is False
