"""CLI entrypoint for iata-edgd-battery-gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .engine import (
    compute_q_value,
    validate_battery_item,
    validate_edgd_xml,
    validate_overpack,
)
from .license_guard import check_license
from .models import BatteryItem, OverpackPackage


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iata-edgd-battery-gate",
        description="IATA Dangerous Goods e-DGD & Lithium Battery Compliance Gate",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_bat = sub.add_parser("check-battery", help="Validate a single lithium battery item")
    p_bat.add_argument("--un", required=True, help="UN3480, UN3481, UN3090, UN3091")
    p_bat.add_argument("--pi", required=True, help="965..970")
    p_bat.add_argument("--section", required=True, help="IA, IB, I, II")
    p_bat.add_argument("--aircraft", required=True, help="PAX or CAO")
    p_bat.add_argument("--net-kg", required=True, type=float)
    p_bat.add_argument("--soc", type=float, default=None)
    p_bat.add_argument("--wh", type=float, default=None)
    p_bat.add_argument("--li-grams", type=float, default=None)
    p_bat.add_argument("--is-cell", action="store_true")
    p_bat.add_argument("--state-approval", default="")

    p_ov = sub.add_parser("check-overpack", help="Validate an Overpack JSON manifest")
    p_ov.add_argument("--overpack-json", required=True, type=Path)

    p_q = sub.add_parser("q-value", help="Compute IATA DGR 5.0.2.11 Q-value from JSON items")
    p_q.add_argument("--items-json", required=True, type=Path)

    p_xml = sub.add_parser("validate-edgd", help="Validate an IATA e-DGD XML file")
    p_xml.add_argument("--xml-file", required=True, type=Path)

    p_lic = sub.add_parser("check-license", help="Check commercial license status")
    p_lic.add_argument("--token", default=None)

    return parser


def _item_from_dict(raw: dict[str, Any]) -> BatteryItem:
    return BatteryItem(
        un_number=str(raw.get("un_number", "")),
        packing_instruction=str(raw.get("packing_instruction", "")),
        section=str(raw.get("section", "")),
        aircraft_type=str(raw.get("aircraft_type", "CAO")),
        net_weight_kg=float(raw.get("net_weight_kg", 0.0)),
        soc_percent=float(raw["soc_percent"]) if raw.get("soc_percent") is not None else None,
        wh_rating=float(raw["wh_rating"]) if raw.get("wh_rating") is not None else None,
        lithium_grams=(
            float(raw["lithium_grams"]) if raw.get("lithium_grams") is not None else None
        ),
        is_cell=bool(raw.get("is_cell", False)),
        state_approval_ref=str(raw.get("state_approval_ref", "")),
    )


def main(argv: list[str] | None = None) -> int:
    """Run CLI and return POSIX exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "check-battery":
        item = BatteryItem(
            un_number=args.un,
            packing_instruction=args.pi,
            section=args.section,
            aircraft_type=args.aircraft,
            net_weight_kg=args.net_kg,
            soc_percent=args.soc,
            wh_rating=args.wh,
            lithium_grams=args.li_grams,
            is_cell=args.is_cell,
            state_approval_ref=args.state_approval,
        )
        res = validate_battery_item(item)
        print(json.dumps(res.to_dict(), indent=2))
        return 0 if res.valid else 1

    if args.command == "check-overpack":
        data = json.loads(args.overpack_json.read_text(encoding="utf-8"))
        packages = [
            OverpackPackage(
                package_id=str(p.get("package_id", "")),
                item=_item_from_dict(p["item"]),
                quantity=int(p.get("quantity", 1)),
            )
            for p in data.get("packages", [])
        ]
        ov_res = validate_overpack(
            overpack_id=str(data.get("overpack_id", "")),
            packages=packages,
            declared_total_net_kg=data.get("declared_total_net_kg"),
            has_overpack_marking=bool(data.get("has_overpack_marking", True)),
        )
        print(json.dumps(ov_res.to_dict(), indent=2))
        return 0 if ov_res.valid else 1

    if args.command == "q-value":
        raw_items = json.loads(args.items_json.read_text(encoding="utf-8"))
        items = [_item_from_dict(obj) for obj in raw_items]
        q_res = compute_q_value(items)
        print(json.dumps(q_res.to_dict(), indent=2))
        return 0 if q_res.valid else 1

    if args.command == "validate-edgd":
        xml_text = args.xml_file.read_text(encoding="utf-8")
        xml_res = validate_edgd_xml(xml_text)
        print(json.dumps(xml_res.to_dict(), indent=2))
        return 0 if xml_res.valid else 1

    if args.command == "check-license":
        status = check_license(token=args.token)
        print(json.dumps(status.to_dict(), indent=2))
        return 0 if status.authorized else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
