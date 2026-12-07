# Commercial License & Community Grant (`LICENSE-COMMERCIAL.md`)

**Copyright (c) 2026 Serhii Kupriienko (`iata-edgd-battery-gate`). All rights reserved.**

This repository operates under an **Open-Core Dual-Contour Model** combining an open-source core (**`Apache-2.0`**, [`LICENSE`](LICENSE)) with a commercial **Common Paper Software License Agreement (Version 1.0)** Cover Page for enterprise air-cargo and multi-tenant SaaS deployments.

## 1. Permanently Open-Source Core (`Apache-2.0`)

The following components remain permanently free and open-source under the **Apache License, Version 2.0**:
- Local CLI (`iata-edgd-battery-gate`) for UN 3480/3481/3090/3091 SoC gating, PI 965-970 validation, overpack Q-value checks, and e-DGD XML validation.
- Pure-Python 3.11+ stdlib engine (`iata_edgd_battery_gate.engine`).
- Local MCP stdio server (`iata-edgd-battery-gate-mcp`).

## 2. Commercial Enterprise Tier (`$199.00/mo` per Workspace)

A commercial license (`IATA_EDGD_GATE_LICENSE` token with `IATA_EDGD_GATE_ENFORCE_LICENSE=1`) is required for:
1. Organizations with **200+ employees** or **`>= $10M USD`** annual gross revenue running production air-cargo e-DGD acceptance pipelines.
2. Multi-tenant hosted SaaS or freight-forwarding gateways embedding `iata-edgd-battery-gate` for third-party shippers.

## 3. Community Seed Grant (`$0/mo`, `< 200` Employees)

Organizations with fewer than 200 employees and less than $10M USD annual gross revenue may self-host for internal dangerous-goods compliance at no cost (`IATA_EDGD_GATE_ENFORCE_LICENSE=0`).
