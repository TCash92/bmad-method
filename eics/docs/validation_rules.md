# EICS Validation Rules

This document describes the validation rules implemented in the EICS validator.

---

## 1. CGSB Packaging Validation (EP/CEP Rules)

**Source**: CGSB-43.151-2024

### Rules

**EP101: UN0042**
- **Allowed outer codes**: 4G, 1A2 only
- **Max gross mass**: 30 kg
- **Validation**: Enforces packaging caps and allowed codes

**CEP01: UN0331**
- **Allowed outer codes**: 4G, 1A2, 1H2
- **Max gross mass**: 50 kg

**CEP02: UN0332**
- **Allowed outer codes**: 4G only
- **Max gross mass**: 25 kg

### Error Codes

- `NO_RULE_FOUND`: No matching EP/CEP rule for UN code
- `OUTER_CODE_NOT_ALLOWED`: Outer package code not in allowed list
- `GROSS_MASS_EXCEEDS_CAP`: Gross mass exceeds max for this EP/CEP

### Example Error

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

---

## 2. Schedule 1 Consignment Validation

**Source**: Canada Explosives Regulations 2013, Schedule 1

### Row Lock Discipline

**Schedule1-Row3**: Valid sub-rows: 3.1, 3.2, 3.3
**Schedule1-Row5**: Valid sub-rows: 5.1, 5.2

Sub-row selector **locks after first choice**. Attempting to use an invalid sub-row fails validation.

### Special Provisions

**SP-76: Pyrotechnician Gate**
- Requires: Licensed pyrotechnician present
- Max quantity: 50 kg NEQ
- Transport document must reference pyrotechnician licence

**SP-86: Advance Notification**
- Requires: Advance notification to competent authority
- Route approval required
- Security plan mandatory

### Error Codes

- `INVALID_SUB_ROW`: Sub-row not valid for selected row
- `UNKNOWN_SPECIAL_PROVISION`: Special provision code not recognized
- `SP76_PYROTECHNICIAN_REQUIRED`: SP-76 requires licensed pyrotechnician
- `SP76_QUANTITY_EXCEEDS_CAP`: SP-76 quantity exceeds 50 kg NEQ cap

### Example Error

```json
{
  "family": "SCHEDULE1_CONSIGNMENT",
  "code": "SP76_PYROTECHNICIAN_REQUIRED",
  "message": "SP-76 requires a licensed pyrotechnician",
  "evidence_pointer": "has_pyrotechnician",
  "ruleset_version": "2024.1.0",
  "signature": "sha256:abc123..."
}
```

---

## 3. QD/NEEQ Calculation Validation

**Source**: Quantity Distance (QD) regulations

### Context Gates

**Transport Context**: NEEQ calculations **not allowed**
**QD Context**: NEEQ calculations **allowed** (licence reference required)

### QD Clauses & Factors

**QD-C1: Standard shaped charge**
- Factor: **1.5**
- Applies to: Shaped charges < 100g NEQ

**QD-C2: Large shaped charge**
- Factor: **2.0**
- Applies to: Shaped charges 100-500g NEQ

**QD-C3: Bulk explosives**
- Factor: **1.0**
- Applies to: Bulk explosives (un-contained)

### NEEQ Calculation

```
NEEQ (kg) = NEQ (kg) × Factor
```

**Example**: 100 kg NEQ with QD-C1 (factor 1.5) → **150 kg NEEQ**

### Error Codes

- `NEEQ_NOT_ALLOWED_IN_TRANSPORT`: NEEQ calculation not allowed in Transport context
- `LICENCE_REFERENCE_REQUIRED`: Licence reference required for QD context
- `UNKNOWN_QD_CLAUSE`: QD clause not recognized

### Example Error

```json
{
  "family": "QD_NEEQ",
  "code": "NEEQ_NOT_ALLOWED_IN_TRANSPORT",
  "message": "NEEQ calculations only allowed in QD context, not Transport",
  "evidence_pointer": "context",
  "ruleset_version": "2024.1.0",
  "signature": "sha256:abc123..."
}
```

---

## 4. Authorization Snapshot Validation

**Source**: NRCan Authorized Products CSV

### Staleness SLO

**Fresh**: < 7 days → Pass (no warning)
**Warn**: 7-29 days → Pass with warning
**Block**: ≥ 30 days → Fail (manual upload required)

### Hash Integrity

- Snapshot `source_sha256` must match rule pack source hash
- Mismatch = fail (tampering detected)

### Manual Upload Fallback

If snapshot age ≥ 30 days:
- Automated ingestion fails
- Manual upload path enabled (Settings → Upload Snapshot)
- Dual-control grace: Two approvers required

### Error Codes

- `SOURCE_NOT_IN_RULE_PACK`: Source not found in active rule pack
- `HASH_MISMATCH`: Source hash mismatch (tampering detected)
- `SNAPSHOT_TOO_STALE`: Snapshot age ≥ 30 days (manual upload required)

### Example Warning (7-29 days)

```json
{
  "valid": true,
  "warning": "Snapshot age 15 days exceeds 7-day warn threshold",
  "source_name": "NRCan Authorized Products",
  "source_sha256": "d4735e3a...",
  "snapshot_age_days": 15,
  "ruleset_version": "2024.1.0",
  "pack_id": "EICS-CA-2024.1.0"
}
```

### Example Error (≥ 30 days)

```json
{
  "family": "AUTHORIZATION_SNAPSHOT",
  "code": "SNAPSHOT_TOO_STALE",
  "message": "Snapshot age 30 days exceeds 30-day block threshold (manual upload required)",
  "evidence_pointer": "snapshot_age_days",
  "ruleset_version": "2024.1.0",
  "signature": "sha256:abc123..."
}
```

---

## 5. Rule Pack Activation

**Source**: EICS audit requirements

### Dual-Control Gate

**Rule**: `compiled_by.name ≠ reviewed_by.name`

**Enforcement**: Rule pack activation fails if compiled and reviewed by the same person.

### Schema Validation

All rule packs validated against `schema/rule_pack.schema.json` before activation.

### Error Codes

- `DUAL_CONTROL_VIOLATION`: compiled_by and reviewed_by must be different people
- `SCHEMA_VALIDATION_ERROR`: Rule pack fails schema validation

### Example Error

```
ValueError: Dual-control violation: compiled_by and reviewed_by must be different people
```

---

## Error Contract Summary

All validation errors follow this contract:

```typescript
interface ValidationError {
  family: string;           // Error family (e.g., "CGSB_PACKAGING")
  code: string;             // Error code (e.g., "GROSS_MASS_EXCEEDS_CAP")
  message: string;          // Human-readable message
  evidence_pointer: string; // Field path (e.g., "outer.gross_mass_kg")
  ruleset_version: string;  // Ruleset version (e.g., "2024.1.0")
  signature: string;        // Rule pack signature (e.g., "sha256:abc123...")
}
```

**HTTP Status**: 422 Unprocessable Entity

---

## UI Display Requirements

For every validation error, the UI **must** display:

1. **Error message** (verbatim from validator)
2. **Evidence pointer** (highlight the field)
3. **Ruleset version** (for audit trail)

**Example**:

```
[ERROR] CGSB_PACKAGING • GROSS_MASS_EXCEEDS_CAP

Gross mass 31 kg exceeds 30 kg for UN0042 under EP101

Field: outer.gross_mass_kg
Ruleset: 2024.1.0
```

---

## Audit Trail Requirements

Every decision **must** include:

- Rule pack ID (e.g., "EICS-CA-2024.1.0")
- Ruleset version (e.g., "2024.1.0")
- Source SHA-256 hashes (all sources)
- Timestamp (UTC, ISO 8601)
- Evidence pointer (on errors)

**Retention**:
- Decisions: **2 years**
- Operational logs: **15 days**

---

*Last updated: 2025-11-11*
