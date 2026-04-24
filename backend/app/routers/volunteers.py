import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.database.postgres import get_db
from app.database.neo4j_db import get_session
from app.models.user import User, UserRole
from app.schemas.volunteer import VolunteerCreate, VolunteerUpdate, VolunteerResponse, ApplicationCreate, SkillInput
from app.middleware.auth import get_current_user, require_roles

router = APIRouter(prefix="/volunteers", tags=["volunteers"])

VOLUNTEER_ROLES = [UserRole.independent_volunteer, UserRole.ngo_volunteer, UserRole.ngo_core_member]


@router.post("/register")
async def register_volunteer(
    data: VolunteerCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    vol_id = current_user.neo4j_node_id or str(uuid.uuid4())

    async with get_session() as session:
        await session.run(
            """
            MERGE (v:Volunteer {id: $id})
            SET v.name = $name,
                v.email = $email,
                v.phone = $phone,
                v.lat = $lat,
                v.lng = $lng,
                v.radius_km = $radius_km,
                v.availability_json = $availability,
                v.affiliated_ngo = $ngo,
                v.reliability_score = 0.8,
                v.active_assignments = 0,
                v.hours_total = 0,
                v.tasks_completed = 0,
                v.verified = false,
                v.badge = 'Bronze',
                v.weekly_streak = 0,
                v.deleted_at = null,
                v.created_at = $created_at
            """,
            id=vol_id,
            name=data.name,
            email=data.email,
            phone=data.phone or "",
            lat=data.lat,
            lng=data.lng,
            radius_km=data.radius_km,
            availability=str(data.availability_json or {}),
            ngo=data.affiliated_ngo,
            created_at=datetime.utcnow().isoformat(),
        )

        for skill in data.skills:
            await session.run(
                """
                MERGE (s:Skill {name: $name})
                ON CREATE SET s.id = $sid, s.category = 'General', s.synonyms = []
                WITH s
                MATCH (v:Volunteer {id: $vid})
                MERGE (v)-[r:HAS_SKILL]->(s)
                SET r.verified = false, r.proof_url = $proof_url
                """,
                name=skill.name,
                sid=str(uuid.uuid4()),
                vid=vol_id,
                proof_url=skill.proof_url or "",
            )

        if data.affiliated_ngo:
            await session.run(
                """
                MATCH (v:Volunteer {id: $vid}), (n:NGO {id: $nid})
                MERGE (v)-[:MEMBER_OF]->(n)
                """,
                vid=vol_id,
                nid=data.affiliated_ngo,
            )

    await db.execute(
        update(User).where(User.id == current_user.id).values(neo4j_node_id=vol_id)
    )
    await db.commit()

    return {"id": vol_id, "message": "Volunteer profile created"}


@router.get("/{vol_id}", response_model=VolunteerResponse)
async def get_volunteer(vol_id: str):
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (v:Volunteer {id: $id})
            WHERE v.deleted_at IS NULL
            OPTIONAL MATCH (v)-[hs:HAS_SKILL]->(s:Skill)
            RETURN v, collect({name: s.name, verified: hs.verified}) AS skills
            """,
            id=vol_id,
        )
        record = await result.single()
        if not record:
            raise HTTPException(status_code=404, detail="Volunteer not found")

        v = dict(record["v"])
        return VolunteerResponse(
            id=v["id"],
            name=v.get("name", ""),
            email=v.get("email", ""),
            phone=v.get("phone"),
            lat=v.get("lat", 0),
            lng=v.get("lng", 0),
            radius_km=v.get("radius_km", 20),
            reliability_score=v.get("reliability_score", 0.8),
            active_assignments=v.get("active_assignments", 0),
            hours_total=v.get("hours_total", 0),
            tasks_completed=v.get("tasks_completed", 0),
            verified=v.get("verified", False),
            affiliated_ngo=v.get("affiliated_ngo"),
            created_at=v.get("created_at", ""),
            skills=[s for s in record["skills"] if s.get("name")],
            badges=[v.get("badge", "Bronze")],
        )


@router.patch("/{vol_id}")
async def update_volunteer(
    vol_id: str,
    data: VolunteerUpdate,
    current_user: User = Depends(get_current_user),
):
    if current_user.neo4j_node_id != vol_id and current_user.role != UserRole.super_admin:
        raise HTTPException(status_code=403, detail="Not authorized")

    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    if not updates:
        return {"message": "Nothing to update"}

    set_clause = ", ".join(f"v.{k} = ${k}" for k in updates)
    async with get_session() as session:
        await session.run(
            f"MATCH (v:Volunteer {{id: $id}}) SET {set_clause}",
            id=vol_id,
            **updates,
        )
    return {"message": "Updated"}


@router.post("/{vol_id}/skills")
async def add_skill(
    vol_id: str,
    skill: SkillInput,
    current_user: User = Depends(get_current_user),
):
    async with get_session() as session:
        await session.run(
            """
            MERGE (s:Skill {name: $name})
            ON CREATE SET s.id = $sid, s.category = 'General', s.synonyms = []
            WITH s
            MATCH (v:Volunteer {id: $vid})
            MERGE (v)-[r:HAS_SKILL]->(s)
            SET r.verified = false, r.proof_url = $proof_url
            """,
            name=skill.name,
            sid=str(uuid.uuid4()),
            vid=vol_id,
            proof_url=skill.proof_url or "",
        )
    return {"message": "Skill added"}


@router.get("/{vol_id}/matches")
async def get_matches(vol_id: str):
    """Get problems matched to this volunteer."""
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (v:Volunteer {id: $id})-[a:ASSIGNED_TO]->(p:Problem)
            WHERE a.status IN ['assigned', 'accepted', 'active']
            RETURN p.id AS problem_id, p.title AS title, p.category AS category,
                   p.urgency AS urgency, p.status AS status,
                   a.score AS score, a.status AS assignment_status, a.assigned_at AS assigned_at
            ORDER BY a.assigned_at DESC
            """,
            id=vol_id,
        )
        return await result.data()


@router.get("/{vol_id}/applications")
async def get_applications(vol_id: str):
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (v:Volunteer {id: $id})-[a:ASSIGNED_TO]->(p:Problem)
            WHERE a.status IN ['pending_ngo_approval', 'rejected_by_ngo']
            RETURN p.id AS problem_id, p.title AS title, a.status AS status, a.assigned_at AS applied_at
            ORDER BY a.assigned_at DESC
            """,
            id=vol_id,
        )
        return await result.data()


@router.post("/browse-problems")
async def browse_problems(
    lat: float = Query(...),
    lng: float = Query(...),
    radius_km: float = Query(50.0),
    category: str = Query(None),
    current_user: User = Depends(get_current_user),
):
    filters = "WHERE p.status IN ['verified', 'scored', 'matched', 'escalated'] AND p.deleted_at IS NULL"
    if category:
        filters += " AND p.category = $category"

    async with get_session() as session:
        result = await session.run(
            f"""
            MATCH (p:Problem)
            {filters}
            WITH p, sqrt((p.lat - $lat)^2 + (p.lng - $lng)^2) * 111.0 AS dist_km
            WHERE dist_km <= $radius_km
            RETURN p.id AS id, p.title AS title, p.category AS category,
                   p.urgency AS urgency, p.status AS status, p.lat AS lat, p.lng AS lng,
                   p.slots_open AS slots_open, p.priority_score AS priority_score,
                   dist_km AS distance_km
            ORDER BY dist_km ASC
            LIMIT 50
            """,
            lat=lat, lng=lng, radius_km=radius_km, category=category,
        )
        return await result.data()
