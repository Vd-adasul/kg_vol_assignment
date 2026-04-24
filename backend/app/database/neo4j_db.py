from neo4j import AsyncGraphDatabase, AsyncDriver
from app.config import get_settings
from contextlib import asynccontextmanager

settings = get_settings()

_driver: AsyncDriver | None = None


def get_driver() -> AsyncDriver:
    global _driver
    if _driver is None:
        _driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
    return _driver


async def close_driver():
    global _driver
    if _driver is not None:
        await _driver.close()
        _driver = None


@asynccontextmanager
async def get_session():
    driver = get_driver()
    async with driver.session() as session:
        yield session


async def init_neo4j():
    """Create uniqueness constraints and indexes on first run."""
    constraints = [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (v:Volunteer) REQUIRE v.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (p:Problem) REQUIRE p.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (n:NGO) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (s:Skill) REQUIRE s.name IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (l:Location) REQUIRE l.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Donor) REQUIRE d.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (c:College) REQUIRE c.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (f:FieldWorker) REQUIRE f.id IS UNIQUE",
        "CREATE INDEX IF NOT EXISTS FOR (p:Problem) ON (p.status)",
        "CREATE INDEX IF NOT EXISTS FOR (v:Volunteer) ON (v.reliability_score)",
        "CREATE INDEX IF NOT EXISTS FOR (p:Problem) ON (p.priority_score)",
        "CREATE INDEX IF NOT EXISTS FOR (p:Problem) ON (p.category)",
    ]
    async with get_session() as session:
        for cypher in constraints:
            await session.run(cypher)
