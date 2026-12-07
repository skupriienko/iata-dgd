"""Mutation-killing tests for IATA DGR thresholds and cross-field checks."""

from __future__ import annotations

from iata_edgd_battery_gate import (
    BatteryItem,
    OverpackPackage,
    validate_battery_item,
    validate_overpack,
)


def test_mutation_un_pi_mismatch_detected() -> None:
    # UN3480 paired with PI 968 (which is for UN3090)
    item = BatteryItem("UN3480", "968", "IA", "CAO", net_weight_kg=5.0, soc_percent=20.0)
    res = validate_battery_item(item)
    assert res.valid is False
    assert any(i.code == "UN_PI_MISMATCH" for i in res.issues)


def test_mutation_missing_soc_on_un3480_detected() -> None:
    item = BatteryItem("UN3480", "965", "IA", "CAO", net_weight_kg=5.0, soc_percent=None)
    res = validate_battery_item(item)
    assert res.valid is False
    assert any(i.code == "SOC_MISSING" for i in res.issues)


def test_mutation_wh_and_lithium_gram_limits() -> None:
    high_wh = BatteryItem(
        "UN3481", "966", "II", "PAX", net_weight_kg=2.0, wh_rating=25.0, is_cell=True
    )
    assert any(i.code == "WH_RATING_EXCEEDED" for i in validate_battery_item(high_wh).issues)

    high_li = BatteryItem(
        "UN3091", "969", "II", "PAX", net_weight_kg=2.0, lithium_grams=2.5, is_cell=False
    )
    assert any(i.code == "LITHIUM_GRAMS_EXCEEDED" for i in validate_battery_item(high_li).issues)


def test_mutation_overpack_missing_marking_and_weight_mismatch() -> None:
    b1 = BatteryItem("UN3481", "966", "I", "PAX", net_weight_kg=2.0)
    res = validate_overpack(
        overpack_id="OP-99",
        packages=[OverpackPackage("P1", b1, 2)],
        declared_total_net_kg=3.0,
        has_overpack_marking=False,
    )
    codes = {i.code for i in res.issues}
    assert "MISSING_OVERPACK_MARKING" in codes
    assert "OVERPACK_WEIGHT_MISMATCH" in codes
