"""
Cypher-based volunteer matching engine.
Phase 1: Graph traversal scoring (skill 40%, proximity 25%, reliability 20%, priority 15%)
Phase 4: PyKEEN embeddings - STUB (future)
"""
import math
from typing import List, Dict, Any
from app.database.neo4j_db import get_session


async def run_matching(problem_id: str, top_n: int = 20) -> List[Dict[str, Any]]:
    """Find and score top volunteer candidates for a problem."""
    cypher = """
    MATCH (p:Problem {id: $problem_id})
    WHERE p.status IN ['verified', 'scored', 'escalated']
    MATCH (p)-[:REQUIRES_SKILL]->(s:Skill)
    WITH p, collect(s.name) AS required_skills

    MATCH (v:Volunteer)
    WHERE v.active_assignments < 2
      AND v.reliability_score >= 0
      AND v.deleted_at IS NULL

    MATCH (v)-[hs:HAS_SKILL]->(vs:Skill)
    WHERE vs.name IN required_skills
    WITH p, v, required_skills,
         collect({skill: vs.name, verified: hs.verified}) AS matched_skills,
         v.lat AS vlat, v.lng AS vlng,
         p.lat AS plat, p.lng AS plng

    WITH p, v, required_skills, matched_skills,
         size(matched_skills) AS matched_count,
         size(required_skills) AS required_count,
         vlat, vlng, plat, plng

    WHERE matched_count > 0

    WITH p, v, matched_skills, matched_count, required_count,
         vlat, vlng, plat, plng,
         sqrt((vlat - plat)^2 + (vlng - plng)^2) * 111.0 AS dist_km

    WHERE dist_km <= v.radius_km

    WITH p, v, matched_skills, matched_count, required_count, dist_km,
         reduce(score = 0.0, ms IN matched_skills |
           score + CASE ms.verified WHEN true THEN 1.0 ELSE 0.7 END
         ) AS weighted_skill_score

    WITH p, v, matched_skills, dist_km, weighted_skill_score,
         toFloat(matched_count) / toFloat(required_count) AS skill_ratio,
         CASE WHEN v.radius_km > 0 THEN 1.0 - (dist_km / v.radius_km) ELSE 1.0 END AS proximity_score

    WITH v, matched_skills, dist_km,
         (skill_ratio * 0.40
          + proximity_score * 0.25
          + v.reliability_score * 0.20
          + (p.priority_score / 10.0) * 0.15) AS total_score,
         skill_ratio, proximity_score

    ORDER BY total_score DESC
    LIMIT $top_n

    RETURN v.id AS volunteer_id,
           v.name AS volunteer_name,
           total_score AS score,
           skill_ratio,
           proximity_score,
           dist_km,
           matched_skills,
           v.reliability_score AS reliability
    """

    async with get_session() as session:
        result = await session.run(cypher, problem_id=problem_id, top_n=top_n)
        records = await result.data()
        return records


async def assign_volunteers(problem_id: str) -> List[Dict[str, Any]]:
    """Get matched volunteers and create ASSIGNED_TO edges in Neo4j."""
    problem_data = await _get_problem(problem_id)
    if not problem_data:
        return []

    slots = problem_data.get("slots_open", 1)
    candidates = await run_matching(problem_id, top_n=slots * 3)
    assigned = []

    for candidate in candidates[:slots]:
        vol_id = candidate["volunteer_id"]
        score = candidate["score"]
        reason = _build_reason(candidate)
        await _create_assignment(vol_id, problem_id, score, reason)
        assigned.append(candidate)

    if assigned:
        await _update_problem_status(problem_id, "matched")

    return assigned


async def _get_problem(problem_id: str) -> Dict | None:
    async with get_session() as session:
        result = await session.run(
            "MATCH (p:Problem {id: $id}) RETURN p.slots_open AS slots_open, p.status AS status",
            id=problem_id,
        )
        record = await result.single()
        return dict(record) if record else None


async def _create_assignment(vol_id: str, problem_id: str, score: float, reason: str):
    from datetime import datetime
    async with get_session() as session:
        await session.run(
            """
            MATCH (v:Volunteer {id: $vol_id}), (p:Problem {id: $problem_id})
            MERGE (v)-[r:ASSIGNED_TO {problem_id: $problem_id}]->(p)
            SET r.score = $score,
                r.reason = $reason,
                r.status = 'assigned',
                r.assigned_at = $now
            SET v.active_assignments = coalesce(v.active_assignments, 0) + 1
            """,
            vol_id=vol_id,
            problem_id=problem_id,
            score=score,
            reason=reason,
            now=datetime.utcnow().isoformat(),
        )


async def _update_problem_status(problem_id: str, status: str):
    async with get_session() as session:
        await session.run(
            "MATCH (p:Problem {id: $id}) SET p.status = $status",
            id=problem_id,
            status=status,
        )


def _build_reason(candidate: dict) -> str:
    skills = [m["skill"] for m in candidate.get("matched_skills", [])]
    return (
        f"Skill match {candidate['skill_ratio']:.0%}, "
        f"proximity {candidate['proximity_score']:.0%}, "
        f"matched skills: {', '.join(skills[:3])}"
    )
