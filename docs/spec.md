# `iata-dgd` Specification (v0.1.1)

## Overview

Stop air-cargo holds and IATA DGR fines before tendering freight. Validates IATA e-DGD XML, UN 3480/3481/3090 lithium battery <=30% SoC limits, PI 965-970 rules, and Q-value overpacks.

## Problem Statement

Airlines and freight forwarders reject shipments at the acceptance desk when UN 3480 lithium-ion cells exceed 30% state of charge, overpack Q-values exceed 1.0, or e-DGD XML violates PI 965-970 limits. One rejected consignment stalls air freight for days.

## Public Python API (`iata_dgd`)

- `BatteryItem`
- `BatteryValidationResult`
- `EdgdXmlResult`
- `GateIssue`
- `LicenseStatus`
- `OverpackPackage`
- `OverpackResult`
- `PI_RULES`
- `QValueResult`
- `check_license`
- `check_soc_limit`
- `compute_q_value`
- `validate_battery_item`
- `validate_edgd_xml`
- `validate_overpack`

## CLI Interface

Primary entrypoint: `iata-dgd`

Subcommands:

- `check-battery`
- `check-overpack`
- `q-value`
- `validate-edgd`
- `check-license`

Exit codes:
- `0`: Validation passed or informational command succeeded.
- `1`: Validation failed (errors detected) or invalid arguments.

## MCP Server

Run `iata-dgd-mcp` for stdio Model Context Protocol integration.

## Security & Determinism

- Zero `#![forbid(unsafe_code)]` violations across Python and Rust sources.
- Zero hardcoded credentials or secret tokens.
- Offline-first deterministic validation by default.
