import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.database.postgres import get_db
from app.database.neo4j_db import get_session
from app.models.user import User, UserRole
from app.schemas.ngo import NGOCreate, NGOUpdate, NGOResponse, NGODashboard, ApplicationDecision
from app.middleware.auth import get_current_user, require_roles

router = APIRouter(prefix="/ngos", tags=["ngos"])


@router.post("/")
async def create_ngo(
    data: NGOCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ngo)),
):
    ngo_id = str(uuid.uuid4())
    async with get_session() as session:
        await session.run(
            """
            CREATE (n:NGO {
                id: $id,
                name: $name,
                registration_no: $reg_no,
                region: $region,
                lat: $lat,
                lng: $lng,
                status: 'pending',
                rating: 0.0,
                fund_balance: 0.0,
                contact_email: $contact_email,
                contact_phone: $contact_phone,
                proof_url: $proof_url,
                deleted_at: null,
                created_at: $created_at
            })
            """,
            id=ngo_id,
            name=data.name,
            reg_no=data.registration_no,
            region=data.region,
            lat=data.lat,
            lng=data.lng,
            contact_email=data.contact_email,
            contact_phone=data.contact_phone or "",
            proof_url=data.proof_url or "",
            created_at=datetime.utcnow().isoformat(),
        )

    await db.execute(update(User).where(User.id == current_user.id).values(neo4j_node_id=ngo_id))
    await db.commit()
    return {"id": ngo_id, "message": "NGO registration submitted, awaiting approval"}


@router.get("/")
async def list_ngos(status: str = "approved"):
    async with get_session() as session:
        result = await session.run(
            "MATCH (n:NGO) WHERE n.deleted_at IS NULL AND n.status = $status RETURN n ORDER BY n.name",
            status=status,
        )
        records = await result.data()
        return [dict(r["n"]) for r in records]


@router.get("/{ngo_id}")
async def get_ngo(ngo_id: str):
    async with get_session() as session:
        result = await session.run(
            "MATCH (n:NGO {id: $id}) WHERE n.deleted_at IS NULL RETURN n",
            id=ngo_id,
        )
        record = await result.single()
        if not record:
            raise HTTPException(status_code=404, detail="NGO not found")
        return dict(record["n"])


@router.patch("/{ngo_id}")
async def update_ngo(
    ngo_id: str,
    data: NGOUpdate,
    current_user: User = Depends(get_current_user),
):
    if current_user.neo4j_node_id != ngo_id and current_user.role != UserRole.super_admin:
        raise HTTPException(status_code=403, detail="Not authorized")
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    if updates:
        set_clause = ", ".join(f"n.{k} = ${k}" for k in updates)
        async with get_session() as session:
            await session.run(f"MATCH (n:NGO {{id: $id}}) SET {set_clause}", id=ngo_id, **updates)
    return {"message": "Updated"}


@router.get("/{ngo_id}/dashboard")
async def ngo_dashboard(
    ngo_id: str,
    current_user: User = Depends(get_current_user),
):
    async with get_session() as session:
        ngo_result = await session.run("MATCH (n:NGO {id: $id}) RETURN n", id=ngo_id)
        ngo_rec = await ngo_result.single()
        if not ngo_rec:
            raise HTTPException(status_code=404, detail="NGO not found")
        ngo = dict(ngo_rec["n"])

        stats_result = await session.run(
            """
            MATCH (n:NGO {id: $id})
            OPTIONAL MATCH (n)<-[:OWNED_BY]-(p:Problem {status: 'active'})
            OPTIONAL MATCH (n)<-[:MEMBER_OF]-(v:Volunteer)
            OPTIONAL MATCH (n)<-[:OWNED_BY]-(pr:Problem {status: 'resolved'})
            RETURN count(DISTINCT p) AS active_problems,
                   count(DISTINCT v) AS total_volunteers,
                   count(DISTINCT pr) AS resolved_problems
            """,
            id=ngo_id,
        )
        stats = await stats_result.single()

    return {
        "ngo": ngo,
        "active_problems": stats["active_problems"],
        "total_volunteers": stats["total_volunteers"],
        "problems_resolved": stats["resolved_problems"],
        "funds_available": ngo.get("fund_balance", 0),
    }


@router.get("/{ngo_id}/volunteers")
async def ngo_volunteers(ngo_id: str, current_user: User = Depends(get_current_user)):
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (v:Volunteer)-[:MEMBER_OF]->(n:NGO {id: $id})
            WHERE v.deleted_at IS NULL
            RETURN v.id AS id, v.name AS name, v.reliability_score AS reliability,
                   v.tasks_completed AS tasks, v.badge AS badge, v.active_assignments AS active
            ORDER BY v.reliability_score DESC
            """,
            id=ngo_id,
        )
        return await result.data()


@router.get("/{ngo_id}/applications")
async def ngo_pending_applications(ngo_id: str, current_user: User = Depends(get_current_user)):
    """Independents who self-applied to this NGO's problems."""
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (v:Volunteer)-[a:ASSIGNED_TO {status: 'pending_ngo_approval'}]->(p:Problem)-[:OWNED_BY]->(n:NGO {id: $ngo_id})
            WHERE v.affiliated_ngo IS NULL
            RETURN v.id AS volunteer_id, v.name AS volunteer_name, v.email AS email,
                   v.reliability_score AS reliability,
                   p.id AS problem_id, p.title AS problem_title, a.assigned_at AS applied_at
            """,
            ngo_id=ngo_id,
        )
        return await result.data()


@router.post("/{ngo_id}/applications/{volunteer_id}/decide")
async def decide_application(
    ngo_id: str,
    volunteer_id: str,
    body: ApplicationDecision,
    current_user: User = Depends(require_roles(UserRole.ngo, UserRole.ngo_core_member)),
):
    new_status = "accepted" if body.decision == "approve" else "rejected_by_ngo"
    async with get_session() as session:
        await session.run(
            """
            MATCH (v:Volunteer {id: $vid})-[a:ASSIGNED_TO]->(p:Problem)-[:OWNED_BY]->(n:NGO {id: $nid})
            WHERE a.status = 'pending_ngo_approval'
            SET a.status = $new_status
            """,
            vid=volunteer_id,
            nid=ngo_id,
            new_status=new_status,
        )
        if body.decision == "approve":
            await session.run(
                "MATCH (v:Volunteer {id: $id}) SET v.active_assignments = coalesce(v.active_assignments, 0) + 1",
                id=volunteer_id,
            )
    return {"message": f"Application {body.decision}d"}


@router.post("/{ngo_id}/approve")
async def approve_ngo(
    ngo_id: str,
    current_user: User = Depends(require_roles(UserRole.super_admin)),
    db: AsyncSession = Depends(get_db),
):
    async with get_session() as session:
        await session.run(
            "MATCH (n:NGO {id: $id}) SET n.status = 'approved'",
            id=ngo_id,
        )
    return {"message": "NGO approved"}


@router.post("/{ngo_id}/reject")
async def reject_ngo(
    ngo_id: str,
    current_user: User = Depends(require_roles(UserRole.super_admin)),
):
    async with get_session() as session:
        await session.run(
            "MATCH (n:NGO {id: $id}) SET n.status = 'rejected'",
            id=ngo_id,
        )
    return {"message": "NGO rejected"}
