"""Data models for IATA Dangerous Goods e-DGD and Lithium Battery validation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class GateIssue:
    """Single DGR compliance violation or warning."""

    code: str
    message: str
    field: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BatteryItem:
    """Single lithium battery package/consignment item."""

    un_number: str
    packing_instruction: str
    section: str
    aircraft_type: str
    net_weight_kg: float
    soc_percent: float | None = None
    wh_rating: float | None = None
    lithium_grams: float | None = None
    is_cell: bool = False
    state_approval_ref: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BatteryValidationResult:
    """Result of validating a lithium battery consignment item."""

    valid: bool
    un_number: str
    packing_instruction: str
    section: str
    aircraft_type: str
    max_net_weight_kg: float | None
    issues: tuple[GateIssue, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "un_number": self.un_number,
            "packing_instruction": self.packing_instruction,
            "section": self.section,
            "aircraft_type": self.aircraft_type,
            "max_net_weight_kg": self.max_net_weight_kg,
            "issues": [issue.to_dict() for issue in self.issues],
        }


@dataclass(frozen=True, slots=True)
class OverpackPackage:
    """Package enclosed inside an IATA Overpack."""

    package_id: str
    item: BatteryItem
    quantity: int = 1


@dataclass(frozen=True, slots=True)
class OverpackResult:
    """Result of validating an Overpack consolidation."""

    valid: bool
    overpack_id: str
    total_net_weight_kg: float
    q_value: float
    issues: tuple[GateIssue, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "overpack_id": self.overpack_id,
            "total_net_weight_kg": self.total_net_weight_kg,
            "q_value": self.q_value,
            "issues": [issue.to_dict() for issue in self.issues],
        }


@dataclass(frozen=True, slots=True)
class QValueResult:
    """Result of IATA DGR 5.0.2.11 Q-value calculation."""

    valid: bool
    q_value: float
    item_count: int
    issues: tuple[GateIssue, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "q_value": self.q_value,
            "item_count": self.item_count,
            "issues": [issue.to_dict() for issue in self.issues],
        }


@dataclass(frozen=True, slots=True)
class EdgdXmlResult:
    """Result of validating an IATA e-DGD XML document."""

    valid: bool
    declaration_id: str
    aircraft_type: str
    item_count: int
    total_net_weight_kg: float
    declaration_digest: str
    issues: tuple[GateIssue, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "declaration_id": self.declaration_id,
            "aircraft_type": self.aircraft_type,
            "item_count": self.item_count,
            "total_net_weight_kg": self.total_net_weight_kg,
            "declaration_digest": self.declaration_digest,
            "issues": [issue.to_dict() for issue in self.issues],
        }
