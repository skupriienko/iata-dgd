---
name: iata-edgd-battery-gate
description: Validate IATA e-DGD XML, UN 3480/3481/3090 lithium battery <=30% SoC, PI 965-970 limits, and overpack Q-values.
---

# iata-edgd-battery-gate

Zero-dependency Python 3.11+ gate for IATA Dangerous Goods e-DGD & Lithium Battery compliance.

## CLI Commands

- `iata-edgd-battery-gate check-battery --un <UN3480|UN3481|UN3090|UN3091> --pi <965..970> --section <IA|IB|I|II> --aircraft <PAX|CAO> --net-kg <FLOAT> [--soc <FLOAT>] [--wh <FLOAT>] [--li-grams <FLOAT>]`
- `iata-edgd-battery-gate check-overpack --overpack-json <PATH>`
- `iata-edgd-battery-gate validate-edgd --xml-file <PATH>`
- `iata-edgd-battery-gate q-value --items-json <PATH>`
- `iata-edgd-battery-gate check-license [--token <TOKEN>]`

## MCP Server (`iata-edgd-battery-gate-mcp`)

Protocol: MCP `2026-07-28` stdio JSON-RPC 2.0 (4 MiB frame guard).
Tools: `validate_battery_item`, `validate_overpack`, `compute_q_value`, `validate_edgd_xml`, `check_soc_limit`.
