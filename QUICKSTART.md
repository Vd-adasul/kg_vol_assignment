# VolDoner - Quick Start

## One-Command Start

```bash
cd "final project"
docker compose up --build
```

Services come up on:
- Frontend: http://localhost:3000
- Backend API + Swagger: http://localhost:8000/docs
- Neo4j Browser: http://localhost:7474
- MinIO Console: http://localhost:9001

---

## Seed Test Data (first time)

After `docker compose up` finishes:

```bash
docker compose exec backend python -m scripts.seed
```

This creates all test actors, problems, volunteers, donations.

---

## Test Accounts (after seeding)

| Role | Email | Password |
|------|-------|----------|
| Super Admin | admin@voldoner.com | Admin@1234! |
| NGO (Sewa) | contact@sewa.org | NGO@1234 |
| NGO (Pragati) | info@pragati.org | NGO@1234 |
| Vol (Affiliated) | rahul@vol.com | Test@1234 |
| Vol (Independent) | kavya@vol.com | Test@1234 |
| Donor | ananya@donor.com | Test@1234 |

---

## Architecture

```
Neo4j (graph)         PostgreSQL (transactions)
- Volunteer nodes     - users table
- Problem nodes       - donations table
- NGO nodes           - escrow_accounts table
- Skill nodes         - disbursements table
- Relationships       - notifications table
  ASSIGNED_TO         - audit_logs table
  REQUIRES_SKILL      - leaderboard_snapshots
  MEMBER_OF
  FUNDED
```

## Key Flows

1. **Problem ingestion**: POST /problems/ → Ollama LLM extracts skills/category → dedup → priority score → matching
2. **Volunteer matching**: Cypher query (40% skill, 25% proximity, 20% reliability, 15% priority)
3. **Independent volunteer**: Register without NGO → browse problems → self-apply → NGO approves
4. **Escrow**: Donor pays → held in escrow → NGO requests disbursement → Admin approves
5. **Leaderboard**: Celery beat every Monday 00:00 UTC

## Actor Dashboards

- `/volunteer` — Independent + affiliated volunteers
- `/ngo` — NGO dashboard (problems, volunteers, applications, create problem)
- `/admin` — Super admin (stats, escalations, NGO approvals, audit log, trends)
- `/donor` — Donor (donate, history, autopay)
- `/field` — Field worker (mark attendance, report problems)
- `/community` — Community member (report, upvote, map view)
- `/college` — College/club (tasks, members, open-to-work toggle)
- `/leaderboard` — Unified leaderboard (volunteers + NGOs)
