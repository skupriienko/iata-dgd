# iata-dgd — Architecture

`iata-dgd` (`v0.1.2`) is a zero-dependency Python `>=3.11` pre-flight validation gate for **IATA Dangerous Goods Regulations (DGR)** and **electronic Shipper's Declarations (e-DGD / Cargo XML)**. It validates UN 3480 / 3481 / 3090 lithium battery limits (including the `<=30%` state-of-charge rule), Packing Instructions `PI 965–970`, overpack `Q-value` sums (`<=1.0`), and e-DGD XML structure locally before freight is tendered to airlines.

## System Topology & Dataflow

```text
+-------------------------------------------------------------------------+
|              Caller: Shipper / Forwarder CI / ERP / AI Agent            |
|  `iata-dgd check-battery | check-overpack | q-value | validate-edgd`    |
|  `iata-dgd-mcp` (Stdio JSON-RPC 2.0 MCP server)                         |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                 src/iata_dgd/__init__.py (15 exported symbols)          |
|   Pure Python >=3.11 standard library (dependencies = [])               |
+------------------------------------+------------------------------------+
                                     |
        +----------------------------+----------------------------+
        |                            |                            |
        v                            v                            v
+------------------+      +---------------------+      +------------------+
|  Lithium Battery |      |  Overpack & Q-Value |      |  e-DGD XML       |
|  Rules Engine    |      |  Calculator         |      |  Validator       |
|  - UN 3480/3481/ |      |  - Mixed-goods      |      |  - IATA Cargo    |
|    3090 limits   |      |    Q-value <= 1.0   |      |    XML / XSDG    |
|  - <=30% SoC     |      |  - Overpack qty &   |      |    required tags |
|  - PI 965-970    |      |    weight checks    |      |  - Field sanity  |
+--------+---------+      +----------+----------+      +--------+---------+
         |                           |                          |
         +-------------+-------------+-------------+------------+
                       |                           |
                       v                           v
             +-----------------------------------------------+
             |  Deterministic Findings + Pass/Fail Exit Code |
             |  (0 = PASS, non-zero = DGR HOLD / REJECTION)  |
             +-----------------------------------------------+
```

## Module Breakdown

### 1. `src/iata_dgd/__init__.py` — Public Python API
- Exports **15 symbols** covering lithium battery compliance (`UN 3480/3481/3090`, `<=30%` SoC, `PI 965–970`), overpack checks, Q-value aggregation, e-DGD XML validation, and license verification.
- Built exclusively on Python `>=3.11` standard library (`dependencies = []`).

### 2. `src/iata_dgd/cli.py` — Command-Line Interface (`iata-dgd`)
Exposes 5 subcommands registered in `pyproject.toml`:

| Subcommand | Purpose | Output |
| :--- | :--- | :--- |
| `check-battery` | Validate UN 3480/3481/3090 lithium battery SoC (`<=30%`) and `PI 965–970` rules | Pass/fail + diagnostics |
| `check-overpack` | Validate overpack declared contents and limits | Pass/fail + diagnostics |
| `q-value` | Compute mixed dangerous goods overpack Q-value (`<=1.0`) | Computed Q-value + verdict |
| `validate-edgd` | Validate IATA e-DGD XML payload structure | Structured findings + exit code |
| `check-license` | Verify local license status (`--json`) | JSON status receipt |

### 3. `src/iata_dgd/mcp_server.py` — Stdio MCP Server (`iata-dgd-mcp`)
- Exposes deterministic dangerous-goods pre-flight tools over stdio JSON-RPC 2.0 for AI logistics and freight-forwarding agents.

### 4. `examples/quickstart.py` and `tests/`
- `examples/quickstart.py`: Runnable end-to-end verification script.
- `tests/`: Unit, integration, property, and mutation/fuzz test suites (`pytest -q`, `mypy --strict`, `ruff`, `mutmut` targeting `src/iata_dgd`).

## Validated IATA DGR Rule Surfaces

| # | Rule Surface | Regulatory Basis | Hold Risk Prevented |
| :---: | :--- | :--- | :--- |
| 1 | **UN 3480 Lithium-Ion SoC** | `<=30%` state of charge limit | Acceptance desk rejection & fine |
| 2 | **UN 3481 / UN 3090 Rules** | `PI 965–970` packing instruction limits | Incorrect packing instruction hold |
| 3 | **Overpack Q-Value** | Sum of `qty_i / max_qty_i <= 1.0` | Mixed-goods overpack rejection |
| 4 | **e-DGD XML Structure** | IATA Cargo XML (`XSDG`) required fields | Automated carrier `DGOR` rejection |

## Design Invariants

- **Offline-First & Zero Egress:** Never uploads shipper/consignee cargo manifests or commercial invoices to external SaaS services.
- **Deterministic Calculations:** Exact floating/decimal boundary checks for `<=30%` SoC and `Q-value <= 1.0`.
- **Zero Runtime Dependencies:** Runs on stock Python `>=3.11` with no JVM, Docker, or proprietary DLLs.
- **Fail-Closed Acceptance Gate:** Exceeded SoC, `Q > 1.0`, or missing e-DGD fields emit explicit non-zero exit codes.
- **Strict Type Safety:** Verified with `mypy --strict` and `ruff` (`select = ["E", "F", "I", "UP", "B", "SIM"]`).

## Verification & Quality Gates

- `pytest -q` (configured in `pyproject.toml`, `testpaths = ["tests"]`).
- `ruff check src tests` (line-length 100, Python 3.11 target).
- `mypy --strict src/iata_dgd`.
- `mutmut` configured with `paths_to_mutate = ["src/iata_dgd"]`.

## Failure Modes & Effects Analysis (AIAG-VDA FMEA)

| ID | Failure Mode | Potential Effect | Severity (1-10) | Mitigation |
| :--- | :--- | :--- | :---: | :--- |
| **FM-01** | UN 3480 cell exceeds `30%` SoC | Airline rejects shipment at desk | 10 | `check-battery` enforces strict `<=30%` boundary |
| **FM-02** | Mixed overpack Q-value exceeds `1.0` | Safety violation / carrier hold | 10 | `q-value` sums ratios and fails closed above `1.0` |
| **FM-03** | Wrong `PI 965–970` instruction | Compliance fine / multi-day delay | 9 | Packing-instruction validation cross-checks UN code |
| **FM-04** | Missing required e-DGD XML node | Automated `DGOR` rejection | 8 | `validate-edgd` checks mandatory XML structure |
| **FM-05** | Annual DGR edition change (65th/66th/67th) | Outdated variation assumption | 7 | Documented in `When NOT to Use`; pair with `DG AutoCheck` |
| **FM-06** | Uncertified physical outer packaging | Box fails physical inspection | 8 | Explicit non-goal; physical drop-test certification external |
| **FM-07** | Sensitive cargo manifest leaked | Confidentiality breach | 9 | 100% offline execution; zero network telemetry |

## Operational Boundaries

- **Best Fit:** Automated shipper/forwarder pre-flight checks, ERP e-DGD XML CI gates, and AI agent lithium-battery validation prior to tendering freight.
- **Not a Replacement For:** Airline acceptance engines (`IATA DG AutoCheck`), physical UN packaging drop-test certification, or full hazmat ERP suites.

## Related Documentation

- [README.md](../README.md) — Overview, Quickstart, CLI, and license information
- [spec.md](spec.md) — Technical specification, schema rules, and exit codes
- [COMPETITIVE_RESEARCH.md](COMPETITIVE_RESEARCH.md) — Ecosystem research, competitor profiles, and primary citations
