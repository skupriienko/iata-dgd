# iata-dgd — Competitive Research (2024–2026)

## Executive Summary

Shipping dangerous goods by air—especially lithium-ion and lithium-metal batteries (`UN 3480`, `UN 3481`, `UN 3090`)—is governed by annual revisions of the **IATA Dangerous Goods Regulations (DGR)** (65th ed. 2024, 66th ed. 2025, 67th ed. 2026) and electronic **e-DGD (Cargo XML / XSDG)** schemas. Airlines and ground handlers rely on official enterprise engines like **IATA DG AutoCheck** and **DG Digital**, while shippers use commercial suites (`DGOffice`, `DGAssistant`, `AutoDGR`, `Certivo`) or error-prone spreadsheets. `iata-dgd` (`v0.1.2`) fills the **zero-dependency, offline Python pre-flight gate** niche for checking `<=30%` SoC, `PI 965–970`, overpack `Q-values`, and e-DGD XML before tendering freight.

## Key Research & Ecosystem Findings (Cited)

1. **IATA Cargo XML (`XSDG`) Standard for e-DGD:** Electronic Shipper's Declarations replace paper forms using the structured IATA Cargo XML (`XSDG`) schema to encode UN numbers, Proper Shipping Names, packing instructions, and net quantities (<https://www.iata.org/en/programs/cargo/dgr/>).
2. **Official Carrier Acceptance Engine (`IATA DG AutoCheck`):** Airlines, ground handlers, and forwarders validate incoming XML e-DGD (`XSDG`) streams and OCR-scanned paper forms against current-year DGR rules, State Variations, and Operator Variations using `IATA DG AutoCheck` (<https://www.iata.org/en/services/compliance/dg-autocheck/>).
3. **Front-End Digital Capture (`IATA DG Digital`):** IATA's digital entry point structures shipper DGD data for transmission directly to downstream ground handlers and carriers (<https://www.iata.org/en/programs/cargo/dgr/>).
4. **Annual DGR Edition Churn (2024–2026):** DGR 65th (2024), 66th (2025), and 67th (2026) editions continuously update lithium-battery state-of-charge (SoC) rules, special provisions, and state/operator variations—meaning stale spreadsheets trigger immediate acceptance rejections.
5. **Commercial DGR Authoring Platforms:** Suites such as `AutoDGR`, `DGAssistant`, and `Certivo` provide guided DGD authoring, printable forms, and carrier variation libraries for enterprise logistics desks (<https://www.autodgr.com/>, <https://www.dgassistant.com/>, <https://www.certivo.com/>).
6. **Offline CI/CD & Agent Pre-Flight Gap:** Enterprise portals validate *after* tendering or require paid SaaS seats; lightweight developer/ERP pipelines need a deterministic, zero-dependency Python CLI and MCP server to catch `SoC > 30%` and `Q > 1.0` locally.

## Competitor & Adjacent Ecosystem Profiles

### 1. `IATA DG AutoCheck` & `IATA DG Digital`
- **Provider:** International Air Transport Association (IATA).
- **Strengths:** Authoritative industry-standard validation engine used directly by airlines and ground handlers; supports both `XSDG` XML and OCR paper forms; embeds official annual DGR rules, State Variations, and Operator Variations.
- **Weaknesses:** Commercial licensed platform oriented toward acceptance desks and enterprise forwarders; not a zero-dependency local Python CLI or MCP server for unit-testing ERP XML exports.

### 2. `AutoDGR`
- **Stack:** Commercial web-based dangerous goods compliance platform.
- **Strengths:** Guided dangerous goods classification, DGD authoring, label/marking checklists, and DGR update tracking.
- **Weaknesses:** Proprietary SaaS subscription; requires manual or API-authenticated cloud access rather than offline stdlib execution.

### 3. `DGAssistant`
- **Stack:** Commercial hazmat authoring and compliance suite.
- **Strengths:** Supports multi-modal dangerous goods documentation, templates, and carrier-facing workflows.
- **Weaknesses:** Commercial licensing and desktop/cloud setup; heavier than needed for CI/CD battery SoC and Q-value assertion checks.

### 4. `Certivo`
- **Stack:** Enterprise compliance and supply-chain documentation platform.
- **Strengths:** Broad compliance tracking and up-to-date coverage of annual DGR edition transitions.
- **Weaknesses:** Enterprise-scale platform rather than an embeddable, zero-dependency Python library for local `validate-edgd` gates.

## Competitive Comparison Matrix (8 Dimensions)

| Dimension | `iata-dgd` | `IATA DG AutoCheck` | `AutoDGR` | `DGAssistant` | `Certivo` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Runtime Footprint** | Zero deps (Python 3.11+) | Licensed SaaS/API | Cloud SaaS | Commercial suite | Cloud SaaS |
| **2. Offline Privacy (Zero Egress)** | 100% local | Cloud API | Cloud upload | Varies | Cloud upload |
| **3. UN 3480 `<=30%` SoC Gate** | Built-in (`check-battery`) | Built-in | Built-in | Built-in | Built-in |
| **4. Overpack `Q-Value <= 1.0`** | Built-in (`q-value`) | Built-in | Built-in | Built-in | Varies |
| **5. Full State/Operator Variations** | Core rules only | Authoritative | Supported | Supported | Supported |
| **6. OCR Paper DGD Scanning** | No | Native | Limited | Limited | Limited |
| **7. Official Airline Acceptance** | No (pre-flight only) | Industry standard | Authoring tool | Authoring tool | Compliance tool |
| **8. Built-In Stdio MCP Server** | Native (`iata-dgd-mcp`) | None | None | None | None |

## When Competitors Are Strictly Superior

- **Choose `IATA DG AutoCheck` / `DG Digital`** when you are an airline, ground handler, or large forwarder requiring authoritative final acceptance checks against every current-year State Variation, Operator Variation, and OCR-scanned paper DGD.
- **Choose `AutoDGR` or `DGAssistant`** when human dangerous-goods specialists need guided web authoring, printable Shipper's Declarations, and multi-modal (air/sea/road) documentation.
- **Choose `Certivo`** when managing enterprise-wide supplier compliance across annual DGR edition updates.

## Architectural Deep-Dive: Why Pre-Flight Battery & Q-Value Gating Matters

Lithium-battery consignments (`UN 3480`, `UN 3481`, `UN 3090`) face strict acceptance-desk scrutiny because thermal runaway poses severe aviation safety risks. A single rejected shipment stalls air freight for days while re-labeling, discharging below `30%` SoC, or repacking an overpack whose `Q-value` exceeded `1.0`. Running `iata-dgd` in ERP unit tests and pre-tender CI catches arithmetic and XML-structure mistakes instantaneously before cargo reaches the airport acceptance counter.

## Threat Model & Non-Goals

- **In Scope:** Pre-flight verification of `UN 3480/3481/3090` battery limits (`<=30%` SoC), `PI 965–970` checks, overpack `Q-value <= 1.0` math, and mandatory e-DGD XML structure.
- **Out of Scope:** Final airline acceptance approval, physical UN outer-packaging drop-test certification, full State/Operator variation databases, and OCR scanning of paper DGDs.

## Adoption & Integration Checklist

1. Install `iata-dgd` (`pip install -e .`, zero runtime dependencies, Python `>=3.11`).
2. Run `iata-dgd check-license --json` and `python examples/quickstart.py` to verify local execution.
3. Add `iata-dgd check-battery` and `iata-dgd q-value` assertions to ERP shipment test suites.
4. Validate generated e-DGD XML files via `iata-dgd validate-edgd <file.xml>`.
5. Register `iata-dgd-mcp` for AI logistics agents that inspect or draft dangerous-goods shipments.
6. Always perform final tender verification through carrier-authorized `IATA DG AutoCheck` or certified DGR specialists.

## Frequently Asked Architectural Questions

- **Can `iata-dgd` replace `IATA DG AutoCheck`?** No. Carriers make final acceptance decisions using authoritative engines that embed every current-year State and Operator variation.
- **Does `iata-dgd` certify UN physical packaging?** No. It checks declared weights, state of charge, packing instruction codes, and `Q-value` math—not physical drop tests.
- **Why zero runtime dependencies?** Zero-dep Python `>=3.11` installs cleanly inside air-gapped warehouse systems, CI runners, and agent sandboxes.
- **Does it include an MCP server?** Yes—`iata-dgd-mcp` exposes deterministic validation tools over stdio JSON-RPC 2.0.
- **How are `Q-values` gated?** Mixed-goods overpacks sum each item's `quantity / max_allowed_quantity` ratio and fail closed when the total exceeds `1.0`.

## Evidence Notes & Methodology

- Regulatory baselines reflect publicly documented IATA DGR editions (65th–67th, 2024–2026) and Cargo XML (`XSDG`) e-DGD initiatives.
- Commercial tool profiles rely strictly on official public product pages (`iata.org`, `autodgr.com`, `dgassistant.com`, `certivo.com`).
- No speculative fine amounts or unverified vendor pricing metrics are claimed.

## Lithium Battery Packing Instruction Overview (`PI 965–970`)

- **UN 3480 (`PI 965`):** Standalone lithium-ion batteries shipped without equipment; subject to strict `<=30%` state-of-charge (SoC) limit for air transport.
- **UN 3481 (`PI 966` / `PI 967`):** Lithium-ion batteries packed with or contained in equipment; subject to watt-hour (`Wh`), net weight, and inner-packaging limits.
- **UN 3090 (`PI 968`):** Standalone lithium-metal batteries; strict cargo-aircraft-only (CAO) and lithium-content (`g`) caps apply.
- **UN 3091 (`PI 969` / `PI 970`):** Lithium-metal batteries packed with or contained in equipment; governed by cell/battery lithium content thresholds.
- **Overpack `Q-Value` Rule:** For mixed dangerous goods in a single outer packaging, `sum(qty_i / max_allowed_i)` must remain `<= 1.0` (rounded up per DGR rules).

## Common Acceptance-Desk Rejection Scenarios Prevented

1. **SoC Over Limit (`UN 3480 > 30%`):** Caught immediately by `iata-dgd check-battery` prior to warehouse tender.
2. **Mixed Overpack Overflow (`Q > 1.0`):** Caught deterministically by `iata-dgd q-value` before sealing the outer box.
3. **Packing Instruction Mismatch:** Prevents pairing `UN 3480` with `PI 967` or other cross-code errors.
4. **Incomplete e-DGD XML (`XSDG`):** Flags missing mandatory XML elements before airline `DGOR` rejection.
5. **Spreadsheet Formula Drift:** Replaces manual Excel Q-value sheets with reproducible, version-controlled CLI assertions.

## Research Limitations & Future Work

- **Annual DGR Edition Profiles:** Providing explicit `--edition 66|67` flags to lock validation rules against specific 2025/2026 DGR revisions.
- **State & Operator Variations:** Carrier-specific restrictions (e.g., cargo-only bans or extra packaging notes) remain authoritative inside `IATA DG AutoCheck`.
- **Full `XSDG` Schema Parity:** Expanding XML validation rules to mirror the complete IATA Cargo XML toolkit schema.
- **Multi-Modal Extensions:** Adding optional IMDG (sea) and ADR (road) lithium-battery rule checks for intermodal freight forwarders.

## Ecosystem Comparison Notes

- **`IATA DG AutoCheck`** is the authoritative acceptance engine for airlines, ground handlers, and large forwarders.
- **`AutoDGR` and `DGAssistant`** serve human dangerous-goods specialists preparing printable declarations and multi-modal packets.
- **`Certivo`** manages broader enterprise supplier compliance across annual DGR updates.
- **`iata-dgd`** complements all three as a fast, zero-dependency Python CI/CD and MCP pre-flight gate.

## Verified Primary Sources (2024–2026)

1. **IATA — Dangerous Goods Regulations (DGR) & e-DGD** — <https://www.iata.org/en/programs/cargo/dgr/>
2. **IATA — DG AutoCheck** (Industry-standard compliance engine) — <https://www.iata.org/en/services/compliance/dg-autocheck/>
3. **`AutoDGR`** (Dangerous goods declaration platform) — <https://www.autodgr.com/>
4. **`DGAssistant`** (Hazmat authoring & compliance software) — <https://www.dgassistant.com/>
5. **`Certivo`** (DGR compliance & edition updates) — <https://www.certivo.com/>
6. **UN Recommendations on the Transport of Dangerous Goods** — <https://unece.org/transport/dangerous-goods>

## Related Documentation

- [README.md](../README.md) — Overview, Quickstart, CLI, and license information
- [ARCHITECTURE.md](ARCHITECTURE.md) — System topology, CLI surface, and AIAG-VDA FMEA
- [spec.md](spec.md) — Technical specification, schema rules, and exit codes
