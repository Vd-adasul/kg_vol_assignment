from pydantic import BaseModel
from typing import Optional, List


class ProblemCreate(BaseModel):
    title: str
    description: str
    category: Optional[str] = None  # filled by LLM if empty
    urgency: Optional[str] = "medium"
    lat: float
    lng: float
    slots_open: int = 1
    skills_needed: List[str] = []
    estimated_days: Optional[int] = None
    proof_required: bool = False
    ngo_id: Optional[str] = None
    source: str = "form"  # form | csv | manual | webhook


class ProblemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    urgency: Optional[str] = None
    slots_open: Optional[int] = None
    status: Optional[str] = None


class ProblemResponse(BaseModel):
    id: str
    title: str
    description: str
    category: str
    urgency: str
    status: str
    lat: float
    lng: float
    priority_score: float
    slots_open: int
    upvote_count: int
    skills_needed: List[str]
    estimated_days: Optional[int]
    ngo_id: Optional[str]
    created_at: str
    resolved_at: Optional[str]


class AttendanceCreate(BaseModel):
    problem_id: str
    volunteer_id: str
    present: bool
    notes: Optional[str] = None


class AttendanceResponse(BaseModel):
    id: str
    problem_id: str
    volunteer_id: str
    present: bool
    marked_at: str
