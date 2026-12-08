"""Quickstart example for iata-dgd."""

from iata_dgd import BatteryItem, validate_battery_item


def main() -> None:
    item = BatteryItem(
        un_number="UN3480",
        packing_instruction="PI965",
        section="IA",
        aircraft_type="CAO",
        net_weight_kg=12.0,
        soc_percent=25.0,
    )
    res = validate_battery_item(item)
    print(f"Valid: {res.valid} | Issues: {len(res.issues)}")


if __name__ == "__main__":
    main()
