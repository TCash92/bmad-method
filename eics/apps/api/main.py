"""
EICS Canada API
FastAPI backend exposing validator routes with 422 error contract
"""

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import sys
from pathlib import Path

# Add validator to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from packages.validator.eics_ca_validator import (
    activate_rule_pack,
    validate_cgsb_packaging,
    validate_schedule1_consignment,
    validate_qd_neeq,
    validate_authorization_snapshot,
    ValidationError,
)

app = FastAPI(
    title="EICS Canada API",
    description="Explosives Information and Compliance System - Canada Mode",
    version="0.1.0-alpha"
)

# CORS configuration (adjust for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Request/Response Models
# ============================================================================

class CGSBPackagingRequest(BaseModel):
    """Request model for CGSB packaging validation"""
    un_code: str = Field(..., pattern=r"^UN\d{4}$", examples=["UN0042"])
    ep_code: str = Field(..., pattern=r"^(EP|CEP)\d+$", examples=["EP101"])
    outer_un_code: str = Field(..., examples=["4G"])
    outer_gross_mass_kg: float = Field(..., gt=0, examples=[30.0])
    inner_units: int = Field(..., gt=0, examples=[10])
    inner_neq_kg_each: float = Field(..., gt=0, examples=[2.5])


class Schedule1ConsignmentRequest(BaseModel):
    """Request model for Schedule 1 consignment validation"""
    row_id: str = Field(..., examples=["Schedule1-Row3"])
    sub_row: str = Field(..., examples=["3.1"])
    special_provisions: List[str] = Field(default_factory=list, examples=[["SP-76"]])
    has_pyrotechnician: bool = Field(default=False)
    quantity_neq_kg: float = Field(default=0.0, ge=0)


class QDNEEQRequest(BaseModel):
    """Request model for QD/NEEQ validation"""
    context: str = Field(..., pattern=r"^(Transport|QD)$", examples=["QD"])
    clause_id: str = Field(..., examples=["QD-C1"])
    neq_kg: float = Field(..., gt=0, examples=[100.0])
    licence_reference: Optional[str] = Field(None, examples=["LIC-12345"])


class AuthorizationSnapshotRequest(BaseModel):
    """Request model for authorization snapshot validation"""
    source_name: str = Field(..., examples=["NRCan Authorized Products"])
    source_sha256: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    snapshot_age_days: int = Field(..., ge=0, examples=[3])


class RulePackActivationRequest(BaseModel):
    """Request model for rule pack activation"""
    pack_data: Dict[str, Any]


class ValidationErrorResponse(BaseModel):
    """Response model for validation errors (422)"""
    family: str
    code: str
    message: str
    evidence_pointer: str
    ruleset_version: str
    signature: str


# ============================================================================
# Startup: Load sample rule pack
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Load sample rule pack on startup"""
    import json

    pack_path = Path(__file__).parent.parent.parent / "sample_data" / "rule_pack.example.json"
    with open(pack_path) as f:
        pack_data = json.load(f)

    activate_rule_pack(pack_data)
    print(f"✅ Activated rule pack: {pack_data['pack_id']}")


# ============================================================================
# Routes
# ============================================================================

@app.get("/")
async def root():
    """Health check"""
    return {
        "service": "EICS Canada API",
        "version": "0.1.0-alpha",
        "status": "operational"
    }


@app.get("/health")
async def health():
    """Detailed health check"""
    from packages.validator.eics_ca_validator import get_current_rule_pack

    try:
        pack = get_current_rule_pack()
        return {
            "status": "healthy",
            "rule_pack": {
                "pack_id": pack.pack_id,
                "ruleset_version": pack.ruleset_version
            }
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")


@app.post("/validate_cgsb_packaging")
async def api_validate_cgsb_packaging(request: CGSBPackagingRequest):
    """
    Validate CGSB-43.151 packaging requirements (EP/CEP rules)

    Returns:
        200: Validation successful
        422: Validation error with error contract
    """
    try:
        result = validate_cgsb_packaging(
            un_code=request.un_code,
            ep_code=request.ep_code,
            outer_un_code=request.outer_un_code,
            outer_gross_mass_kg=request.outer_gross_mass_kg,
            inner_units=request.inner_units,
            inner_neq_kg_each=request.inner_neq_kg_each
        )
        return result
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=e.to_dict()
        )


@app.post("/validate_schedule1_consignment")
async def api_validate_schedule1_consignment(request: Schedule1ConsignmentRequest):
    """
    Validate Schedule 1 consignment rules (row locks, special provisions)

    Returns:
        200: Validation successful
        422: Validation error with error contract
    """
    try:
        result = validate_schedule1_consignment(
            row_id=request.row_id,
            sub_row=request.sub_row,
            special_provisions=request.special_provisions,
            has_pyrotechnician=request.has_pyrotechnician,
            quantity_neq_kg=request.quantity_neq_kg
        )
        return result
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=e.to_dict()
        )


@app.post("/validate_qd_neeq")
async def api_validate_qd_neeq(request: QDNEEQRequest):
    """
    Validate QD/NEEQ calculations (NEEQ only in QD context, shaped charge factors)

    Returns:
        200: Validation successful with NEEQ calculation
        422: Validation error with error contract
    """
    try:
        result = validate_qd_neeq(
            context=request.context,
            clause_id=request.clause_id,
            neq_kg=request.neq_kg,
            licence_reference=request.licence_reference
        )
        return result
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=e.to_dict()
        )


@app.post("/validate_authorization_snapshot")
async def api_validate_authorization_snapshot(request: AuthorizationSnapshotRequest):
    """
    Validate NRCan Authorized Products snapshot (staleness SLO, hash integrity)

    Returns:
        200: Validation successful (may include warning)
        422: Validation error with error contract
    """
    try:
        result = validate_authorization_snapshot(
            source_name=request.source_name,
            source_sha256=request.source_sha256,
            snapshot_age_days=request.snapshot_age_days
        )
        return result
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=e.to_dict()
        )


@app.post("/packs/activate")
async def api_activate_rule_pack(request: RulePackActivationRequest):
    """
    Activate a new rule pack (enforces schema and dual-control)

    Returns:
        200: Activation successful
        400: Invalid pack data or dual-control violation
    """
    try:
        activate_rule_pack(request.pack_data)
        return {
            "status": "activated",
            "pack_id": request.pack_data["pack_id"],
            "ruleset_version": request.pack_data["ruleset_version"]
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Activation failed: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
