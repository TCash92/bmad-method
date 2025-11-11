"""
EICS Validator Acceptance Tests
Tests EP101 30kg cap, Schedule-1 row locks, SP-76 pyrotechnician gate, QD/NEEQ shaped-charge math
"""

import pytest
import json
import sys
from pathlib import Path

# Add parent directory to path to import validator
sys.path.insert(0, str(Path(__file__).parent.parent))

from packages.validator.eics_ca_validator import (
    activate_rule_pack,
    validate_cgsb_packaging,
    validate_schedule1_consignment,
    validate_qd_neeq,
    validate_authorization_snapshot,
    ValidationError
)


@pytest.fixture(scope="module")
def rule_pack():
    """Load sample rule pack for tests"""
    pack_path = Path(__file__).parent.parent / "sample_data" / "rule_pack.example.json"
    with open(pack_path) as f:
        pack_data = json.load(f)
    activate_rule_pack(pack_data)
    return pack_data


class TestCGSBPackaging:
    """Test EP/CEP packaging validation (CGSB-43.151-2024)"""

    def test_ep101_30kg_pass(self, rule_pack):
        """EP101: UN0042 @ 30kg with 4G should pass"""
        result = validate_cgsb_packaging(
            un_code="UN0042",
            ep_code="EP101",
            outer_un_code="4G",
            outer_gross_mass_kg=30.0,
            inner_units=10,
            inner_neq_kg_each=2.5
        )
        assert result["valid"] is True
        assert result["ep_cep_id"] == "EP101"
        assert result["total_neq_kg"] == 25.0

    def test_ep101_30kg_fail_mass_exceeds(self, rule_pack):
        """EP101: UN0042 @ 31kg should fail (exceeds 30kg cap)"""
        with pytest.raises(ValidationError) as exc_info:
            validate_cgsb_packaging(
                un_code="UN0042",
                ep_code="EP101",
                outer_un_code="4G",
                outer_gross_mass_kg=31.0,
                inner_units=10,
                inner_neq_kg_each=2.5
            )

        error = exc_info.value
        assert error.family == "CGSB_PACKAGING"
        assert error.code == "GROSS_MASS_EXCEEDS_CAP"
        assert "31" in error.message
        assert "30 kg" in error.message
        assert "UN0042" in error.message
        assert "EP101" in error.message
        assert error.evidence_pointer == "outer.gross_mass_kg"

    def test_ep101_outer_code_not_allowed(self, rule_pack):
        """EP101: UN0042 with 1H2 should fail (only 4G, 1A2 allowed)"""
        with pytest.raises(ValidationError) as exc_info:
            validate_cgsb_packaging(
                un_code="UN0042",
                ep_code="EP101",
                outer_un_code="1H2",
                outer_gross_mass_kg=25.0,
                inner_units=10,
                inner_neq_kg_each=2.0
            )

        error = exc_info.value
        assert error.family == "CGSB_PACKAGING"
        assert error.code == "OUTER_CODE_NOT_ALLOWED"
        assert "1H2" in error.message
        assert "Allowed:" in error.message
        assert error.evidence_pointer == "outer.un_code"

    def test_cep01_50kg_pass(self, rule_pack):
        """CEP01: UN0331 @ 50kg with 1A2 should pass"""
        result = validate_cgsb_packaging(
            un_code="UN0331",
            ep_code="CEP01",
            outer_un_code="1A2",
            outer_gross_mass_kg=50.0,
            inner_units=20,
            inner_neq_kg_each=2.0
        )
        assert result["valid"] is True
        assert result["ep_cep_id"] == "CEP01"
        assert result["total_neq_kg"] == 40.0

    def test_no_rule_found(self, rule_pack):
        """Should fail if EP/UN combo not in rule pack"""
        with pytest.raises(ValidationError) as exc_info:
            validate_cgsb_packaging(
                un_code="UN9999",
                ep_code="EP999",
                outer_un_code="4G",
                outer_gross_mass_kg=10.0,
                inner_units=5,
                inner_neq_kg_each=1.0
            )

        error = exc_info.value
        assert error.family == "CGSB_PACKAGING"
        assert error.code == "NO_RULE_FOUND"


class TestSchedule1Consignment:
    """Test Schedule 1 consignment validation (row locks, special provisions)"""

    def test_row_lock_valid_sub_row(self, rule_pack):
        """Schedule 1: Valid sub-row should pass"""
        result = validate_schedule1_consignment(
            row_id="Schedule1-Row3",
            sub_row="3.1",
            special_provisions=[]
        )
        assert result["valid"] is True
        assert result["row_id"] == "Schedule1-Row3"
        assert result["sub_row"] == "3.1"

    def test_row_lock_invalid_sub_row(self, rule_pack):
        """Schedule 1: Invalid sub-row should fail"""
        with pytest.raises(ValidationError) as exc_info:
            validate_schedule1_consignment(
                row_id="Schedule1-Row3",
                sub_row="3.9",  # Not in [3.1, 3.2, 3.3]
                special_provisions=[]
            )

        error = exc_info.value
        assert error.family == "SCHEDULE1_CONSIGNMENT"
        assert error.code == "INVALID_SUB_ROW"
        assert "3.9" in error.message
        assert "Valid:" in error.message
        assert error.evidence_pointer == "sub_row"

    def test_sp76_with_pyrotechnician_pass(self, rule_pack):
        """SP-76: With pyrotechnician @ 50kg should pass"""
        result = validate_schedule1_consignment(
            row_id="Schedule1-Row5",
            sub_row="5.1",
            special_provisions=["SP-76"],
            has_pyrotechnician=True,
            quantity_neq_kg=50.0
        )
        assert result["valid"] is True
        assert "SP-76" in result["special_provisions"]

    def test_sp76_without_pyrotechnician_fail(self, rule_pack):
        """SP-76: Without pyrotechnician should fail"""
        with pytest.raises(ValidationError) as exc_info:
            validate_schedule1_consignment(
                row_id="Schedule1-Row5",
                sub_row="5.1",
                special_provisions=["SP-76"],
                has_pyrotechnician=False,
                quantity_neq_kg=30.0
            )

        error = exc_info.value
        assert error.family == "SCHEDULE1_CONSIGNMENT"
        assert error.code == "SP76_PYROTECHNICIAN_REQUIRED"
        assert "licensed pyrotechnician" in error.message.lower()
        assert error.evidence_pointer == "has_pyrotechnician"

    def test_sp76_quantity_exceeds_cap(self, rule_pack):
        """SP-76: Quantity > 50kg should fail"""
        with pytest.raises(ValidationError) as exc_info:
            validate_schedule1_consignment(
                row_id="Schedule1-Row5",
                sub_row="5.1",
                special_provisions=["SP-76"],
                has_pyrotechnician=True,
                quantity_neq_kg=51.0
            )

        error = exc_info.value
        assert error.family == "SCHEDULE1_CONSIGNMENT"
        assert error.code == "SP76_QUANTITY_EXCEEDS_CAP"
        assert "51" in error.message
        assert "50 kg" in error.message

    def test_unknown_special_provision(self, rule_pack):
        """Unknown special provision should fail"""
        with pytest.raises(ValidationError) as exc_info:
            validate_schedule1_consignment(
                row_id="Schedule1-Row3",
                sub_row="3.1",
                special_provisions=["SP-999"]
            )

        error = exc_info.value
        assert error.family == "SCHEDULE1_CONSIGNMENT"
        assert error.code == "UNKNOWN_SPECIAL_PROVISION"
        assert "SP-999" in error.message


class TestQDNEEQ:
    """Test QD/NEEQ calculations (shaped charge factors, context gates)"""

    def test_qd_shaped_charge_factor_1_5(self, rule_pack):
        """QD: Shaped charge with factor 1.5 should calculate correctly"""
        result = validate_qd_neeq(
            context="QD",
            clause_id="QD-C1",
            neq_kg=100.0,
            licence_reference="LIC-12345"
        )
        assert result["valid"] is True
        assert result["neq_kg"] == 100.0
        assert result["factor"] == 1.5
        assert result["neeq_kg"] == 150.0
        assert result["licence_reference"] == "LIC-12345"

    def test_qd_shaped_charge_factor_2_0(self, rule_pack):
        """QD: Large shaped charge with factor 2.0 should calculate correctly"""
        result = validate_qd_neeq(
            context="QD",
            clause_id="QD-C2",
            neq_kg=250.0,
            licence_reference="LIC-67890"
        )
        assert result["valid"] is True
        assert result["neq_kg"] == 250.0
        assert result["factor"] == 2.0
        assert result["neeq_kg"] == 500.0

    def test_qd_bulk_explosives_factor_1_0(self, rule_pack):
        """QD: Bulk explosives with factor 1.0 should calculate correctly"""
        result = validate_qd_neeq(
            context="QD",
            clause_id="QD-C3",
            neq_kg=1000.0,
            licence_reference="LIC-BULK"
        )
        assert result["valid"] is True
        assert result["factor"] == 1.0
        assert result["neeq_kg"] == 1000.0

    def test_neeq_not_allowed_in_transport_context(self, rule_pack):
        """NEEQ calculation not allowed in Transport context (only QD)"""
        with pytest.raises(ValidationError) as exc_info:
            validate_qd_neeq(
                context="Transport",
                clause_id="QD-C1",
                neq_kg=100.0
            )

        error = exc_info.value
        assert error.family == "QD_NEEQ"
        assert error.code == "NEEQ_NOT_ALLOWED_IN_TRANSPORT"
        assert "Transport" in error.message
        assert "QD context" in error.message
        assert error.evidence_pointer == "context"

    def test_qd_licence_reference_required(self, rule_pack):
        """QD context requires licence reference"""
        with pytest.raises(ValidationError) as exc_info:
            validate_qd_neeq(
                context="QD",
                clause_id="QD-C1",
                neq_kg=100.0,
                licence_reference=None
            )

        error = exc_info.value
        assert error.family == "QD_NEEQ"
        assert error.code == "LICENCE_REFERENCE_REQUIRED"
        assert "Licence reference required" in error.message
        assert error.evidence_pointer == "licence_reference"

    def test_unknown_qd_clause(self, rule_pack):
        """Unknown QD clause should fail"""
        with pytest.raises(ValidationError) as exc_info:
            validate_qd_neeq(
                context="QD",
                clause_id="QD-C999",
                neq_kg=100.0,
                licence_reference="LIC-12345"
            )

        error = exc_info.value
        assert error.family == "QD_NEEQ"
        assert error.code == "UNKNOWN_QD_CLAUSE"
        assert "QD-C999" in error.message


class TestAuthorizationSnapshot:
    """Test NRCan Authorized Products snapshot validation (staleness, hash integrity)"""

    def test_snapshot_fresh_pass(self, rule_pack):
        """Snapshot < 7 days should pass"""
        result = validate_authorization_snapshot(
            source_name="NRCan Authorized Products",
            source_sha256="d4735e3a265e16eee03f59718b9b5d03019c07d8b6c51f90da3a666eec13ab35",
            snapshot_age_days=3
        )
        assert result["valid"] is True
        assert result["snapshot_age_days"] == 3
        assert "warning" not in result

    def test_snapshot_warn_threshold(self, rule_pack):
        """Snapshot 7-29 days should pass with warning"""
        result = validate_authorization_snapshot(
            source_name="NRCan Authorized Products",
            source_sha256="d4735e3a265e16eee03f59718b9b5d03019c07d8b6c51f90da3a666eec13ab35",
            snapshot_age_days=15
        )
        assert result["valid"] is True
        assert result["snapshot_age_days"] == 15
        assert "warning" in result
        assert "15 days" in result["warning"]
        assert "7-day" in result["warning"]

    def test_snapshot_block_threshold(self, rule_pack):
        """Snapshot >= 30 days should fail (block)"""
        with pytest.raises(ValidationError) as exc_info:
            validate_authorization_snapshot(
                source_name="NRCan Authorized Products",
                source_sha256="d4735e3a265e16eee03f59718b9b5d03019c07d8b6c51f90da3a666eec13ab35",
                snapshot_age_days=30
            )

        error = exc_info.value
        assert error.family == "AUTHORIZATION_SNAPSHOT"
        assert error.code == "SNAPSHOT_TOO_STALE"
        assert "30" in error.message
        assert "manual upload" in error.message.lower()

    def test_snapshot_hash_mismatch(self, rule_pack):
        """Snapshot with wrong hash should fail"""
        with pytest.raises(ValidationError) as exc_info:
            validate_authorization_snapshot(
                source_name="NRCan Authorized Products",
                source_sha256="0000000000000000000000000000000000000000000000000000000000000000",
                snapshot_age_days=3
            )

        error = exc_info.value
        assert error.family == "AUTHORIZATION_SNAPSHOT"
        assert error.code == "HASH_MISMATCH"
        assert "mismatch" in error.message.lower()
        assert error.evidence_pointer == "source_sha256"

    def test_snapshot_source_not_in_pack(self, rule_pack):
        """Unknown source should fail"""
        with pytest.raises(ValidationError) as exc_info:
            validate_authorization_snapshot(
                source_name="Unknown Source",
                source_sha256="abc123",
                snapshot_age_days=3
            )

        error = exc_info.value
        assert error.family == "AUTHORIZATION_SNAPSHOT"
        assert error.code == "SOURCE_NOT_IN_RULE_PACK"
        assert "Unknown Source" in error.message


class TestRulePackActivation:
    """Test rule pack activation and dual-control"""

    def test_dual_control_violation(self):
        """Rule pack with same compiled_by and reviewed_by should fail"""
        from packages.validator.eics_ca_validator import RulePack

        bad_pack = {
            "pack_id": "EICS-CA-2024.1.0",
            "ruleset_version": "2024.1.0",
            "compiled_by": {
                "name": "Alice Smith",
                "email": "alice@example.com",
                "timestamp": "2024-11-01T10:00:00Z"
            },
            "reviewed_by": {
                "name": "Alice Smith",  # Same as compiled_by
                "email": "alice@example.com",
                "timestamp": "2024-11-01T10:00:00Z"
            },
            "sources": [],
            "ep_cep_rules": {"entries": []},
            "schedule1_rules": {"row_locks": [], "special_provisions": []},
            "qd_rules": {"clauses": [], "neeq_only_in_qd": True, "licence_required": True}
        }

        with pytest.raises(ValueError, match="Dual-control violation"):
            RulePack(bad_pack)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
