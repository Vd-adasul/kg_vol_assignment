"""
Matki-style weekly leaderboard computation.
Volunteer: tasks(+10), hours(+1/hr), no-show(-15), urgency bonus(+5), streak multiplier
NGO: problems closed(+10), fund utilisation >80%(+5), volunteer retention(+5), upvotes(+1)
"""
from datetime import datetime, timedelta
from typing import List, Dict
from app.database.neo4j_db import get_session


async def compute_volunteer_leaderboard() -> List[Dict]:
    week_ago = (datetime.utcnow() - timedelta(days=7)).isoformat()

    cypher = """
    MATCH (v:Volunteer)
    WHERE v.deleted_at IS NULL

    OPTIONAL MATCH (v)-[c:COMPLETED]->(p:Problem)
    WHERE c.completed_at >= $week_ago

    OPTIONAL MATCH (v)-[ns:ASSIGNED_TO {status: 'no_show'}]->(pns:Problem)
    WHERE ns.assigned_at >= $week_ago

    WITH v,
         count(DISTINCT c) AS tasks_done,
         sum(CASE WHEN p.urgency IN ['high', 'critical'] THEN 1 ELSE 0 END) AS urgent_tasks,
         count(DISTINCT ns) AS no_shows,
         coalesce(v.hours_total, 0) AS total_hours

    WITH v, tasks_done, urgent_tasks, no_shows, total_hours,
         CASE
           WHEN v.weekly_streak >= 4 THEN 1.5
           WHEN v.weekly_streak = 3 THEN 1.2
           WHEN v.weekly_streak = 2 THEN 1.1
           ELSE 1.0
         END AS streak_mult

    WITH v,
         ((tasks_done * 10 + total_hours * 1 + urgent_tasks * 5 - no_shows * 15) * streak_mult) AS raw_score

    WHERE raw_score >= 0
    RETURN v.id AS id, v.name AS name, raw_score AS score, v.affiliated_ngo AS ngo
    ORDER BY score DESC
    """

    async with get_session() as session:
        result = await session.run(cypher, week_ago=week_ago)
        records = await result.data()

    ranked = []
    for i, r in enumerate(records, 1):
        badge = _get_badge(i, len(records))
        ranked.append({**r, "rank": i, "badge": badge})
        await _update_volunteer_badge(r["id"], badge)

    return ranked


async def compute_ngo_leaderboard() -> List[Dict]:
    week_ago = (datetime.utcnow() - timedelta(days=7)).isoformat()

    cypher = """
    MATCH (n:NGO {status: 'approved'})
    OPTIONAL MATCH (n)<-[:OWNED_BY]-(p:Problem {status: 'resolved'})
    WHERE p.resolved_at >= $week_ago

    OPTIONAL MATCH (n)<-[:MEMBER_OF]-(v:Volunteer)

    WITH n, count(DISTINCT p) AS closed, count(DISTINCT v) AS vol_count,
         sum(CASE WHEN p2.upvote_count IS NOT NULL THEN p2.upvote_count ELSE 0 END) AS upvotes
    MATCH (n)<-[:OWNED_BY]-(p2:Problem)
    WHERE p2.status IN ['active', 'resolved']

    WITH n, closed, vol_count, upvotes,
         (closed * 10 + upvotes * 1 + vol_count * 0.5) AS raw_score

    RETURN n.id AS id, n.name AS name, raw_score AS score
    ORDER BY score DESC
    """

    async with get_session() as session:
        result = await session.run(cypher, week_ago=week_ago)
        records = await result.data()

    return [{"rank": i, "badge": _get_badge(i, len(records)), **r} for i, r in enumerate(records, 1)]


def _get_badge(rank: int, total: int) -> str:
    if total == 0:
        return "Bronze"
    pct = rank / total
    if pct <= 0.03:
        return "Platinum"
    if pct <= 0.10:
        return "Gold"
    if pct <= 0.25:
        return "Silver"
    return "Bronze"


async def _update_volunteer_badge(vol_id: str, badge: str):
    async with get_session() as session:
        await session.run(
            "MATCH (v:Volunteer {id: $id}) SET v.badge = $badge",
            id=vol_id,
            badge=badge,
        )
