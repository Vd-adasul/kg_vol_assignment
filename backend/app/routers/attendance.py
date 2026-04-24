import uuid
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.postgres import get_db
from app.database.neo4j_db import get_session
from app.models.user import User, UserRole
from app.schemas.problem import AttendanceCreate, AttendanceResponse
from app.middleware.auth import require_roles

router = APIRouter(prefix="/attendance", tags=["attendance"])


@router.post("/", response_model=AttendanceResponse)
async def mark_attendance(
    data: AttendanceCreate,
    current_user: User = Depends(require_roles(
        UserRole.field_worker, UserRole.ngo_core_member, UserRole.ngo
    )),
):
    async with get_session() as session:
        await session.run(
            """
            MATCH (v:Volunteer {id: $vid})-[a:ASSIGNED_TO]->(p:Problem {id: $pid})
            SET a.present = $present, a.attendance_notes = $notes, a.attendance_marked_at = $now
            """,
            vid=data.volunteer_id,
            pid=data.problem_id,
            present=data.present,
            notes=data.notes or "",
            now=datetime.utcnow().isoformat(),
        )

        if data.present:
            await session.run(
                "MATCH (v:Volunteer {id: $id}) SET v.hours_total = coalesce(v.hours_total, 0) + 4",
                id=data.volunteer_id,
            )
        else:
            await session.run(
                """
                MATCH (v:Volunteer {id: $id})
                SET v.reliability_score = CASE
                  WHEN v.reliability_score > 0.1 THEN v.reliability_score - 0.1
                  ELSE 0.0
                END
                """,
                id=data.volunteer_id,
            )

    return AttendanceResponse(
        id=str(uuid.uuid4()),
        problem_id=data.problem_id,
        volunteer_id=data.volunteer_id,
        present=data.present,
        marked_at=datetime.utcnow().isoformat(),
    )


@router.get("/problem/{problem_id}")
async def problem_attendance(
    problem_id: str,
    current_user: User = Depends(require_roles(
        UserRole.field_worker, UserRole.ngo_core_member, UserRole.ngo, UserRole.super_admin
    )),
):
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (v:Volunteer)-[a:ASSIGNED_TO]->(p:Problem {id: $pid})
            RETURN v.id AS volunteer_id, v.name AS name,
                   a.present AS present,
                   a.attendance_marked_at AS marked_at
            """,
            pid=problem_id,
        )
        return await result.data()
