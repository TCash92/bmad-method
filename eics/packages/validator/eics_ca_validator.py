"""
EICS Canada Validator
Validates explosives packaging, consignments, and QD calculations per Canada Explosives Regulations 2013
"""

import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class ValidationError(Exception):
    """Structured validation error with audit trail"""
    family: str
    code: str
    message: str
    evidence_pointer: str
    ruleset_version: str
    signature: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "family": self.family,
            "code": self.code,
            "message": self.message,
            "evidence_pointer": self.evidence_pointer,
            "ruleset_version": self.ruleset_version,
            "signature": self.signature
        }


class RulePack:
    """Rule pack loader and accessor"""

    def __init__(self, pack_data: Dict[str, Any]):
        self.pack_id = pack_data["pack_id"]
        self.ruleset_version = pack_data["ruleset_version"]
        self.compiled_by = pack_data["compiled_by"]
        self.reviewed_by = pack_data["reviewed_by"]
        self.sources = pack_data["sources"]
        self.ep_cep_rules = pack_data["ep_cep_rules"]
        self.schedule1_rules = pack_data["schedule1_rules"]
        self.qd_rules = pack_data["qd_rules"]
        self.signature = pack_data.get("signature", "")

        # Validate dual-control (compiled_by != reviewed_by)
        if self.compiled_by["name"] == self.reviewed_by["name"]:
            raise ValueError(
                "Dual-control violation: compiled_by and reviewed_by must be different people"
            )

    @classmethod
    def load_from_file(cls, filepath: str) -> 'RulePack':
        """Load rule pack from JSON file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        return cls(data)

    def find_ep_cep_rule(self, ep_cep_id: str, un_code: str) -> Optional[Dict[str, Any]]:
        """Find EP/CEP rule by ID and UN code"""
        for entry in self.ep_cep_rules["entries"]:
            if entry["ep_cep_id"] == ep_cep_id and entry["un_code"] == un_code:
                return entry
        return None

    def find_qd_clause(self, clause_id: str) -> Optional[Dict[str, Any]]:
        """Find QD clause by ID"""
        for clause in self.qd_rules["clauses"]:
            if clause["clause_id"] == clause_id:
                return clause
        return None

    def find_special_provision(self, sp_code: str) -> Optional[Dict[str, Any]]:
        """Find special provision by code"""
        for sp in self.schedule1_rules["special_provisions"]:
            if sp["sp_code"] == sp_code:
                return sp
        return None


# Global rule pack (loaded at startup)
_current_rule_pack: Optional[RulePack] = None


def activate_rule_pack(pack_data: Dict[str, Any]) -> None:
    """Activate a rule pack (enforces dual-control)"""
    global _current_rule_pack
    _current_rule_pack = RulePack(pack_data)


def get_current_rule_pack() -> RulePack:
    """Get currently active rule pack"""
    if _current_rule_pack is None:
        raise RuntimeError("No rule pack activated. Call activate_rule_pack() first.")
    return _current_rule_pack


def validate_cgsb_packaging(
    un_code: str,
    ep_code: str,
    outer_un_code: str,
    outer_gross_mass_kg: float,
    inner_units: int,
    inner_neq_kg_each: float
) -> Dict[str, Any]:
    """
    Validate CGSB-43.151 packaging requirements (EP/CEP rules)

    Returns:
        Success dict with details, or raises ValidationError

    Raises:
        ValidationError: If validation fails
    """
    pack = get_current_rule_pack()

    # Find rule
    rule = pack.find_ep_cep_rule(ep_code, un_code)
    if rule is None:
        raise ValidationError(
            family="CGSB_PACKAGING",
            code="NO_RULE_FOUND",
            message=f"No {ep_code} rule found for {un_code}",
            evidence_pointer="ep_code",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    # Check allowed outer codes
    if outer_un_code not in rule["allowed_outer_codes"]:
        allowed = ", ".join(rule["allowed_outer_codes"])
        raise ValidationError(
            family="CGSB_PACKAGING",
            code="OUTER_CODE_NOT_ALLOWED",
            message=f"Outer code {outer_un_code} not allowed for {un_code} under {ep_code}. Allowed: {allowed}",
            evidence_pointer="outer.un_code",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    # Check gross mass cap
    max_mass = rule["max_gross_mass_kg"]
    if outer_gross_mass_kg > max_mass:
        raise ValidationError(
            family="CGSB_PACKAGING",
            code="GROSS_MASS_EXCEEDS_CAP",
            message=f"Gross mass {outer_gross_mass_kg} kg exceeds {max_mass} kg for {un_code} under {ep_code}",
            evidence_pointer="outer.gross_mass_kg",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    return {
        "valid": True,
        "ep_cep_id": ep_code,
        "un_code": un_code,
        "total_neq_kg": inner_units * inner_neq_kg_each,
        "ruleset_version": pack.ruleset_version,
        "pack_id": pack.pack_id
    }


def validate_schedule1_consignment(
    row_id: str,
    sub_row: str,
    special_provisions: List[str],
    has_pyrotechnician: bool = False,
    quantity_neq_kg: float = 0.0
) -> Dict[str, Any]:
    """
    Validate Schedule 1 consignment rules (row locks, special provisions)

    Returns:
        Success dict with details, or raises ValidationError

    Raises:
        ValidationError: If validation fails
    """
    pack = get_current_rule_pack()

    # Check row lock (sub-row must be valid for row)
    row_lock = None
    for lock in pack.schedule1_rules["row_locks"]:
        if lock["row_id"] == row_id:
            row_lock = lock
            break

    if row_lock and sub_row not in row_lock["sub_rows"]:
        valid_sub_rows = ", ".join(row_lock["sub_rows"])
        raise ValidationError(
            family="SCHEDULE1_CONSIGNMENT",
            code="INVALID_SUB_ROW",
            message=f"Sub-row {sub_row} not valid for {row_id}. Valid: {valid_sub_rows}",
            evidence_pointer="sub_row",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    # Check special provisions
    for sp_code in special_provisions:
        sp_rule = pack.find_special_provision(sp_code)
        if sp_rule is None:
            raise ValidationError(
                family="SCHEDULE1_CONSIGNMENT",
                code="UNKNOWN_SPECIAL_PROVISION",
                message=f"Special provision {sp_code} not recognized",
                evidence_pointer="special_provisions",
                ruleset_version=pack.ruleset_version,
                signature=pack.signature
            )

        # SP-76: Pyrotechnician requirement
        if sp_code == "SP-76":
            if not has_pyrotechnician:
                raise ValidationError(
                    family="SCHEDULE1_CONSIGNMENT",
                    code="SP76_PYROTECHNICIAN_REQUIRED",
                    message="SP-76 requires a licensed pyrotechnician",
                    evidence_pointer="has_pyrotechnician",
                    ruleset_version=pack.ruleset_version,
                    signature=pack.signature
                )

            if quantity_neq_kg > 50:
                raise ValidationError(
                    family="SCHEDULE1_CONSIGNMENT",
                    code="SP76_QUANTITY_EXCEEDS_CAP",
                    message=f"SP-76 quantity {quantity_neq_kg} kg NEQ exceeds 50 kg cap",
                    evidence_pointer="quantity_neq_kg",
                    ruleset_version=pack.ruleset_version,
                    signature=pack.signature
                )

    return {
        "valid": True,
        "row_id": row_id,
        "sub_row": sub_row,
        "special_provisions": special_provisions,
        "ruleset_version": pack.ruleset_version,
        "pack_id": pack.pack_id
    }


def validate_qd_neeq(
    context: str,
    clause_id: str,
    neq_kg: float,
    licence_reference: Optional[str] = None
) -> Dict[str, Any]:
    """
    Validate QD/NEEQ calculations (NEEQ only in QD context, shaped charge factors)

    Args:
        context: "Transport" or "QD"
        clause_id: QD clause ID
        neq_kg: Net Explosive Quantity in kg
        licence_reference: Licence reference (required for QD context)

    Returns:
        Success dict with NEEQ calculation, or raises ValidationError

    Raises:
        ValidationError: If validation fails
    """
    pack = get_current_rule_pack()

    # NEEQ only allowed in QD context
    if context == "Transport":
        raise ValidationError(
            family="QD_NEEQ",
            code="NEEQ_NOT_ALLOWED_IN_TRANSPORT",
            message="NEEQ calculations only allowed in QD context, not Transport",
            evidence_pointer="context",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    # QD context requires licence reference
    if context == "QD" and not licence_reference:
        raise ValidationError(
            family="QD_NEEQ",
            code="LICENCE_REFERENCE_REQUIRED",
            message="Licence reference required for QD context",
            evidence_pointer="licence_reference",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    # Find QD clause
    clause = pack.find_qd_clause(clause_id)
    if clause is None:
        raise ValidationError(
            family="QD_NEEQ",
            code="UNKNOWN_QD_CLAUSE",
            message=f"QD clause {clause_id} not recognized",
            evidence_pointer="clause_id",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    # Calculate NEEQ
    factor = clause["factor"]
    neeq_kg = neq_kg * factor

    return {
        "valid": True,
        "context": context,
        "clause_id": clause_id,
        "clause_description": clause["description"],
        "neq_kg": neq_kg,
        "factor": factor,
        "neeq_kg": neeq_kg,
        "licence_reference": licence_reference,
        "ruleset_version": pack.ruleset_version,
        "pack_id": pack.pack_id
    }


def validate_authorization_snapshot(
    source_name: str,
    source_sha256: str,
    snapshot_age_days: int
) -> Dict[str, Any]:
    """
    Validate NRCan Authorized Products snapshot (staleness SLO, hash integrity)

    Args:
        source_name: Source name (e.g., "NRCan Authorized Products")
        source_sha256: SHA-256 hash of snapshot
        snapshot_age_days: Age of snapshot in days

    Returns:
        Success dict, or raises ValidationError

    Raises:
        ValidationError: If validation fails
    """
    pack = get_current_rule_pack()

    # Find source in rule pack
    source = None
    for src in pack.sources:
        if src["name"] == source_name:
            source = src
            break

    if source is None:
        raise ValidationError(
            family="AUTHORIZATION_SNAPSHOT",
            code="SOURCE_NOT_IN_RULE_PACK",
            message=f"Source '{source_name}' not found in active rule pack",
            evidence_pointer="source_name",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    # Verify hash
    if source_sha256 != source["sha256"]:
        raise ValidationError(
            family="AUTHORIZATION_SNAPSHOT",
            code="HASH_MISMATCH",
            message=f"Source hash mismatch: expected {source['sha256']}, got {source_sha256}",
            evidence_pointer="source_sha256",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )

    # Check staleness SLO
    if snapshot_age_days >= 30:
        raise ValidationError(
            family="AUTHORIZATION_SNAPSHOT",
            code="SNAPSHOT_TOO_STALE",
            message=f"Snapshot age {snapshot_age_days} days exceeds 30-day block threshold (manual upload required)",
            evidence_pointer="snapshot_age_days",
            ruleset_version=pack.ruleset_version,
            signature=pack.signature
        )
    elif snapshot_age_days >= 7:
        # Warning level (7-29 days) - return success but flag warning
        return {
            "valid": True,
            "warning": f"Snapshot age {snapshot_age_days} days exceeds 7-day warn threshold",
            "source_name": source_name,
            "source_sha256": source_sha256,
            "snapshot_age_days": snapshot_age_days,
            "ruleset_version": pack.ruleset_version,
            "pack_id": pack.pack_id
        }

    return {
        "valid": True,
        "source_name": source_name,
        "source_sha256": source_sha256,
        "snapshot_age_days": snapshot_age_days,
        "ruleset_version": pack.ruleset_version,
        "pack_id": pack.pack_id
    }


def validate_everything(
    packaging_data: Dict[str, Any],
    consignment_data: Dict[str, Any],
    qd_data: Dict[str, Any],
    snapshot_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Validate all aspects (convenience function for comprehensive checks)

    Returns:
        Combined validation results, or raises first ValidationError
    """
    results = {}

    # Validate packaging
    results["packaging"] = validate_cgsb_packaging(**packaging_data)

    # Validate consignment
    results["consignment"] = validate_schedule1_consignment(**consignment_data)

    # Validate QD/NEEQ
    results["qd_neeq"] = validate_qd_neeq(**qd_data)

    # Validate snapshot
    results["snapshot"] = validate_authorization_snapshot(**snapshot_data)

    return {
        "valid": True,
        "results": results,
        "ruleset_version": get_current_rule_pack().ruleset_version,
        "pack_id": get_current_rule_pack().pack_id
    }
