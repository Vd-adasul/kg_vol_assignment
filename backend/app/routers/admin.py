import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func
from app.database.postgres import get_db
from app.database.neo4j_db import get_session
from app.models.user import User, UserRole
from app.models.audit import AuditLog
from app.models.donation import Donation
from app.middleware.auth import require_roles

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
async def platform_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.super_admin)),
):
    async with get_session() as session:
        vol_result = await session.run("MATCH (v:Volunteer) WHERE v.deleted_at IS NULL RETURN count(v) AS count")
        ngo_result = await session.run("MATCH (n:NGO {status: 'approved'}) RETURN count(n) AS count")
        prob_result = await session.run("MATCH (p:Problem) WHERE p.deleted_at IS NULL RETURN count(p) AS count")
        active_result = await session.run("MATCH (p:Problem {status: 'active'}) RETURN count(p) AS count")

        vol_count = (await vol_result.single())["count"]
        ngo_count = (await ngo_result.single())["count"]
        prob_count = (await prob_result.single())["count"]
        active_count = (await active_result.single())["count"]

    donation_result = await db.execute(select(func.sum(Donation.amount)))
    total_donated = donation_result.scalar() or 0

    return {
        "volunteers": vol_count,
        "ngos": ngo_count,
        "problems": prob_count,
        "active_problems": active_count,
        "total_donated": total_donated,
    }


@router.get("/escalations")
async def get_escalations(
    current_user: User = Depends(require_roles(UserRole.super_admin)),
):
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (p:Problem {status: 'escalated'})
            WHERE p.deleted_at IS NULL
            RETURN p.id AS id, p.title AS title, p.category AS category,
                   p.urgency AS urgency, p.created_at AS created_at,
                   p.priority_score AS priority_score
            ORDER BY p.priority_score DESC
            """
        )
        return await result.data()


@router.post("/flag/{entity_type}/{entity_id}")
async def flag_entity(
    entity_type: str,
    entity_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.super_admin)),
):
    label = entity_type.capitalize()
    async with get_session() as session:
        await session.run(
            f"MATCH (n:{label} {{id: $id}}) SET n.flagged = true, n.flagged_at = $now",
            id=entity_id,
            now=datetime.utcnow().isoformat(),
        )

    log = AuditLog(
        id=str(uuid.uuid4()),
        admin_id=current_user.id,
        action="flag",
        entity_type=entity_type,
        entity_id=entity_id,
        diff_json={"flagged": True},
        created_at=datetime.utcnow(),
    )
    db.add(log)
    await db.commit()
    return {"message": f"Flagged {entity_type} {entity_id}"}


@router.post("/suspend/{user_id}")
async def suspend_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.super_admin)),
):
    await db.execute(update(User).where(User.id == user_id).values(is_active=False))

    log = AuditLog(
        id=str(uuid.uuid4()),
        admin_id=current_user.id,
        action="suspend",
        entity_type="user",
        entity_id=user_id,
        diff_json={"is_active": False},
        created_at=datetime.utcnow(),
    )
    db.add(log)
    await db.commit()
    return {"message": "User suspended"}


@router.get("/audit-log")
async def audit_log(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.super_admin)),
):
    result = await db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)
    )
    logs = result.scalars().all()
    return [
        {
            "id": l.id,
            "admin_id": l.admin_id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "diff": l.diff_json,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/trends")
async def trends(current_user: User = Depends(require_roles(UserRole.super_admin))):
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (p:Problem)
            WHERE p.deleted_at IS NULL
            RETURN p.category AS category, p.status AS status, count(p) AS count
            ORDER BY count DESC
            """
        )
        return await result.data()


@router.post("/verify-skill/{volunteer_id}/{skill_name}")
async def verify_skill(
    volunteer_id: str,
    skill_name: str,
    current_user: User = Depends(require_roles(UserRole.super_admin, UserRole.ngo_core_member)),
):
    async with get_session() as session:
        await session.run(
            """
            MATCH (v:Volunteer {id: $vid})-[r:HAS_SKILL]->(s:Skill {name: $skill})
            SET r.verified = true
            """,
            vid=volunteer_id,
            skill=skill_name,
        )
    return {"message": "Skill verified"}
