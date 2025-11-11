# AGENTS.md — How to work on EICS (Canada-mode)

## Project Overview
EICS (Explosives Information and Compliance System) is a regulatory compliance system for Canadian explosives handling. This is a monorepo demonstrating audit-ready development using BMAD Method + Codex CLI.

**Tech Stack:**
- **Node 22** for tooling and UI
- **Python 3.11+** for the validator (core compliance logic)
- **FastAPI** for backend API
- **React** for frontend UI

**Top-level folders:**
- `apps/ui` — React application (Pack Builder, Consignment Builder, QD Calculator)
- `apps/api` — FastAPI backend (validator routes)
- `packages/validator` — Python validator (core compliance functions)
- `schema/` — JSON schemas (rule_pack.schema.json)
- `sample_data/` — Example rule packs and test fixtures
- `tests/` — pytest test suite (acceptance tests)
- `docs/` — Documentation

## Install & Verify

### Initial Setup
```bash
# Ensure Node 22
command -v nvm >/dev/null && nvm use 22 || node --version

# Install Node dependencies
npm ci

# Install Python dependencies
python -m pip install -r packages/validator/requirements.txt

# Verify installation
npm run verify
```

### Run Tests
```bash
# Run all tests (Python validator + any Node tests)
npm test

# Python tests only
pytest -q

# With coverage
pytest --cov=packages/validator --cov-report=term-missing
```

### Run Development Servers
```bash
# API (FastAPI)
cd apps/api && make dev

# UI (React)
cd apps/ui && npm run dev
```

## What to Run Before Proposing Commits

**Pre-commit checklist:**
```bash
# 1. Lint everything
npm run lint           # UI/tooling
ruff check packages/   # Python (if ruff configured)

# 2. Run all tests
pytest -q

# 3. Type check (if TypeScript configured)
npm run type-check

# 4. Review changes
git diff
```

**Automatic checks:**
- Pre-commit hook runs linters on staged files
- CI runs full test suite on PR
- Never commit if tests are red

## Safe Commands for Codex

**Allowed without asking:**
- `git status`, `git diff`, `git log`, `git show`
- `npm ci`, `npm test`, `npm run lint`
- `pytest -q`, `pytest -v`, `pytest --cov`
- `python -m pip install -r requirements.txt`
- File reads via `cat`, `head`, `tail`, `less`

**Ask before running:**
- `git push` (only after /review is green)
- `git commit` (ensure tests pass first)
- Changing CI configuration (`.github/workflows/`)
- Changing secrets or environment files
- Modifying database schemas or migrations
- Force operations (`git push --force`, `rm -rf`)

## Review Gate

**Before committing:**
1. Run `/review` in Codex
2. Address all findings
3. Ensure tests are green
4. Verify no security issues (SQL injection, XSS, command injection)
5. Check audit trail requirements (tamper-evidence, dual-control)

**Do not commit until:**
- ✅ `/review` approves
- ✅ `pytest -q` passes
- ✅ No linting errors
- ✅ Changes match acceptance criteria

## Regulatory Requirements

**EICS is audit-critical. Every change must preserve:**

1. **Tamper-evidence**: Hash-chained audit logs, WORM anchoring
2. **Dual-control**: Two-person approval for Rule Pack activation, critical decisions
3. **Fail-closed**: Block on data drift, invalid signatures, stale snapshots
4. **Evidence tracking**: Every decision includes rule pack ID, source SHA-256s, timestamps
5. **Separation of Duties**: No BYPASSRLS, force RLS, audit triggers ENABLE ALWAYS

**Security gates (non-negotiable):**
- Step-up MFA for: Activate Pack, Release Shipment, Override decisions
- No silent failures: Log and alert on validation errors
- Source integrity: PDF/CSV drift detection with confidence thresholds
- Retention: 2-year for decisions, 15-day for operational logs

## Common Tasks

### Adding a new validator rule
1. Update `packages/validator/eics_ca_validator.py`
2. Add test cases to `tests/test_validator.py`
3. Update rule pack schema if needed (`schema/rule_pack.schema.json`)
4. Document the rule in `docs/validation_rules.md`

### Adding a new API endpoint
1. Define route in `apps/api/routes/`
2. Wire to validator function
3. Return 200 or 422 with error contract: `{family, code, message, evidence_pointer, ruleset_version, signature}`
4. Add integration test

### Adding a new UI screen
1. Create component in `apps/ui/src/pages/`
2. Wire to API endpoint
3. Implement acceptance UX (error messages, allowed codes, caps, banners)
4. Match validator copy exactly (so operators know what to fix)

## Error Contract

**All validation errors follow this shape:**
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

**UI must display:**
- Error message verbatim (matches validator)
- Evidence pointer (highlight the field)
- Ruleset version (for audit trail)

## File Organization

```
eics/
├── AGENTS.md                  ← You are here
├── README.md                  ← Project overview
├── package.json               ← Root package (scripts, deps)
├── pytest.ini                 ← pytest configuration
├── .python-version            ← Python version (3.11+)
├── schema/
│   └── rule_pack.schema.json  ← Rule pack JSON schema
├── sample_data/
│   └── rule_pack.example.json ← Example rule pack
├── packages/
│   └── validator/
│       ├── requirements.txt
│       └── eics_ca_validator.py
├── tests/
│   └── test_validator.py      ← Acceptance tests
├── apps/
│   ├── api/                   ← FastAPI backend
│   │   ├── Makefile
│   │   ├── requirements.txt
│   │   └── main.py
│   └── ui/                    ← React frontend
│       ├── package.json
│       └── src/
└── docs/
    └── validation_rules.md    ← Rule documentation
```

## BMAD + Codex Workflow

**Recommended daily loop (Build → Measure → Analyze → Decide):**

1. **Build**: Make minimal change
2. **Measure**: `pytest -q`
3. **Analyze**: `/review` in Codex
4. **Decide**: Accept or iterate

**Example Codex tasks:**
```
"Run pytest -q. If EP101 test fails, fix the mass cap logic and error message."
"Add a FastAPI route for /validate_qd_neeq that returns 422 on validation errors."
"Create a React page /packaging with fields for UN, EP code, outer codes."
```

## Contact & Support

- **Issues**: File on GitHub (bmad-code-org/BMAD-METHOD/issues)
- **Questions**: Ask in the PR or via team chat
- **Security**: Report privately to security@example.com

---

**Last updated**: 2025-11-11
**EICS Version**: 0.1.0-alpha
**Compliance**: Canada Explosives Regulations 2013
