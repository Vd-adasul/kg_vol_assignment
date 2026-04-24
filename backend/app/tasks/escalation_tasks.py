"""
Hourly escalation check:
- Find problems with status verified/matched older than 24h with no accepted volunteer
- Mark escalated, increase priority +2, expand radius *1.3, relax 1 skill
"""
import asyncio
from datetime import datetime, timedelta
from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.escalation_tasks.run_escalation_check")
def run_escalation_check():
    asyncio.get_event_loop().run_until_complete(_escalate())


async def _escalate():
    from app.database.neo4j_db import get_session
    threshold = (datetime.utcnow() - timedelta(hours=24)).isoformat()

    async with get_session() as session:
        result = await session.run(
            """
            MATCH (p:Problem)
            WHERE p.status IN ['verified', 'scored', 'matched']
              AND p.created_at < $threshold
              AND p.deleted_at IS NULL
            OPTIONAL MATCH (p)<-[a:ASSIGNED_TO {status: 'accepted'}]-(v:Volunteer)
            WITH p, count(a) AS accepted_count
            WHERE accepted_count = 0
            RETURN p.id AS id
            """,
            threshold=threshold,
        )
        problems = await result.data()

    for p in problems:
        pid = p["id"]
        async with get_session() as session:
            await session.run(
                """
                MATCH (p:Problem {id: $id})
                SET p.status = 'escalated',
                    p.priority_score = p.priority_score + 2,
                    p.radius_multiplier = coalesce(p.radius_multiplier, 1.0) * 1.3
                """,
                id=pid,
            )
        from app.services.matching_engine import assign_volunteers
        await assign_volunteers(pid)
