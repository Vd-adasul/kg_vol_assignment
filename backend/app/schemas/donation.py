from pydantic import BaseModel
from typing import Optional


class DonationCreate(BaseModel):
    problem_id: Optional[str] = None
    ngo_id: Optional[str] = None
    amount: float
    recurring: bool = False
    frequency: Optional[str] = None  # monthly | weekly


class DonationResponse(BaseModel):
    id: str
    donor_id: str
    problem_id: Optional[str]
    ngo_id: Optional[str]
    amount: float
    status: str
    recurring: bool
    frequency: Optional[str]
    created_at: str


class DisbursementCreate(BaseModel):
    problem_id: str
    amount: float
    proof_url: Optional[str] = None


class DisbursementResponse(BaseModel):
    id: str
    escrow_id: str
    amount: float
    proof_url: Optional[str]
    requested_by: str
    approved_by: Optional[str]
    status: str
    created_at: str
