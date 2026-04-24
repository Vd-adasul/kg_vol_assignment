"""
Seed script for VolDoner.
Run with: python -m scripts.seed
Creates all test data per specification.
"""
import asyncio
import uuid
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database.postgres import AsyncSessionLocal, engine
from app.database.neo4j_db import get_driver, init_neo4j
from app.database.postgres import Base
from app.models.user import User, UserRole
from app.models.donation import Donation, EscrowAccount, DonationStatus
from app.middleware.auth import hash_password


SKILLS = [
    ("First Aid", "Healthcare"), ("Patient Care", "Healthcare"),
    ("Nursing", "Healthcare"), ("Mental Health Support", "Healthcare"),
    ("Teaching", "Education"), ("Tutoring", "Education"),
    ("Curriculum Design", "Education"), ("Special Education", "Education"),
    ("Civil Engineering", "Technical"), ("Plumbing", "Technical"),
    ("Electrical Work", "Technical"), ("Construction", "Technical"),
    ("Web Development", "Digital"), ("Data Entry", "Digital"),
    ("Social Media", "Digital"), ("Graphic Design", "Digital"),
    ("Driving", "Logistics"), ("Supply Chain", "Logistics"),
    ("Warehouse Management", "Logistics"),
    ("Community Outreach", "Social"), ("Counselling", "Social"),
    ("Legal Aid", "Social"), ("Translation", "Social"),
    ("Reforestation", "Environment"), ("Waste Management", "Environment"),
    ("Water Sanitation", "Environment"),
]

LOCATIONS = [
    ("loc_delhi", "New Delhi", 28.6139, 77.2090, "Delhi", "Delhi", "Delhi"),
    ("loc_mumbai", "Mumbai", 19.0760, 72.8777, "Mumbai", "Mumbai", "Maharashtra"),
    ("loc_bangalore", "Bangalore", 12.9716, 77.5946, "Bangalore", "Bangalore", "Karnataka"),
    ("loc_kolkata", "Kolkata", 22.5726, 88.3639, "Kolkata", "Kolkata", "West Bengal"),
    ("loc_chennai", "Chennai", 13.0827, 80.2707, "Chennai", "Chennai", "Tamil Nadu"),
    ("loc_hyderabad", "Hyderabad", 17.3850, 78.4867, "Hyderabad", "Hyderabad", "Telangana"),
    ("loc_pune", "Pune", 18.5204, 73.8567, "Pune", "Pune", "Maharashtra"),
    ("loc_jaipur", "Jaipur", 26.9124, 75.7873, "Jaipur", "Jaipur", "Rajasthan"),
]

NGOS = [
    {
        "id": "ngo_sewa", "name": "Sewa Foundation", "reg_no": "NGO/DL/2015/001",
        "region": "Delhi", "lat": 28.6139, "lng": 77.2090,
        "status": "approved", "contact_email": "contact@sewa.org",
    },
    {
        "id": "ngo_pragati", "name": "Pragati Education Trust", "reg_no": "NGO/MH/2018/042",
        "region": "Mumbai", "lat": 19.0760, "lng": 72.8777,
        "status": "approved", "contact_email": "info@pragati.org",
    },
    {
        "id": "ngo_hariyali", "name": "HariyaLi Environment Group", "reg_no": "NGO/KA/2020/015",
        "region": "Bangalore", "lat": 12.9716, "lng": 77.5946,
        "status": "pending", "contact_email": "hello@hariyali.org",
    },
]

PROBLEMS = [
    {
        "id": "prob_flood", "title": "Flood Relief in Yamuna Nagar",
        "description": "Severe flooding has displaced 500 families near Yamuna Nagar. Need volunteers for evacuation support, first aid, and infrastructure assessment. Immediate action required.",
        "category": "Infrastructure", "urgency": "critical",
        "lat": 28.6692, "lng": 77.2567, "slots_open": 5,
        "skills_needed": ["First Aid", "Civil Engineering", "Driving"],
        "ngo_id": "ngo_sewa", "status": "verified", "priority_score": 15.0,
    },
    {
        "id": "prob_school", "title": "Night School for Labour Children",
        "description": "Over 200 children of daily wage workers in Andheri have no access to education. Need qualified teachers and tutors to run evening classes 6-8 PM on weekdays.",
        "category": "Education", "urgency": "high",
        "lat": 19.1197, "lng": 72.8468, "slots_open": 3,
        "skills_needed": ["Teaching", "Tutoring", "Curriculum Design"],
        "ngo_id": "ngo_pragati", "status": "verified", "priority_score": 10.0,
    },
    {
        "id": "prob_health", "title": "Mobile Health Camp - Dharavi",
        "description": "Monthly mobile health camp for 1000+ residents of Dharavi slum. Need nurses, patient care volunteers, and mental health support counsellors for 3-day camp.",
        "category": "Health", "urgency": "high",
        "lat": 19.0440, "lng": 72.8557, "slots_open": 4,
        "skills_needed": ["Nursing", "Patient Care", "Mental Health Support"],
        "ngo_id": "ngo_pragati", "status": "active", "priority_score": 11.0,
    },
    {
        "id": "prob_digital", "title": "Dharavi Digital Literacy Program",
        "description": "Teaching basic computer skills and internet literacy to 100 adults in Dharavi who are being left behind in the digital economy. 2-hour sessions twice a week.",
        "category": "Education", "urgency": "medium",
        "lat": 19.0440, "lng": 72.8557, "slots_open": 2,
        "skills_needed": ["Web Development", "Teaching", "Data Entry"],
        "ngo_id": "ngo_pragati", "status": "verified", "priority_score": 7.0,
    },
    {
        "id": "prob_sanitation", "title": "Slum Sanitation Drive - Whitefield",
        "description": "Large-scale sanitation and waste management drive across 5 slum clusters in Whitefield, Bangalore. Coordination with municipal corporation. 6 volunteers needed for 5-day deployment.",
        "category": "Environment", "urgency": "high",
        "lat": 12.9698, "lng": 77.7499, "slots_open": 6,
        "skills_needed": ["Waste Management", "Water Sanitation", "Community Outreach"],
        "ngo_id": "ngo_sewa", "status": "escalated", "priority_score": 14.0,
    },
]

VOLUNTEERS = [
    {
        "id": "vol_rahul", "name": "Rahul Sharma", "email": "rahul@vol.com",
        "lat": 28.6139, "lng": 77.2090, "radius_km": 30,
        "affiliated_ngo": "ngo_sewa", "reliability_score": 0.92,
        "skills": [("First Aid", True), ("Civil Engineering", True), ("Driving", False)],
        "assignment": ("prob_flood", 0.88, "active"),
    },
    {
        "id": "vol_priya", "name": "Priya Nair", "email": "priya@vol.com",
        "lat": 19.0760, "lng": 72.8777, "radius_km": 25,
        "affiliated_ngo": "ngo_pragati", "reliability_score": 0.95,
        "skills": [("Teaching", True), ("Curriculum Design", True), ("Special Education", False)],
        "assignment": ("prob_school", 0.91, "active"),
    },
    {
        "id": "vol_arjun", "name": "Arjun Mehta", "email": "arjun@vol.com",
        "lat": 19.0540, "lng": 72.8657, "radius_km": 20,
        "affiliated_ngo": "ngo_pragati", "reliability_score": 0.78,
        "skills": [("Web Development", True), ("Teaching", False), ("Data Entry", True)],
        "assignment": ("prob_digital", 0.72, "pending_acceptance"),
    },
    {
        "id": "vol_kavya", "name": "Kavya Reddy", "email": "kavya@vol.com",
        "lat": 28.6200, "lng": 77.2200, "radius_km": 40,
        "affiliated_ngo": None,  # INDEPENDENT
        "reliability_score": 0.80,
        "skills": [("First Aid", False), ("Community Outreach", False)],
        "assignment": ("prob_flood", 0.0, "pending_ngo_approval"),  # self-applied
    },
]

DONORS = [
    {
        "id": "donor_ananya", "name": "Ananya Kapoor", "email": "ananya@donor.com",
        "donations": [
            {"problem_id": "prob_flood", "amount": 5000, "status": "held"},
            {"ngo_id": "ngo_sewa", "amount": 2000, "status": "held"},
        ],
    },
]


async def seed():
    print("=== VolDoner Seed Script ===\n")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await init_neo4j()
    driver = get_driver()

    async with driver.session() as session:
        print("[1/7] Creating Skills...")
        for name, category in SKILLS:
            await session.run(
                """
                MERGE (s:Skill {name: $name})
                ON CREATE SET s.id = $id, s.category = $category, s.synonyms = []
                """,
                name=name, id=str(uuid.uuid4()), category=category,
            )
        print(f"  {len(SKILLS)} skills created")

        print("[2/7] Creating Locations...")
        for loc in LOCATIONS:
            lid, name, lat, lng, region, district, state = loc
            await session.run(
                """
                MERGE (l:Location {id: $id})
                SET l.name = $name, l.lat = $lat, l.lng = $lng,
                    l.region = $region, l.district = $district, l.state = $state
                """,
                id=lid, name=name, lat=lat, lng=lng, region=region, district=district, state=state,
            )
        print(f"  {len(LOCATIONS)} locations created")

        print("[3/7] Creating NGOs...")
        for ngo in NGOS:
            await session.run(
                """
                MERGE (n:NGO {id: $id})
                SET n.name = $name, n.registration_no = $reg_no,
                    n.region = $region, n.lat = $lat, n.lng = $lng,
                    n.status = $status, n.rating = 0.0, n.fund_balance = 0.0,
                    n.contact_email = $contact_email, n.deleted_at = null,
                    n.created_at = $created_at
                """,
                id=ngo["id"], name=ngo["name"], reg_no=ngo["reg_no"],
                region=ngo["region"], lat=ngo["lat"], lng=ngo["lng"],
                status=ngo["status"], contact_email=ngo["contact_email"],
                created_at=datetime.utcnow().isoformat(),
            )
        print(f"  {len(NGOS)} NGOs created (2 approved, 1 pending)")

        print("[4/7] Creating Problems...")
        for p in PROBLEMS:
            await session.run(
                """
                MERGE (prob:Problem {id: $id})
                SET prob.title = $title, prob.description = $description,
                    prob.category = $category, prob.urgency = $urgency,
                    prob.status = $status, prob.lat = $lat, prob.lng = $lng,
                    prob.priority_score = $priority_score, prob.slots_open = $slots_open,
                    prob.upvote_count = 0, prob.skills_needed = $skills_needed,
                    prob.proof_required = false, prob.deleted_at = null,
                    prob.created_at = $created_at
                """,
                id=p["id"], title=p["title"], description=p["description"],
                category=p["category"], urgency=p["urgency"], status=p["status"],
                lat=p["lat"], lng=p["lng"], priority_score=p["priority_score"],
                slots_open=p["slots_open"], skills_needed=p["skills_needed"],
                created_at=(datetime.utcnow() - timedelta(days=2)).isoformat(),
            )
            if p.get("ngo_id"):
                await session.run(
                    "MATCH (prob:Problem {id: $pid}), (n:NGO {id: $nid}) MERGE (prob)-[:OWNED_BY]->(n)",
                    pid=p["id"], nid=p["ngo_id"],
                )
            for skill_name in p["skills_needed"]:
                await session.run(
                    """
                    MERGE (s:Skill {name: $name})
                    ON CREATE SET s.id = $sid, s.category = 'General', s.synonyms = []
                    WITH s MATCH (prob:Problem {id: $pid})
                    MERGE (prob)-[:REQUIRES_SKILL]->(s)
                    """,
                    name=skill_name, sid=str(uuid.uuid4()), pid=p["id"],
                )
        print(f"  {len(PROBLEMS)} problems created (1 escalated, 1 active, 3 verified)")

        print("[5/7] Creating Volunteers...")
        for v in VOLUNTEERS:
            vol_type = "independent" if v["affiliated_ngo"] is None else "affiliated"
            await session.run(
                """
                MERGE (vol:Volunteer {id: $id})
                SET vol.name = $name, vol.email = $email,
                    vol.lat = $lat, vol.lng = $lng,
                    vol.radius_km = $radius_km,
                    vol.affiliated_ngo = $affiliated_ngo,
                    vol.reliability_score = $reliability_score,
                    vol.active_assignments = 1,
                    vol.hours_total = 24, vol.tasks_completed = 3,
                    vol.verified = true, vol.badge = 'Silver',
                    vol.weekly_streak = 2,
                    vol.deleted_at = null,
                    vol.created_at = $created_at
                """,
                id=v["id"], name=v["name"], email=v["email"],
                lat=v["lat"], lng=v["lng"], radius_km=v["radius_km"],
                affiliated_ngo=v["affiliated_ngo"],
                reliability_score=v["reliability_score"],
                created_at=datetime.utcnow().isoformat(),
            )
            for skill_name, verified in v["skills"]:
                await session.run(
                    """
                    MERGE (s:Skill {name: $name})
                    ON CREATE SET s.id = $sid, s.category = 'General', s.synonyms = []
                    WITH s MATCH (vol:Volunteer {id: $vid})
                    MERGE (vol)-[r:HAS_SKILL]->(s)
                    SET r.verified = $verified, r.proof_url = ''
                    """,
                    name=skill_name, sid=str(uuid.uuid4()),
                    vid=v["id"], verified=verified,
                )
            if v["affiliated_ngo"]:
                await session.run(
                    "MATCH (vol:Volunteer {id: $vid}), (n:NGO {id: $nid}) MERGE (vol)-[:MEMBER_OF]->(n)",
                    vid=v["id"], nid=v["affiliated_ngo"],
                )
            pid, score, a_status = v["assignment"]
            await session.run(
                """
                MATCH (vol:Volunteer {id: $vid}), (prob:Problem {id: $pid})
                MERGE (vol)-[a:ASSIGNED_TO {problem_id: $pid}]->(prob)
                SET a.score = $score, a.status = $status,
                    a.assigned_at = $now, a.reason = 'Seeded assignment'
                """,
                vid=v["id"], pid=pid, score=score, status=a_status,
                now=datetime.utcnow().isoformat(),
            )
        print(f"  4 volunteers created (3 affiliated, 1 independent Kavya)")

    print("[6/7] Creating PostgreSQL users & donors...")
    async with AsyncSessionLocal() as db:
        users_to_create = [
            User(id=str(uuid.uuid4()), role=UserRole.super_admin,
                 email="admin@voldoner.com", password_hash=hash_password("Admin@1234!"),
                 is_active=True, created_at=datetime.utcnow()),
            User(id="user_rahul", role=UserRole.ngo_volunteer,
                 email="rahul@vol.com", password_hash=hash_password("Test@1234"),
                 neo4j_node_id="vol_rahul", is_active=True, created_at=datetime.utcnow()),
            User(id="user_priya", role=UserRole.ngo_volunteer,
                 email="priya@vol.com", password_hash=hash_password("Test@1234"),
                 neo4j_node_id="vol_priya", is_active=True, created_at=datetime.utcnow()),
            User(id="user_arjun", role=UserRole.ngo_volunteer,
                 email="arjun@vol.com", password_hash=hash_password("Test@1234"),
                 neo4j_node_id="vol_arjun", is_active=True, created_at=datetime.utcnow()),
            User(id="user_kavya", role=UserRole.independent_volunteer,
                 email="kavya@vol.com", password_hash=hash_password("Test@1234"),
                 neo4j_node_id="vol_kavya", is_active=True, created_at=datetime.utcnow()),
            User(id="user_sewa", role=UserRole.ngo,
                 email="contact@sewa.org", password_hash=hash_password("NGO@1234"),
                 neo4j_node_id="ngo_sewa", is_active=True, created_at=datetime.utcnow()),
            User(id="user_pragati", role=UserRole.ngo,
                 email="info@pragati.org", password_hash=hash_password("NGO@1234"),
                 neo4j_node_id="ngo_pragati", is_active=True, created_at=datetime.utcnow()),
            User(id="user_ananya", role=UserRole.donor,
                 email="ananya@donor.com", password_hash=hash_password("Test@1234"),
                 is_active=True, created_at=datetime.utcnow()),
        ]
        for u in users_to_create:
            db.add(u)

        escrow = EscrowAccount(
            id=str(uuid.uuid4()),
            problem_id="prob_flood",
            total_deposited=5000.0,
            total_disbursed=0.0,
            balance=5000.0,
        )
        db.add(escrow)

        donations = [
            Donation(id=str(uuid.uuid4()), donor_id="user_ananya",
                     problem_id="prob_flood", amount=5000,
                     status=DonationStatus.held, payment_ref="mock_seed_001",
                     recurring=False, created_at=datetime.utcnow()),
            Donation(id=str(uuid.uuid4()), donor_id="user_ananya",
                     ngo_id="ngo_sewa", amount=2000,
                     status=DonationStatus.held, payment_ref="mock_seed_002",
                     recurring=False, created_at=datetime.utcnow()),
        ]
        for d in donations:
            db.add(d)

        await db.commit()
        print("  Admin + 4 volunteers + 2 NGOs + 1 donor + escrow + donations created")

    print("\n[7/7] Creating Donor Neo4j node...")
    async with driver.session() as session:
        await session.run(
            """
            MERGE (d:Donor {id: 'donor_ananya'})
            SET d.name = 'Ananya Kapoor', d.email = 'ananya@donor.com',
                d.total_donated = 7000
            WITH d
            MATCH (p:Problem {id: 'prob_flood'})
            MERGE (d)-[f:FUNDS]->(p)
            SET f.amount = 5000, f.status = 'held', f.created_at = $now
            """,
            now=datetime.utcnow().isoformat(),
        )

    print("\n=== Seed Complete ===")
    print("\nTest accounts:")
    print("  Super Admin : admin@voldoner.com / Admin@1234!")
    print("  NGO (Sewa)  : contact@sewa.org   / NGO@1234")
    print("  NGO (Pragati): info@pragati.org  / NGO@1234")
    print("  Vol (Rahul) : rahul@vol.com      / Test@1234  [affiliated, Sewa]")
    print("  Vol (Priya) : priya@vol.com      / Test@1234  [affiliated, Pragati]")
    print("  Vol (Kavya) : kavya@vol.com      / Test@1234  [INDEPENDENT]")
    print("  Donor       : ananya@donor.com   / Test@1234")
    print("\nNeo4j Browser: http://localhost:7474")
    print("API Docs     : http://localhost:8000/docs")
    print("Frontend     : http://localhost:3000")


if __name__ == "__main__":
    asyncio.run(seed())
