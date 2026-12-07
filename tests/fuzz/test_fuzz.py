"""Fuzz tests for malformed battery inputs, XML payloads, and MCP frames."""

from __future__ import annotations

import json
import random

from iata_edgd_battery_gate import BatteryItem, validate_battery_item, validate_edgd_xml
from iata_edgd_battery_gate.mcp_server import MAX_FRAME_BYTES, handle_request


def test_fuzz_random_battery_inputs_never_crash() -> None:
    rng = random.Random(2026)
    uns = ["UN3480", "UN3481", "UN3090", "UN3091", "UN9999", ""]
    pis = ["965", "966", "967", "968", "969", "970", "999", ""]
    secs = ["IA", "IB", "I", "II", "III", ""]
    acs = ["PAX", "CAO", "SHIP", ""]
    for _ in range(50):
        item = BatteryItem(
            un_number=rng.choice(uns),
            packing_instruction=rng.choice(pis),
            section=rng.choice(secs),
            aircraft_type=rng.choice(acs),
            net_weight_kg=rng.uniform(-5.0, 50.0),
            soc_percent=rng.choice([None, -1.0, 15.0, 45.0, 120.0]),
        )
        res = validate_battery_item(item)
        assert isinstance(res.valid, bool)


def test_fuzz_malformed_edgd_xml_returns_structured_errors() -> None:
    samples = [
        "",
        "   ",
        "<broken",
        "<DangerousGoodsDeclaration/>",
        "<!ENTITY x 'y'><DangerousGoodsDeclaration/>",
        "<DangerousGoodsDeclaration><ConsignmentItem><NetWeightKg>abc</NetWeightKg></ConsignmentItem></DangerousGoodsDeclaration>",
    ]
    for sample in samples:
        res = validate_edgd_xml(sample)
        assert res.valid is False
        assert len(res.issues) >= 1


def test_fuzz_mcp_frame_guard_and_bad_json() -> None:
    oversized = "a" * (MAX_FRAME_BYTES + 1)
    err = handle_request(oversized)
    assert err is not None
    assert err["error"]["code"] == -32000

    bad = handle_request("{bad")
    assert bad is not None
    assert bad["error"]["code"] == -32700

    bad_ver = handle_request(json.dumps({"jsonrpc": "1.0", "id": 1, "method": "ping"}))
    assert bad_ver is not None
    assert bad_ver["error"]["code"] == -32600
