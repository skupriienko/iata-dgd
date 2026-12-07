"""Unit tests for IATA e-DGD & Lithium Battery Gate."""

from __future__ import annotations

import hashlib
import hmac

import pytest

from iata_edgd_battery_gate import (
    BatteryItem,
    OverpackPackage,
    check_license,
    compute_q_value,
    validate_battery_item,
    validate_edgd_xml,
    validate_overpack,
)


def test_un3480_pi965_valid_cao_under_30_soc() -> None:
    item = BatteryItem(
        un_number="UN3480",
        packing_instruction="965",
        section="IA",
        aircraft_type="CAO",
        net_weight_kg=25.0,
        soc_percent=28.5,
    )
    res = validate_battery_item(item)
    assert res.valid is True
    assert res.max_net_weight_kg == 35.0


def test_un3480_pi965_rejects_pax_and_high_soc() -> None:
    item = BatteryItem(
        un_number="UN3480",
        packing_instruction="965",
        section="IB",
        aircraft_type="PAX",
        net_weight_kg=5.0,
        soc_percent=45.0,
    )
    res = validate_battery_item(item)
    assert res.valid is False
    codes = {i.code for i in res.issues}
    assert "PAX_FORBIDDEN_CAO_REQUIRED" in codes
    assert "SOC_LIMIT_EXCEEDED" in codes


def test_un3090_pi968_lithium_metal_limits() -> None:
    ok_item = BatteryItem(
        un_number="UN3090",
        packing_instruction="968",
        section="II",
        aircraft_type="CAO",
        net_weight_kg=2.0,
        lithium_grams=1.5,
        is_cell=False,
    )
    assert validate_battery_item(ok_item).valid is True

    over_weight = BatteryItem(
        un_number="UN3090",
        packing_instruction="968",
        section="II",
        aircraft_type="CAO",
        net_weight_kg=3.0,
        lithium_grams=1.5,
        is_cell=False,
    )
    res = validate_battery_item(over_weight)
    assert res.valid is False
    assert any(i.code == "NET_WEIGHT_EXCEEDED" for i in res.issues)


def test_overpack_and_q_value() -> None:
    b1 = BatteryItem("UN3481", "966", "I", "PAX", net_weight_kg=2.5)
    b2 = BatteryItem("UN3481", "967", "I", "PAX", net_weight_kg=2.0)
    ov = validate_overpack(
        overpack_id="OP-001",
        packages=[OverpackPackage("PKG-1", b1, 1), OverpackPackage("PKG-2", b2, 1)],
        declared_total_net_kg=4.5,
        has_overpack_marking=True,
    )
    assert ov.valid is True
    assert ov.q_value == 0.9

    q_over = compute_q_value(
        [
            BatteryItem("UN3481", "966", "I", "PAX", net_weight_kg=3.0),
            BatteryItem("UN3481", "967", "I", "PAX", net_weight_kg=3.0),
        ]
    )
    assert q_over.valid is False
    assert any(i.code == "Q_VALUE_EXCEEDED" for i in q_over.issues)


def test_edgd_xml_valid_and_xxe_rejected() -> None:
    xml_doc = """<?xml version="1.0" encoding="UTF-8"?>
    <DangerousGoodsDeclaration>
      <DeclarationID>EDGD-2026-001</DeclarationID>
      <AircraftType>CAO</AircraftType>
      <ConsignmentItem>
        <UNNumber>UN3480</UNNumber>
        <PackingInstruction>965</PackingInstruction>
        <Section>IA</Section>
        <NetWeightKg>12.5</NetWeightKg>
        <StateOfChargePercent>25.0</StateOfChargePercent>
      </ConsignmentItem>
    </DangerousGoodsDeclaration>"""
    res = validate_edgd_xml(xml_doc)
    assert res.valid is True
    assert len(res.declaration_digest) == 64

    xxe_doc = '<!DOCTYPE foo [<!ENTITY xxe "bar">]><DangerousGoodsDeclaration/>'
    xxe_res = validate_edgd_xml(xxe_doc)
    assert xxe_res.valid is False
    assert any(i.code == "UNSAFE_XML_ENTITY" for i in xxe_res.issues)


def test_license_guard_modes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("IATA_EDGD_GATE_ENFORCE_LICENSE", raising=False)
    assert check_license().authorized is True

    monkeypatch.setenv("IATA_EDGD_GATE_ENFORCE_LICENSE", "1")
    monkeypatch.delenv("IATA_EDGD_GATE_LICENSE", raising=False)
    assert check_license().authorized is False

    secret = "iata-secret"
    payload = "iata_edgd_live_carrier1"
    sig = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    monkeypatch.setenv("IATA_EDGD_GATE_SIGNING_SECRET", secret)
    assert check_license(f"{payload}.{sig}").authorized is True
    assert check_license(f"{payload}.bad").authorized is False
