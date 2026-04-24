import asyncio
from datetime import datetime
from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.leaderboard_tasks.compute_leaderboard")
def compute_leaderboard():
    asyncio.get_event_loop().run_until_complete(_compute())


async def _compute():
    from app.services.leaderboard_service import compute_volunteer_leaderboard, compute_ngo_leaderboard
    from app.database.postgres import AsyncSessionLocal
    from app.models.audit import LeaderboardSnapshot
    import uuid

    vol_results = await compute_volunteer_leaderboard()
    ngo_results = await compute_ngo_leaderboard()

    week_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    async with AsyncSessionLocal() as db:
        for r in vol_results:
            snapshot = LeaderboardSnapshot(
                id=str(uuid.uuid4()),
                week_start=week_start,
                entity_type="volunteer",
                entity_id=r["id"],
                score=r["score"],
                rank=r["rank"],
            )
            db.add(snapshot)
        for r in ngo_results:
            snapshot = LeaderboardSnapshot(
                id=str(uuid.uuid4()),
                week_start=week_start,
                entity_type="ngo",
                entity_id=r["id"],
                score=r["score"],
                rank=r["rank"],
            )
            db.add(snapshot)
        await db.commit()
