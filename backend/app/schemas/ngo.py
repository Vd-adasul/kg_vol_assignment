from pydantic import BaseModel
from typing import Optional, List


class NGOCreate(BaseModel):
    name: str
    registration_no: str
    region: str
    lat: float
    lng: float
    contact_email: str
    contact_phone: Optional[str] = None
    proof_url: Optional[str] = None


class NGOUpdate(BaseModel):
    name: Optional[str] = None
    region: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    contact_phone: Optional[str] = None


class NGOResponse(BaseModel):
    id: str
    name: str
    registration_no: str
    region: str
    lat: float
    lng: float
    status: str
    rating: float
    fund_balance: float
    created_at: str


class NGODashboard(BaseModel):
    ngo: NGOResponse
    active_problems: int
    volunteers_deployed: int
    funds_available: float
    total_volunteers: int
    problems_resolved: int


class ApplicationDecision(BaseModel):
    decision: str  # approve | reject
    reason: Optional[str] = None
