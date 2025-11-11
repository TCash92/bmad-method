# EICS (Explosives Information and Compliance System) — Canada Mode

> **Reference implementation demonstrating BMAD Method + Codex CLI for audit-ready regulatory compliance**

EICS is a regulatory compliance system for Canadian explosives handling, built to demonstrate:
- **Audit-ready development** from day one
- **BMAD Method** workflow integration
- **Codex CLI** collaboration
- **Fail-closed validation** with tamper-evident audit trails

---

## Quick Start

### Prerequisites

- **Node 22** (via nvm): `nvm install 22 && nvm use 22`
- **Python 3.11+**: `python --version`
- **Codex CLI** (optional): `npm i -g @openai/codex`

### Installation

```bash
# 1. Install Python dependencies
python -m pip install -r packages/validator/requirements.txt

# 2. Install UI dependencies (optional)
cd apps/ui && npm install && cd ../..

# 3. Verify installation
pytest -q
```

### Run Development Servers

**API (FastAPI):**
```bash
cd apps/api
make dev
# API available at http://localhost:8000
```

**UI (React):**
```bash
cd apps/ui
npm run dev
# UI available at http://localhost:3000
```

### Run Tests

```bash
# All tests
pytest -q

# With coverage
pytest --cov=packages/validator --cov-report=term-missing

# Verbose
pytest -v
```

---

## What's Inside

### Core Compliance Engine

- **`packages/validator/`** — Python validator (EP/CEP, Schedule 1, QD/NEEQ, snapshot gates)
- **`schema/`** — JSON schema for rule packs
- **`sample_data/`** — Example rule pack with EP101, CEP01/02, SP-76/86, QD clauses
- **`tests/`** — Pytest acceptance tests (30+ test cases)

### API & UI

- **`apps/api/`** — FastAPI backend (4 validator routes + rule pack activation)
- **`apps/ui/`** — React frontend (Pack Builder, Consignment Builder, QD Calculator)

### Documentation

- **`AGENTS.md`** — How to work with Codex CLI (install, test, review gates)
- **`docs/`** — Validation rules, error catalog, audit requirements

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      React UI (apps/ui)                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │Pack Builder │  │Consignment  │  │QD Calculator│          │
│  │(CGSB)       │  │Builder (S1) │  │(NEEQ)       │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP/JSON
┌────────────────────────▼────────────────────────────────────┐
│                  FastAPI Backend (apps/api)                 │
│  POST /validate_cgsb_packaging                              │
│  POST /validate_schedule1_consignment                       │
│  POST /validate_qd_neeq                                     │
│  POST /validate_authorization_snapshot                      │
│  POST /packs/activate (dual-control gate)                   │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│           Python Validator (packages/validator)             │
│  ✓ EP/CEP packaging (30 kg cap, allowed codes)             │
│  ✓ Schedule 1 row locks, SP-76 pyrotechnician gate         │
│  ✓ QD/NEEQ shaped-charge factors (1.5, 2.0, 1.0)           │
│  ✓ NRCan snapshot staleness (7d warn, 30d block)           │
│  ✓ Hash integrity, dual-control, evidence pointers         │
└─────────────────────────────────────────────────────────────┘
```

### Error Contract (422 Validation Errors)

All validation errors follow this shape:

```json
{
  "family": "CGSB_PACKAGING",
  "code": "GROSS_MASS_EXCEEDS_CAP",
  "message": "Gross mass 31 kg exceeds 30 kg for UN0042 under EP101",
  "evidence_pointer": "outer.gross_mass_kg",
  "ruleset_version": "2024.1.0",
  "signature": "sha256:abc123..."
}
```

**UI displays:**
- Error message verbatim (matches validator)
- Evidence pointer (highlights the field)
- Ruleset version (audit trail)

---

## Acceptance Tests (Day 1)

All tests in `tests/test_validator.py` validate the PRD requirements:

**CGSB Packaging (EP/CEP):**
- ✅ EP101: UN0042 @ 30kg with 4G passes
- ✅ EP101: UN0042 @ 31kg fails ("exceeds 30 kg")
- ✅ EP101: UN0042 with 1H2 fails ("Allowed: 4G, 1A2")

**Schedule 1 Consignment:**
- ✅ Row-lock discipline (3.1/3.2/3.3 for Row3)
- ✅ SP-76: Pyrotechnician required
- ✅ SP-76: Max 50 kg NEQ enforced

**QD/NEEQ:**
- ✅ Shaped charge factors (1.5, 2.0, 1.0)
- ✅ NEEQ blocked in Transport context
- ✅ Licence reference required for QD

**Authorization Snapshot:**
- ✅ Hash integrity verified
- ✅ Staleness: Warn @ 7d, Block @ 30d

**Rule Pack Activation:**
- ✅ Dual-control: compiled_by ≠ reviewed_by

Run tests:
```bash
pytest -q  # Quick
pytest -v  # Verbose
```

---

## BMAD + Codex Workflow

See **[AGENTS.md](./AGENTS.md)** for full instructions.

### Recommended Daily Loop (Build → Measure → Analyze → Decide)

1. **Build**: Make minimal change
2. **Measure**: `pytest -q`
3. **Analyze**: `/review` in Codex
4. **Decide**: Accept or iterate

### Example Codex Tasks

```bash
# In Codex TUI:
"Run pytest -q. If EP101 test fails, fix the mass cap logic."
"Add a FastAPI route for /validate_qd_neeq that returns 422 on errors."
"Create a React page /packaging with fields for UN, EP code, outer codes."
```

### Non-interactive Mode (CI)

```bash
codex exec -p "Run pytest -q; if failures reference EP101, fix the max mass copy."
```

---

## Regulatory Requirements

EICS is **audit-critical**. Every change must preserve:

1. **Tamper-evidence**: Hash-chained audit logs, WORM anchoring
2. **Dual-control**: Two-person approval for Rule Pack activation
3. **Fail-closed**: Block on data drift, invalid signatures, stale snapshots
4. **Evidence tracking**: Every decision includes rule pack ID, source SHA-256s
5. **Separation of Duties**: No BYPASSRLS, force RLS, audit triggers ENABLE ALWAYS

**Security gates (non-negotiable):**
- Step-up MFA for: Activate Pack, Release Shipment, Override decisions
- No silent failures: Log and alert on validation errors
- Source integrity: PDF/CSV drift detection with confidence thresholds
- Retention: 2-year for decisions, 15-day for operational logs

---

## Roadmap

**Phase 1 (Current):** ✅ Core validator + API + UI + tests
**Phase 2:** NRCan Authorized Products snapshot ingestion (daily job, manual upload fallback)
**Phase 3:** EP/CEP PDF→table extractor (CGSB-43.151-2024)
**Phase 4:** Rule Pack loader UI (schema validation, dual-approval, badge display)
**Phase 5:** Evidence ZIP generation (rule pack + sources + SHA-256 + retention cues)
**Phase 6:** Audit log hash-chaining + WORM anchoring

---

## Contributing

1. Read **[AGENTS.md](./AGENTS.md)** for development workflow
2. Run `/review` in Codex before committing
3. Ensure `pytest -q` is green
4. Follow error contract for all validation errors
5. Preserve audit trail requirements

---

## License

MIT

---

## Contact

- **Issues**: File on GitHub (bmad-code-org/BMAD-METHOD/issues)
- **Questions**: Ask in the PR or via team chat

---

**Built with BMAD Method + Codex CLI**
*Demonstrating audit-ready development from day one*
