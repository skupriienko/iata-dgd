"""Core IATA DGR e-DGD & Lithium Battery validation engine."""

from __future__ import annotations

import hashlib
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from .models import (
    BatteryItem,
    BatteryValidationResult,
    EdgdXmlResult,
    GateIssue,
    OverpackPackage,
    OverpackResult,
    QValueResult,
)

_UNSAFE_XML_RE = re.compile(r"<!\s*(DOCTYPE|ENTITY)\b", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class PackingRule:
    """IATA DGR Packing Instruction rule specification."""

    pi: str
    un_number: str
    chemistry: str
    cao_only: bool
    soc_mandatory: bool
    limits_kg: dict[str, tuple[float | None, float | None]]  # section -> (pax_max, cao_max)


PI_RULES: dict[str, PackingRule] = {
    "965": PackingRule(
        pi="965",
        un_number="UN3480",
        chemistry="li-ion",
        cao_only=True,
        soc_mandatory=True,
        limits_kg={"IA": (None, 35.0), "IB": (None, 10.0), "II": (None, 10.0)},
    ),
    "966": PackingRule(
        pi="966",
        un_number="UN3481",
        chemistry="li-ion",
        cao_only=False,
        soc_mandatory=False,
        limits_kg={"I": (5.0, 35.0), "II": (5.0, 5.0)},
    ),
    "967": PackingRule(
        pi="967",
        un_number="UN3481",
        chemistry="li-ion",
        cao_only=False,
        soc_mandatory=False,
        limits_kg={"I": (5.0, 35.0), "II": (5.0, 5.0)},
    ),
    "968": PackingRule(
        pi="968",
        un_number="UN3090",
        chemistry="li-metal",
        cao_only=True,
        soc_mandatory=False,
        limits_kg={"IA": (None, 35.0), "IB": (None, 2.5), "II": (None, 2.5)},
    ),
    "969": PackingRule(
        pi="969",
        un_number="UN3091",
        chemistry="li-metal",
        cao_only=False,
        soc_mandatory=False,
        limits_kg={"I": (5.0, 35.0), "II": (5.0, 5.0)},
    ),
    "970": PackingRule(
        pi="970",
        un_number="UN3091",
        chemistry="li-metal",
        cao_only=False,
        soc_mandatory=False,
        limits_kg={"I": (5.0, 35.0), "II": (5.0, 5.0)},
    ),
}


def _normalize_un(raw: str) -> str:
    cleaned = raw.strip().upper().replace(" ", "")
    if cleaned.isdigit() and len(cleaned) == 4:
        return f"UN{cleaned}"
    return cleaned


def _normalize_pi(raw: str) -> str:
    cleaned = raw.strip().upper()
    if cleaned.startswith("PI"):
        cleaned = cleaned[2:].strip()
    return cleaned


def check_soc_limit(
    un_number: str,
    packing_instruction: str,
    soc_percent: float | None,
    state_approval_ref: str = "",
) -> list[GateIssue]:
    """Validate IATA <=30% State-of-Charge rule."""
    un = _normalize_un(un_number)
    pi = _normalize_pi(packing_instruction)
    issues: list[GateIssue] = []

    if soc_percent is not None and (
        not math.isfinite(soc_percent) or soc_percent < 0.0 or soc_percent > 100.0
    ):
        issues.append(
            GateIssue(
                code="INVALID_SOC_RANGE",
                message=f"SoC must be between 0 and 100%, got {soc_percent}",
                field="soc_percent",
            )
        )
        return issues

    if pi == "965" or un == "UN3480":
        if soc_percent is None:
            issues.append(
                GateIssue(
                    code="SOC_MISSING",
                    message="UN3480 / PI 965 requires an explicit State-of-Charge declaration",
                    field="soc_percent",
                )
            )
        elif soc_percent > 30.0 and not state_approval_ref.strip():
            issues.append(
                GateIssue(
                    code="SOC_LIMIT_EXCEEDED",
                    message=f"UN3480 / PI 965 SoC {soc_percent:.1f}% exceeds 30.0% limit",
                    field="soc_percent",
                )
            )
    elif pi == "966" and soc_percent is not None and soc_percent > 30.0 and not state_approval_ref:
        issues.append(
            GateIssue(
                code="SOC_ADVISORY_EXCEEDED",
                message=f"PI 966 declared SoC {soc_percent:.1f}% exceeds 30.0% threshold",
                field="soc_percent",
            )
        )

    return issues


def validate_battery_item(item: BatteryItem) -> BatteryValidationResult:
    """Validate a lithium battery item against IATA DGR PI 965-970 and SoC rules."""
    un = _normalize_un(item.un_number)
    pi = _normalize_pi(item.packing_instruction)
    section = item.section.strip().upper()
    aircraft = item.aircraft_type.strip().upper()
    issues: list[GateIssue] = []

    rule = PI_RULES.get(pi)
    if rule is None:
        issues.append(
            GateIssue(
                code="UNKNOWN_PI",
                message=f"Unsupported Packing Instruction {pi!r}; expected 965-970",
                field="packing_instruction",
            )
        )
        return BatteryValidationResult(
            valid=False,
            un_number=un,
            packing_instruction=pi,
            section=section,
            aircraft_type=aircraft,
            max_net_weight_kg=None,
            issues=tuple(issues),
        )

    if un != rule.un_number:
        issues.append(
            GateIssue(
                code="UN_PI_MISMATCH",
                message=f"PI {pi} requires {rule.un_number}, got {un}",
                field="un_number",
            )
        )

    if aircraft not in ("PAX", "CAO"):
        issues.append(
            GateIssue(
                code="INVALID_AIRCRAFT_TYPE",
                message=f"Aircraft type must be PAX or CAO, got {aircraft!r}",
                field="aircraft_type",
            )
        )
    elif rule.cao_only and aircraft == "PAX":
        issues.append(
            GateIssue(
                code="PAX_FORBIDDEN_CAO_REQUIRED",
                message=f"{rule.un_number} / PI {pi} is forbidden on PAX; CAO required",
                field="aircraft_type",
            )
        )

    max_kg: float | None = None
    if section not in rule.limits_kg:
        issues.append(
            GateIssue(
                code="INVALID_SECTION",
                message=f"Section {section!r} invalid for PI {pi}; expected {list(rule.limits_kg)}",
                field="section",
            )
        )
    else:
        pax_max, cao_max = rule.limits_kg[section]
        max_kg = pax_max if aircraft == "PAX" else cao_max
        if max_kg is not None:
            if not math.isfinite(item.net_weight_kg) or item.net_weight_kg <= 0.0:
                issues.append(
                    GateIssue(
                        code="INVALID_NET_WEIGHT",
                        message=f"Net weight must be > 0 kg, got {item.net_weight_kg}",
                        field="net_weight_kg",
                    )
                )
            elif item.net_weight_kg > max_kg:
                issues.append(
                    GateIssue(
                        code="NET_WEIGHT_EXCEEDED",
                        message=(
                            f"Net weight {item.net_weight_kg:.2f} kg exceeds PI {pi} "
                            f"Section {section} {aircraft} limit of {max_kg:.2f} kg"
                        ),
                        field="net_weight_kg",
                    )
                )

    # Energy / lithium content limits for Section II / IB
    if section in ("IB", "II"):
        if rule.chemistry == "li-ion" and item.wh_rating is not None:
            wh_limit = 20.0 if item.is_cell else 100.0
            if item.wh_rating > wh_limit:
                issues.append(
                    GateIssue(
                        code="WH_RATING_EXCEEDED",
                        message=(
                            f"Wh rating {item.wh_rating:.1f} Wh exceeds Section {section} "
                            f"limit of {wh_limit:.1f} Wh"
                        ),
                        field="wh_rating",
                    )
                )
        elif rule.chemistry == "li-metal" and item.lithium_grams is not None:
            g_limit = 1.0 if item.is_cell else 2.0
            if item.lithium_grams > g_limit:
                issues.append(
                    GateIssue(
                        code="LITHIUM_GRAMS_EXCEEDED",
                        message=(
                            f"Lithium content {item.lithium_grams:.2f} g exceeds Section {section} "
                            f"limit of {g_limit:.2f} g"
                        ),
                        field="lithium_grams",
                    )
                )

    issues.extend(
        check_soc_limit(
            un_number=un,
            packing_instruction=pi,
            soc_percent=item.soc_percent,
            state_approval_ref=item.state_approval_ref,
        )
    )

    return BatteryValidationResult(
        valid=len(issues) == 0,
        un_number=un,
        packing_instruction=pi,
        section=section,
        aircraft_type=aircraft,
        max_net_weight_kg=max_kg,
        issues=tuple(issues),
    )


def compute_q_value(items: list[BatteryItem]) -> QValueResult:
    """Compute IATA DGR 5.0.2.11 Q-value = sum(n_i / M_i) <= 1.0."""
    issues: list[GateIssue] = []
    if not items:
        issues.append(GateIssue(code="EMPTY_ITEMS", message="At least one item is required"))
        return QValueResult(valid=False, q_value=0.0, item_count=0, issues=tuple(issues))

    q_sum = 0.0
    for idx, item in enumerate(items):
        res = validate_battery_item(item)
        if not res.valid:
            for issue in res.issues:
                issues.append(
                    GateIssue(
                        code=issue.code,
                        message=f"Item[{idx}]: {issue.message}",
                        field=issue.field,
                    )
                )
        if res.max_net_weight_kg and res.max_net_weight_kg > 0:
            q_sum += item.net_weight_kg / res.max_net_weight_kg

    q_rounded = round(q_sum, 4)
    if q_rounded > 1.0:
        issues.append(
            GateIssue(
                code="Q_VALUE_EXCEEDED",
                message=f"Q-value {q_rounded:.4f} exceeds 1.0000 limit",
                field="q_value",
            )
        )

    return QValueResult(
        valid=len(issues) == 0,
        q_value=q_rounded,
        item_count=len(items),
        issues=tuple(issues),
    )


def validate_overpack(
    overpack_id: str,
    packages: list[OverpackPackage],
    declared_total_net_kg: float | None = None,
    has_overpack_marking: bool = True,
) -> OverpackResult:
    """Validate an IATA Overpack consolidation, total net weight, and Q-value."""
    issues: list[GateIssue] = []
    if not overpack_id.strip():
        issues.append(
            GateIssue(
                code="EMPTY_OVERPACK_ID",
                message="Overpack ID is required",
                field="overpack_id",
            )
        )
    if not has_overpack_marking:
        issues.append(
            GateIssue(
                code="MISSING_OVERPACK_MARKING",
                message="Overpack must carry 'OVERPACK' marking",
                field="has_overpack_marking",
            )
        )
    if not packages:
        issues.append(
            GateIssue(code="EMPTY_OVERPACK", message="Overpack must contain at least one package")
        )
        return OverpackResult(
            valid=False,
            overpack_id=overpack_id,
            total_net_weight_kg=0.0,
            q_value=0.0,
            issues=tuple(issues),
        )

    expanded_items: list[BatteryItem] = []
    total_kg = 0.0
    for pkg in packages:
        if pkg.quantity <= 0:
            issues.append(
                GateIssue(
                    code="INVALID_PACKAGE_QTY",
                    message=f"Package {pkg.package_id} quantity must be >= 1",
                    field="quantity",
                )
            )
            continue
        total_kg += pkg.item.net_weight_kg * pkg.quantity
        for _ in range(pkg.quantity):
            expanded_items.append(pkg.item)

    total_kg = round(total_kg, 4)
    if declared_total_net_kg is not None and abs(declared_total_net_kg - total_kg) > 0.01:
        issues.append(
            GateIssue(
                code="OVERPACK_WEIGHT_MISMATCH",
                message=(
                    f"Declared overpack net weight {declared_total_net_kg:.2f} kg != "
                    f"sum of packages {total_kg:.2f} kg"
                ),
                field="declared_total_net_kg",
            )
        )

    q_res = compute_q_value(expanded_items)
    issues.extend(q_res.issues)

    return OverpackResult(
        valid=len(issues) == 0,
        overpack_id=overpack_id.strip(),
        total_net_weight_kg=total_kg,
        q_value=q_res.q_value,
        issues=tuple(issues),
    )


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _child_text(node: ET.Element, local_name: str, default: str = "") -> str:
    for elem in node.iter():
        if _local_name(elem.tag) == local_name and elem.text is not None:
            return elem.text.strip()
    return default


def _parse_optional_float(raw: str) -> float | None:
    if not raw.strip():
        return None
    return float(raw.strip())


def validate_edgd_xml(xml_text: str) -> EdgdXmlResult:
    """Safely parse and validate an IATA e-DGD XML payload."""
    if not xml_text.strip():
        return EdgdXmlResult(
            valid=False,
            declaration_id="",
            aircraft_type="",
            item_count=0,
            total_net_weight_kg=0.0,
            declaration_digest="",
            issues=(GateIssue(code="EMPTY_XML", message="Empty e-DGD XML payload"),),
        )

    if _UNSAFE_XML_RE.search(xml_text):
        return EdgdXmlResult(
            valid=False,
            declaration_id="",
            aircraft_type="",
            item_count=0,
            total_net_weight_kg=0.0,
            declaration_digest="",
            issues=(
                GateIssue(
                    code="UNSAFE_XML_ENTITY",
                    message="XML DOCTYPE/ENTITY declarations are forbidden",
                ),
            ),
        )

    try:
        root = ET.fromstring(xml_text)  # nosec B314
    except ET.ParseError as exc:
        return EdgdXmlResult(
            valid=False,
            declaration_id="",
            aircraft_type="",
            item_count=0,
            total_net_weight_kg=0.0,
            declaration_digest="",
            issues=(GateIssue(code="XML_PARSE_ERROR", message=f"XML parse error: {exc}"),),
        )

    declaration_id = _child_text(root, "DeclarationID")
    aircraft_type = _child_text(root, "AircraftType", "CAO").upper()
    item_nodes = [e for e in root.iter() if _local_name(e.tag) == "ConsignmentItem"]
    if not item_nodes:
        return EdgdXmlResult(
            valid=False,
            declaration_id=declaration_id,
            aircraft_type=aircraft_type,
            item_count=0,
            total_net_weight_kg=0.0,
            declaration_digest="",
            issues=(
                GateIssue(
                    code="NO_CONSIGNMENT_ITEMS",
                    message="e-DGD XML contains no <ConsignmentItem> elements",
                ),
            ),
        )

    issues: list[GateIssue] = []
    parsed_items: list[BatteryItem] = []
    total_kg = 0.0
    canonical_parts: list[str] = [f"ID={declaration_id}", f"AC={aircraft_type}"]

    for idx, node in enumerate(item_nodes):
        un = _child_text(node, "UNNumber")
        pi = _child_text(node, "PackingInstruction")
        sec = _child_text(node, "Section")
        item_ac = _child_text(node, "AircraftType", aircraft_type)
        net_raw = _child_text(node, "NetWeightKg", "0")
        soc_raw = _child_text(node, "StateOfChargePercent")
        wh_raw = _child_text(node, "WhRating")
        li_raw = _child_text(node, "LithiumGrams")
        is_cell = _child_text(node, "IsCell", "false").lower() == "true"
        approval = _child_text(node, "StateApprovalRef")

        try:
            net_kg = float(net_raw)
            soc = _parse_optional_float(soc_raw)
            wh = _parse_optional_float(wh_raw)
            li_g = _parse_optional_float(li_raw)
        except ValueError as exc:
            issues.append(
                GateIssue(
                    code="NUMERIC_PARSE_ERROR",
                    message=f"Item[{idx}] numeric parse error: {exc}",
                )
            )
            continue

        item = BatteryItem(
            un_number=un,
            packing_instruction=pi,
            section=sec,
            aircraft_type=item_ac,
            net_weight_kg=net_kg,
            soc_percent=soc,
            wh_rating=wh,
            lithium_grams=li_g,
            is_cell=is_cell,
            state_approval_ref=approval,
        )
        parsed_items.append(item)
        total_kg += net_kg
        canonical_parts.append(f"{un}:{pi}:{sec}:{item_ac}:{net_kg:.4f}:{soc}")

        res = validate_battery_item(item)
        if not res.valid:
            for issue in res.issues:
                issues.append(
                    GateIssue(
                        code=issue.code,
                        message=f"Item[{idx}]: {issue.message}",
                        field=issue.field,
                    )
                )

    digest = hashlib.sha256("|".join(canonical_parts).encode("utf-8")).hexdigest().upper()
    return EdgdXmlResult(
        valid=len(issues) == 0,
        declaration_id=declaration_id,
        aircraft_type=aircraft_type,
        item_count=len(parsed_items),
        total_net_weight_kg=round(total_kg, 4),
        declaration_digest=digest,
        issues=tuple(issues),
    )
