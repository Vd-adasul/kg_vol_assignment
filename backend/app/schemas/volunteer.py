from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class SkillInput(BaseModel):
    name: str
    proof_url: Optional[str] = None


class VolunteerCreate(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    lat: float
    lng: float
    radius_km: float = 20.0
    skills: List[SkillInput] = []
    availability_json: Optional[dict] = None
    affiliated_ngo: Optional[str] = None  # None = independent


class VolunteerUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    radius_km: Optional[float] = None
    availability_json: Optional[dict] = None


class VolunteerResponse(BaseModel):
    id: str
    name: str
    email: str
    phone: Optional[str]
    lat: float
    lng: float
    radius_km: float
    reliability_score: float
    active_assignments: int
    hours_total: float
    tasks_completed: int
    verified: bool
    affiliated_ngo: Optional[str]
    created_at: str
    skills: List[dict] = []
    badges: List[str] = []


class ApplicationCreate(BaseModel):
    problem_id: str
    message: Optional[str] = None


class ApplicationResponse(BaseModel):
    id: str
    volunteer_id: str
    problem_id: str
    status: str
    score: Optional[float]
    created_at: str
