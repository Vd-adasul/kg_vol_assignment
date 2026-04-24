from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database.postgres import init_db
from app.database.neo4j_db import init_neo4j, close_driver
from app.routers import (
    auth_router, volunteers_router, ngos_router, problems_router,
    matching_router, donations_router, router_disbursements,
    notifications_router, admin_router, leaderboard_router, attendance_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await init_neo4j()
    yield
    await close_driver()


app = FastAPI(
    title="VolDoner API",
    version="1.0.0",
    description="Volunteer-NGO-Donor matching platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(volunteers_router)
app.include_router(ngos_router)
app.include_router(problems_router)
app.include_router(matching_router)
app.include_router(donations_router)
app.include_router(router_disbursements)
app.include_router(notifications_router)
app.include_router(admin_router)
app.include_router(leaderboard_router)
app.include_router(attendance_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "VolDoner API"}


@app.get("/")
async def root():
    return {"message": "VolDoner API v1.0.0", "docs": "/docs"}
