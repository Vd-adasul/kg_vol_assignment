from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.postgres import get_db
from app.models.audit import LeaderboardSnapshot
from app.services.leaderboard_service import compute_volunteer_leaderboard, compute_ngo_leaderboard
from sqlalchemy import select

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("/volunteers")
async def volunteer_leaderboard(live: bool = False):
    if live:
        return await compute_volunteer_leaderboard()

    from app.database.neo4j_db import get_session as neo_session
    async with neo_session() as session:
        result = await session.run(
            """
            MATCH (v:Volunteer)
            WHERE v.deleted_at IS NULL
            RETURN v.id AS id, v.name AS name,
                   v.tasks_completed AS tasks_completed,
                   v.hours_total AS hours_total,
                   v.badge AS badge,
                   v.reliability_score AS reliability
            ORDER BY v.tasks_completed DESC, v.hours_total DESC
            LIMIT 50
            """
        )
        records = await result.data()
    return [{"rank": i + 1, **r} for i, r in enumerate(records)]


@router.get("/ngos")
async def ngo_leaderboard(live: bool = False):
    if live:
        return await compute_ngo_leaderboard()

    from app.database.neo4j_db import get_session as neo_session
    async with neo_session() as session:
        result = await session.run(
            """
            MATCH (n:NGO {status: 'approved'})
            OPTIONAL MATCH (n)<-[:OWNED_BY]-(p:Problem {status: 'resolved'})
            RETURN n.id AS id, n.name AS name, n.rating AS rating,
                   count(p) AS problems_resolved
            ORDER BY problems_resolved DESC, n.rating DESC
            LIMIT 20
            """
        )
        records = await result.data()
    return [{"rank": i + 1, **r} for i, r in enumerate(records)]
