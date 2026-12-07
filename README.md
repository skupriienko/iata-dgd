# iata-edgd-battery-gate

Deterministic **IATA Dangerous Goods Regulations (DGR)** e-DGD & Lithium Battery Gate:
- **UN 3480 / UN 3481 / UN 3090 / UN 3091 & PI 965-970 Validation**: Enforces Packing Instruction to UN Number mapping, Section (`IA`, `IB`, `I`, `II`) thresholds (Wh / Lithium grams), and `PAX` vs `CAO` (Cargo Aircraft Only) restrictions.
- **State-of-Charge (`<= 30%` SoC) Gate**: Enforces mandatory `<= 30%` SoC on `UN3480` / `PI 965` shipments and checks `UN3481` / `PI 966` SoC declarations.
- **Net-Weight & Overpack Q-Value Gate**: Validates per-package net weight limits, overpack `OVERPACK` marking, total net weight reconciliation, and `Q <= 1.0` compatibility.
- **e-DGD XML Gate**: Safe XML parser (rejects `DOCTYPE`/`ENTITY`) validating IATA e-DGD consignment items and emitting a canonical SHA-256 declaration digest.
- **MCP 2026-07-28 Stdio Server**: `iata-edgd-battery-gate-mcp` exposing 5 JSON-RPC 2.0 tools with a 4 MiB frame guard.

## Quick Start

```bash
PYTHONPATH=src python -m iata_edgd_battery_gate.cli check-battery \
  --un UN3480 --pi 965 --section IA --aircraft CAO --net-kg 12.5 --soc 28.0

PYTHONPATH=src pytest -W error
```
