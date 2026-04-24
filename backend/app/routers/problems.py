import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.postgres import get_db
from app.database.neo4j_db import get_session
from app.models.user import User, UserRole
from app.schemas.problem import ProblemCreate, ProblemUpdate, ProblemResponse, AttendanceCreate
from app.middleware.auth import get_current_user, require_roles
from app.services.ingestion_pipeline import ingest_problem
from app.services.matching_engine import assign_volunteers

router = APIRouter(prefix="/problems", tags=["problems"])


@router.post("/")
async def create_problem(
    data: ProblemCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ngo_id = None
    if data.ngo_id:
        ngo_id = data.ngo_id
    elif current_user.role in [UserRole.ngo, UserRole.ngo_core_member, UserRole.field_worker]:
        ngo_id = current_user.neo4j_node_id

    problem_id = await ingest_problem(data.model_dump(), ngo_id=ngo_id)
    background_tasks.add_task(assign_volunteers, problem_id)
    return {"id": problem_id, "message": "Problem submitted and queued for processing"}


@router.get("/nearby")
async def problems_nearby(
    lat: float = Query(...),
    lng: float = Query(...),
    radius_km: float = Query(50.0),
    category: str = Query(None),
):
    filters = "WHERE p.status IN ['verified', 'scored', 'matched', 'active', 'escalated'] AND p.deleted_at IS NULL"
    params: dict = {"lat": lat, "lng": lng, "radius_km": radius_km}
    if category:
        filters += " AND p.category = $category"
        params["category"] = category

    async with get_session() as session:
        result = await session.run(
            f"""
            MATCH (p:Problem)
            {filters}
            WITH p, sqrt((p.lat - $lat)^2 + (p.lng - $lng)^2) * 111.0 AS dist_km
            WHERE dist_km <= $radius_km
            RETURN p.id AS id, p.title AS title, p.category AS category, p.urgency AS urgency,
                   p.status AS status, p.lat AS lat, p.lng AS lng,
                   p.slots_open AS slots_open, p.priority_score AS priority_score,
                   p.upvote_count AS upvotes, dist_km AS distance_km
            ORDER BY p.priority_score DESC
            LIMIT 100
            """,
            **params,
        )
        return await result.data()


@router.get("/")
async def list_problems(
    status: str = Query(None),
    category: str = Query(None),
    ngo_id: str = Query(None),
    limit: int = Query(20),
    offset: int = Query(0),
):
    filters = ["p.deleted_at IS NULL"]
    params: dict = {"limit": limit, "skip": offset}
    if status:
        filters.append("p.status = $status")
        params["status"] = status
    if category:
        filters.append("p.category = $category")
        params["category"] = category
    if ngo_id:
        filters.append("(p)-[:OWNED_BY]->(:NGO {id: $ngo_id})")
        params["ngo_id"] = ngo_id

    where = "WHERE " + " AND ".join(filters) if filters else ""

    async with get_session() as session:
        result = await session.run(
            f"""
            MATCH (p:Problem) {where}
            RETURN p ORDER BY p.priority_score DESC SKIP $skip LIMIT $limit
            """,
            **params,
        )
        records = await result.data()
        return [dict(r["p"]) for r in records]


@router.get("/{problem_id}")
async def get_problem(problem_id: str):
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (p:Problem {id: $id})
            OPTIONAL MATCH (p)-[:REQUIRES_SKILL]->(s:Skill)
            RETURN p, collect(s.name) AS skills
            """,
            id=problem_id,
        )
        record = await result.single()
        if not record:
            raise HTTPException(status_code=404, detail="Problem not found")
        p = dict(record["p"])
        p["skills_needed"] = record["skills"]
        return p


@router.patch("/{problem_id}")
async def update_problem(
    problem_id: str,
    data: ProblemUpdate,
    current_user: User = Depends(get_current_user),
):
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    if updates:
        set_clause = ", ".join(f"p.{k} = ${k}" for k in updates)
        async with get_session() as session:
            await session.run(
                f"MATCH (p:Problem {{id: $id}}) SET {set_clause}",
                id=problem_id, **updates,
            )
    return {"message": "Updated"}


@router.delete("/{problem_id}")
async def delete_problem(
    problem_id: str,
    current_user: User = Depends(require_roles(UserRole.ngo, UserRole.ngo_core_member, UserRole.super_admin)),
):
    async with get_session() as session:
        await session.run(
            "MATCH (p:Problem {id: $id}) SET p.deleted_at = $now, p.status = 'cancelled'",
            id=problem_id,
            now=datetime.utcnow().isoformat(),
        )
    return {"message": "Problem cancelled"}


@router.post("/{problem_id}/upvote")
async def upvote_problem(problem_id: str, current_user: User = Depends(get_current_user)):
    async with get_session() as session:
        await session.run(
            "MATCH (p:Problem {id: $id}) SET p.upvote_count = coalesce(p.upvote_count, 0) + 1",
            id=problem_id,
        )
    return {"message": "Upvoted"}


@router.post("/{problem_id}/apply")
async def self_apply(
    problem_id: str,
    current_user: User = Depends(require_roles(UserRole.independent_volunteer, UserRole.ngo_volunteer)),
):
    """Independent volunteers self-apply to a problem."""
    vol_id = current_user.neo4j_node_id
    if not vol_id:
        raise HTTPException(status_code=400, detail="Create volunteer profile first")

    async with get_session() as session:
        existing = await session.run(
            "MATCH (v:Volunteer {id: $vid})-[a:ASSIGNED_TO]->(p:Problem {id: $pid}) RETURN a",
            vid=vol_id, pid=problem_id,
        )
        if await existing.single():
            raise HTTPException(status_code=409, detail="Already applied")

        await session.run(
            """
            MATCH (v:Volunteer {id: $vid}), (p:Problem {id: $pid})
            CREATE (v)-[a:ASSIGNED_TO {
                status: 'pending_ngo_approval',
                assigned_at: $now,
                score: 0.0,
                reason: 'Self-applied by independent volunteer'
            }]->(p)
            """,
            vid=vol_id,
            pid=problem_id,
            now=datetime.utcnow().isoformat(),
        )
    return {"message": "Application submitted, awaiting NGO review"}


@router.post("/{problem_id}/resolve")
async def resolve_problem(
    problem_id: str,
    current_user: User = Depends(require_roles(
        UserRole.ngo, UserRole.ngo_core_member, UserRole.field_worker, UserRole.super_admin
    )),
):
    async with get_session() as session:
        await session.run(
            "MATCH (p:Problem {id: $id}) SET p.status = 'resolved', p.resolved_at = $now",
            id=problem_id,
            now=datetime.utcnow().isoformat(),
        )
    return {"message": "Problem resolved"}


@router.get("/{problem_id}/status")
async def problem_status(problem_id: str):
    async with get_session() as session:
        result = await session.run(
            "MATCH (p:Problem {id: $id}) RETURN p.status AS status, p.updated_at AS updated",
            id=problem_id,
        )
        record = await result.single()
        if not record:
            raise HTTPException(status_code=404, detail="Not found")
        return dict(record)


@router.post("/import-csv")
async def import_csv(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles(UserRole.ngo, UserRole.ngo_core_member, UserRole.super_admin)),
):
    return {"message": "CSV import endpoint - submit multipart file in production"}
