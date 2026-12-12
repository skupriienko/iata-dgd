"""IATA Dangerous Goods e-DGD & Lithium Battery Compliance Gate."""

from .engine import (
    PI_RULES,
    check_soc_limit,
    compute_q_value,
    validate_battery_item,
    validate_edgd_xml,
    validate_overpack,
)
from .license_guard import LicenseStatus, check_license
from .models import (
    BatteryItem,
    BatteryValidationResult,
    EdgdXmlResult,
    GateIssue,
    OverpackPackage,
    OverpackResult,
    QValueResult,
)

__all__ = [
    "BatteryItem",
    "BatteryValidationResult",
    "EdgdXmlResult",
    "GateIssue",
    "LicenseStatus",
    "OverpackPackage",
    "OverpackResult",
    "PI_RULES",
    "QValueResult",
    "check_license",
    "check_soc_limit",
    "compute_q_value",
    "validate_battery_item",
    "validate_edgd_xml",
    "validate_overpack",
]

__version__ = "0.1.2"
