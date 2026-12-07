"""Property-based invariant tests for IATA e-DGD battery rules."""

from __future__ import annotations

from iata_edgd_battery_gate import (
    PI_RULES,
    BatteryItem,
    compute_q_value,
    validate_battery_item,
    validate_edgd_xml,
)


def test_property_soc_boundary_at_30_percent() -> None:
    for soc in (0.0, 10.0, 29.99, 30.0):
        item = BatteryItem("UN3480", "965", "IA", "CAO", net_weight_kg=5.0, soc_percent=soc)
        assert validate_battery_item(item).valid is True

    for soc in (30.01, 31.0, 50.0, 100.0):
        item = BatteryItem("UN3480", "965", "IA", "CAO", net_weight_kg=5.0, soc_percent=soc)
        assert validate_battery_item(item).valid is False


def test_property_all_pi_rules_reject_non_positive_weight() -> None:
    for pi, rule in PI_RULES.items():
        section = next(iter(rule.limits_kg))
        item = BatteryItem(
            un_number=rule.un_number,
            packing_instruction=pi,
            section=section,
            aircraft_type="CAO",
            net_weight_kg=0.0,
            soc_percent=20.0 if rule.soc_mandatory else None,
        )
        res = validate_battery_item(item)
        assert res.valid is False
        assert any(i.code == "INVALID_NET_WEIGHT" for i in res.issues)


def test_property_q_value_additive_linearity() -> None:
    items = [BatteryItem("UN3481", "966", "I", "PAX", net_weight_kg=1.0) for _ in range(5)]
    res = compute_q_value(items)
    assert res.valid is True
    assert res.q_value == 1.0


def test_property_edgd_digest_deterministic() -> None:
    xml_doc = """<DangerousGoodsDeclaration>
      <DeclarationID>D-1</DeclarationID>
      <AircraftType>CAO</AircraftType>
      <ConsignmentItem>
        <UNNumber>UN3480</UNNumber>
        <PackingInstruction>965</PackingInstruction>
        <Section>IA</Section>
        <NetWeightKg>10.0</NetWeightKg>
        <StateOfChargePercent>20.0</StateOfChargePercent>
      </ConsignmentItem>
    </DangerousGoodsDeclaration>"""
    r1 = validate_edgd_xml(xml_doc)
    r2 = validate_edgd_xml(xml_doc)
    assert r1.declaration_digest == r2.declaration_digest
