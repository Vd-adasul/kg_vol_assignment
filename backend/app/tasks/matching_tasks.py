import asyncio
from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.matching_tasks.run_matching_for_problem")
def run_matching_for_problem(problem_id: str):
    from app.services.matching_engine import assign_volunteers
    return asyncio.get_event_loop().run_until_complete(assign_volunteers(problem_id))


@celery_app.task(name="app.tasks.matching_tasks.run_matching_all")
def run_matching_all():
    """Re-run matching for all unmatched problems."""
    async def _run():
        from app.database.neo4j_db import get_session
        from app.services.matching_engine import assign_volunteers
        async with get_session() as session:
            result = await session.run(
                "MATCH (p:Problem) WHERE p.status IN ['verified', 'scored'] RETURN p.id AS id"
            )
            problems = await result.data()
        for p in problems:
            await assign_volunteers(p["id"])

    asyncio.get_event_loop().run_until_complete(_run())
