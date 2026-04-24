from fastapi import APIRouter, Depends, HTTPException
from app.models.user import User, UserRole
from app.middleware.auth import require_roles, get_current_user
from app.services.matching_engine import run_matching, assign_volunteers
from app.database.neo4j_db import get_session

router = APIRouter(prefix="/matching", tags=["matching"])


@router.post("/run")
async def trigger_matching(
    problem_id: str,
    current_user: User = Depends(require_roles(
        UserRole.ngo, UserRole.ngo_core_member, UserRole.super_admin
    )),
):
    assigned = await assign_volunteers(problem_id)
    return {"problem_id": problem_id, "assigned_count": len(assigned), "assignments": assigned}


@router.get("/results/{problem_id}")
async def matching_results(problem_id: str):
    candidates = await run_matching(problem_id, top_n=20)
    return {"problem_id": problem_id, "candidates": candidates}


@router.get("/assignments/{assignment_id}/explain")
async def explain_assignment(assignment_id: str):
    """Return the scoring breakdown for an assignment edge."""
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (v:Volunteer)-[a:ASSIGNED_TO {problem_id: $id}]->(p:Problem)
            RETURN v.id AS volunteer_id, v.name AS name,
                   a.score AS score, a.reason AS reason, a.status AS status
            LIMIT 1
            """,
            id=assignment_id,
        )
        record = await result.single()
        if not record:
            raise HTTPException(status_code=404, detail="Assignment not found")
        return dict(record)


@router.post("/assignments/{volunteer_id}/{problem_id}/accept")
async def accept_assignment(
    volunteer_id: str,
    problem_id: str,
    current_user: User = Depends(get_current_user),
):
    from datetime import datetime
    async with get_session() as session:
        await session.run(
            """
            MATCH (v:Volunteer {id: $vid})-[a:ASSIGNED_TO]->(p:Problem {id: $pid})
            SET a.status = 'accepted', a.accepted_at = $now
            """,
            vid=volunteer_id,
            pid=problem_id,
            now=datetime.utcnow().isoformat(),
        )
    return {"message": "Assignment accepted"}


@router.post("/assignments/{volunteer_id}/{problem_id}/reject")
async def reject_assignment(volunteer_id: str, problem_id: str):
    async with get_session() as session:
        await session.run(
            """
            MATCH (v:Volunteer {id: $vid})-[a:ASSIGNED_TO]->(p:Problem {id: $pid})
            SET a.status = 'rejected'
            SET v.active_assignments = CASE WHEN v.active_assignments > 0 THEN v.active_assignments - 1 ELSE 0 END
            """,
            vid=volunteer_id,
            pid=problem_id,
        )
    return {"message": "Assignment rejected"}


@router.post("/assignments/{volunteer_id}/{problem_id}/leave")
async def leave_assignment(volunteer_id: str, problem_id: str, reason: str = ""):
    async with get_session() as session:
        await session.run(
            """
            MATCH (v:Volunteer {id: $vid})-[a:ASSIGNED_TO]->(p:Problem {id: $pid})
            SET a.status = 'left', a.leave_reason = $reason
            SET v.active_assignments = CASE WHEN v.active_assignments > 0 THEN v.active_assignments - 1 ELSE 0 END
            SET v.reliability_score = CASE
              WHEN v.reliability_score > 0.1 THEN v.reliability_score - 0.05
              ELSE v.reliability_score
            END
            """,
            vid=volunteer_id,
            pid=problem_id,
            reason=reason,
        )
    return {"message": "Left assignment, reliability score updated"}
