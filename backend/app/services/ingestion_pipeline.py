"""
4-stage data ingestion pipeline:
Stage 1: Write raw :Problem node to Neo4j
Stage 2: Ollama LLM triplet extraction → skills, category, urgency
Stage 3: Deduplication (TF-IDF cosine similarity)
Stage 4: Priority scoring → trigger matching
"""
import uuid
import json
import httpx
import math
from datetime import datetime
from typing import Optional, List, Dict
from app.database.neo4j_db import get_session
from app.config import get_settings

settings = get_settings()

CATEGORIES = ["Health", "Education", "Environment", "Infrastructure", "Food", "Safety", "Other"]
URGENCY_WEIGHTS = {"low": 1, "medium": 2, "high": 3, "critical": 4}


async def ingest_problem(data: dict, ngo_id: Optional[str] = None) -> str:
    problem_id = str(uuid.uuid4())
    await _stage1_write_raw(problem_id, data, ngo_id)
    llm_result = await _stage2_llm_extract(problem_id, data.get("description", ""))
    await _stage3_deduplication(problem_id)
    await _stage4_priority_score(problem_id)
    return problem_id


async def _stage1_write_raw(problem_id: str, data: dict, ngo_id: Optional[str]):
    async with get_session() as session:
        await session.run(
            """
            CREATE (p:Problem {
                id: $id,
                title: $title,
                description: $description,
                category: $category,
                urgency: $urgency,
                status: 'submitted',
                lat: $lat,
                lng: $lng,
                priority_score: 0.0,
                slots_open: $slots_open,
                upvote_count: 0,
                skills_needed: $skills_needed,
                estimated_days: $estimated_days,
                proof_required: $proof_required,
                ngo_id: $ngo_id,
                created_at: $created_at,
                deleted_at: null,
                resolved_at: null
            })
            """,
            id=problem_id,
            title=data.get("title", "Untitled"),
            description=data.get("description", ""),
            category=data.get("category", "Other"),
            urgency=data.get("urgency", "medium"),
            lat=data.get("lat", 0.0),
            lng=data.get("lng", 0.0),
            slots_open=data.get("slots_open", 1),
            skills_needed=data.get("skills_needed", []),
            estimated_days=data.get("estimated_days"),
            proof_required=data.get("proof_required", False),
            ngo_id=ngo_id,
            created_at=datetime.utcnow().isoformat(),
        )
        if ngo_id:
            await session.run(
                """
                MATCH (p:Problem {id: $pid}), (n:NGO {id: $nid})
                MERGE (p)-[:OWNED_BY]->(n)
                """,
                pid=problem_id, nid=ngo_id,
            )


async def _stage2_llm_extract(problem_id: str, description: str) -> dict:
    await _set_status(problem_id, "processing")
    prompt = f"""Extract structured information from this problem description.
Return ONLY valid JSON with these fields:
- skills_needed: list of skills (e.g. ["First Aid", "Teaching"])
- category: one of {CATEGORIES}
- urgency: one of [low, medium, high, critical]
- affects: brief description of affected population

Description: {description}

JSON:"""

    result = {"skills_needed": [], "category": "Other", "urgency": "medium", "affects": ""}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.ollama_base_url}/api/generate",
                json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
            )
            if resp.status_code == 200:
                text = resp.json().get("response", "")
                start = text.find("{")
                end = text.rfind("}") + 1
                if start >= 0 and end > start:
                    result = json.loads(text[start:end])
    except Exception:
        pass  # LLM unavailable — use defaults

    async with get_session() as session:
        await session.run(
            """
            MATCH (p:Problem {id: $id})
            SET p.category = $category,
                p.urgency = $urgency,
                p.skills_needed = $skills_needed,
                p.status = 'processing'
            """,
            id=problem_id,
            category=result.get("category", "Other"),
            urgency=result.get("urgency", "medium"),
            skills_needed=result.get("skills_needed", []),
        )
        for skill_name in result.get("skills_needed", []):
            await session.run(
                """
                MERGE (s:Skill {name: $name})
                ON CREATE SET s.id = $sid, s.category = 'General', s.synonyms = []
                WITH s
                MATCH (p:Problem {id: $pid})
                MERGE (p)-[:REQUIRES_SKILL]->(s)
                """,
                name=skill_name,
                sid=str(uuid.uuid4()),
                pid=problem_id,
            )

    return result


async def _stage3_deduplication(problem_id: str):
    """Find similar problems by category + location proximity."""
    async with get_session() as session:
        result = await session.run(
            """
            MATCH (p:Problem {id: $id})
            MATCH (other:Problem)
            WHERE other.id <> p.id
              AND other.category = p.category
              AND other.status NOT IN ['archived', 'cancelled']
              AND sqrt((other.lat - p.lat)^2 + (other.lng - p.lng)^2) * 111.0 < 2.0
            RETURN other.id AS other_id, other.title AS other_title, other.description AS other_desc,
                   p.title AS my_title, p.description AS my_desc
            LIMIT 10
            """,
            id=problem_id,
        )
        candidates = await result.data()

    for c in candidates:
        similarity = _tfidf_similarity(c["my_desc"], c["other_desc"])
        if similarity > 0.85:
            async with get_session() as session:
                await session.run(
                    """
                    MATCH (p:Problem {id: $id}), (other:Problem {id: $other_id})
                    MERGE (p)-[r:SIMILAR_TO]->(other)
                    SET r.score = $score
                    """,
                    id=problem_id,
                    other_id=c["other_id"],
                    score=similarity,
                )
            if similarity > 0.90:
                await _set_status(problem_id, "flagged_duplicate")
                return


async def _stage4_priority_score(problem_id: str):
    async with get_session() as session:
        result = await session.run(
            "MATCH (p:Problem {id: $id}) RETURN p.urgency AS urgency, p.upvote_count AS upvotes, p.created_at AS created_at",
            id=problem_id,
        )
        record = await result.single()
        if not record:
            return
        urgency = record["urgency"] or "medium"
        upvotes = record["upvotes"] or 0
        created_at_str = record["created_at"]
        try:
            created_at = datetime.fromisoformat(created_at_str)
            days_old = (datetime.utcnow() - created_at).days
        except Exception:
            days_old = 0

        score = (URGENCY_WEIGHTS.get(urgency, 2) * 3) + (upvotes * 0.5) + (days_old * 0.2)
        await session.run(
            "MATCH (p:Problem {id: $id}) SET p.priority_score = $score, p.status = 'verified'",
            id=problem_id,
            score=round(score, 2),
        )


async def _set_status(problem_id: str, status: str):
    async with get_session() as session:
        await session.run(
            "MATCH (p:Problem {id: $id}) SET p.status = $status",
            id=problem_id,
            status=status,
        )


def _tfidf_similarity(text1: str, text2: str) -> float:
    """Simplified TF-IDF cosine similarity."""
    def tokenize(t):
        return set(t.lower().split())

    t1, t2 = tokenize(text1), tokenize(text2)
    if not t1 or not t2:
        return 0.0
    intersection = t1 & t2
    return len(intersection) / math.sqrt(len(t1) * len(t2))
