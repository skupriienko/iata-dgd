# `iata-dgd`

![Version](https://img.shields.io/badge/version-0.1.1-blue)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/downloads/)

**IATA Dangerous Goods e-DGD & Lithium Battery Gate** — Stop air-cargo holds and IATA DGR fines before tendering freight. Validates IATA e-DGD XML, UN 3480/3481/3090 lithium battery <=30% SoC limits, PI 965-970 rules, and Q-value overpacks.

## The Problem: Air-Cargo Holds from e-DGD & Battery Violations

Airlines and freight forwarders reject shipments at the acceptance desk when UN 3480 lithium-ion cells exceed 30% state of charge, overpack Q-values exceed 1.0, or e-DGD XML violates PI 965-970 limits. One rejected consignment stalls air freight for days.

## Quickstart

Verified examples:

Install editable or from source in Python 3.11+:

```bash
pip install -e .
iata-dgd check-license --json
python examples/quickstart.py
```

Key capabilities:

- **Zero Runtime Python Dependencies:** Runs on Python `>=3.11` standard library.
- **Deterministic Validation:** Repeatable pass/fail outputs suited for CI/CD gates and pre-flight audits.
- **MCP Server (`iata-dgd-mcp`):** Exposes deterministic validation tools over stdio MCP.

## Competitive Comparison Matrix

| Capability | `iata-dgd` | Airline Acceptance Portal | Manual DGR Spreadsheet |
| :--- | :--- | :--- | :--- |
| Runtime dependencies | `0` (pure stdlib) | SaaS | Error-prone |
| UN 3480 <=30% SoC check | Built-in | At acceptance | Manual |
| PI 965-970 & Q-value | Built-in | At acceptance | Manual |
| Stdio MCP server | `iata-dgd-mcp` | None | None |
| **6. Offline Privacy** | 100% local | Cloud upload | Cloud upload |

See [Architecture](docs/ARCHITECTURE.md) and [Competitive Research](docs/COMPETITIVE_RESEARCH.md).
## Technical Architecture & Specialist Reference

See [docs/spec.md](docs/spec.md) for the full technical specification, schema rules, and exit codes.

- `src/iata_dgd/__init__.py`: Public Python API (15 exported symbols).
- `src/iata_dgd/cli.py`: CLI entrypoint supporting `check-battery, check-overpack, q-value, validate-edgd, check-license` subcommands.
- `src/iata_dgd/mcp_server.py`: Stdio MCP server entrypoint (`iata-dgd-mcp`).
- `examples/quickstart.py`: Runnable end-to-end verification script.
- `tests/`: Unit, integration, property, and mutation/fuzz test suites.

## When NOT to Use

- **Not an Airline Acceptance System:** Pre-flights e-DGD XML and battery rules locally; carriers make final acceptance decisions.
- **Not a Physical Packaging Certifier:** Verifies declared weights, SoC, and Q-values rather than UN box drop-test certification.
- **Not a Full Hazmat ERP:** Focuses on IATA DGR lithium battery and e-DGD validation gates.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/
