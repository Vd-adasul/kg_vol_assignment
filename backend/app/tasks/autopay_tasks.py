"""Process recurring donations (autopay)."""
import asyncio
import uuid
from datetime import datetime
from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.autopay_tasks.process_autopay")
def process_autopay():
    asyncio.get_event_loop().run_until_complete(_process())


async def _process():
    from app.database.postgres import AsyncSessionLocal
    from app.models.donation import Donation, EscrowAccount, DonationStatus
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Donation).where(Donation.recurring == True, Donation.deleted_at.is_(None))
        )
        recurring = result.scalars().all()

        for original in recurring:
            new_donation = Donation(
                id=str(uuid.uuid4()),
                donor_id=original.donor_id,
                problem_id=original.problem_id,
                ngo_id=original.ngo_id,
                amount=original.amount,
                status=DonationStatus.held,
                payment_ref=f"autopay_{str(uuid.uuid4())[:8]}",
                recurring=False,
                frequency=None,
                created_at=datetime.utcnow(),
            )
            db.add(new_donation)

            if original.problem_id:
                escrow_result = await db.execute(
                    select(EscrowAccount).where(EscrowAccount.problem_id == original.problem_id)
                )
                escrow = escrow_result.scalar_one_or_none()
                if escrow:
                    escrow.total_deposited += original.amount
                    escrow.balance += original.amount

        await db.commit()
