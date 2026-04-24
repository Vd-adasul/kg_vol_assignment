import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.database.postgres import get_db
from app.database.neo4j_db import get_session
from app.models.user import User, UserRole
from app.models.donation import Donation, EscrowAccount, Disbursement, DonationStatus, DisbursementStatus
from app.schemas.donation import DonationCreate, DonationResponse, DisbursementCreate, DisbursementResponse
from app.middleware.auth import get_current_user, require_roles

router = APIRouter(prefix="/donations", tags=["donations"])


@router.post("/", response_model=DonationResponse)
async def create_donation(
    data: DonationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.donor)),
):
    if not data.problem_id and not data.ngo_id:
        raise HTTPException(status_code=400, detail="Specify problem_id or ngo_id")

    payment_ref = f"mock_{str(uuid.uuid4())[:8]}"

    donation = Donation(
        id=str(uuid.uuid4()),
        donor_id=current_user.id,
        problem_id=data.problem_id,
        ngo_id=data.ngo_id,
        amount=data.amount,
        status=DonationStatus.held,
        payment_ref=payment_ref,
        recurring=data.recurring,
        frequency=data.frequency,
        created_at=datetime.utcnow(),
    )
    db.add(donation)

    if data.problem_id:
        result = await db.execute(
            select(EscrowAccount).where(EscrowAccount.problem_id == data.problem_id)
        )
        escrow = result.scalar_one_or_none()
        if not escrow:
            escrow = EscrowAccount(
                id=str(uuid.uuid4()),
                problem_id=data.problem_id,
                total_deposited=0.0,
                total_disbursed=0.0,
                balance=0.0,
            )
            db.add(escrow)
        escrow.total_deposited += data.amount
        escrow.balance += data.amount

    await db.commit()
    await db.refresh(donation)

    return DonationResponse(
        id=donation.id,
        donor_id=donation.donor_id,
        problem_id=donation.problem_id,
        ngo_id=donation.ngo_id,
        amount=donation.amount,
        status=donation.status.value,
        recurring=donation.recurring,
        frequency=donation.frequency,
        created_at=donation.created_at.isoformat(),
    )


@router.get("/donor/{donor_id}")
async def donor_donations(
    donor_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Donation).where(
            Donation.donor_id == donor_id,
            Donation.deleted_at.is_(None)
        ).order_by(Donation.created_at.desc())
    )
    donations = result.scalars().all()
    return [
        DonationResponse(
            id=d.id,
            donor_id=d.donor_id,
            problem_id=d.problem_id,
            ngo_id=d.ngo_id,
            amount=d.amount,
            status=d.status.value,
            recurring=d.recurring,
            frequency=d.frequency,
            created_at=d.created_at.isoformat(),
        )
        for d in donations
    ]


@router.delete("/{donation_id}/autopay")
async def cancel_autopay(
    donation_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await db.execute(
        update(Donation)
        .where(Donation.id == donation_id, Donation.donor_id == current_user.id)
        .values(recurring=False, frequency=None)
    )
    await db.commit()
    return {"message": "Autopay cancelled"}


router_disbursements = APIRouter(prefix="/disbursements", tags=["disbursements"])


@router_disbursements.post("/", response_model=DisbursementResponse)
async def request_disbursement(
    data: DisbursementCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ngo, UserRole.ngo_core_member)),
):
    result = await db.execute(
        select(EscrowAccount).where(EscrowAccount.problem_id == data.problem_id)
    )
    escrow = result.scalar_one_or_none()
    if not escrow:
        raise HTTPException(status_code=404, detail="No escrow for this problem")
    if escrow.balance < data.amount:
        raise HTTPException(status_code=400, detail="Insufficient escrow balance")

    disbursement = Disbursement(
        id=str(uuid.uuid4()),
        escrow_id=escrow.id,
        amount=data.amount,
        proof_url=data.proof_url,
        requested_by=current_user.id,
        status=DisbursementStatus.pending,
        created_at=datetime.utcnow(),
    )
    db.add(disbursement)
    await db.commit()
    await db.refresh(disbursement)

    return DisbursementResponse(
        id=disbursement.id,
        escrow_id=disbursement.escrow_id,
        amount=disbursement.amount,
        proof_url=disbursement.proof_url,
        requested_by=disbursement.requested_by,
        approved_by=disbursement.approved_by,
        status=disbursement.status.value,
        created_at=disbursement.created_at.isoformat(),
    )


@router_disbursements.get("/")
async def list_disbursements(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.super_admin, UserRole.ngo)),
):
    result = await db.execute(
        select(Disbursement).order_by(Disbursement.created_at.desc()).limit(50)
    )
    return result.scalars().all()


@router_disbursements.post("/{disbursement_id}/approve")
async def approve_disbursement(
    disbursement_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.super_admin)),
):
    result = await db.execute(select(Disbursement).where(Disbursement.id == disbursement_id))
    d = result.scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Disbursement not found")

    escrow_result = await db.execute(select(EscrowAccount).where(EscrowAccount.id == d.escrow_id))
    escrow = escrow_result.scalar_one_or_none()
    if escrow:
        escrow.balance -= d.amount
        escrow.total_disbursed += d.amount

    d.status = DisbursementStatus.approved
    d.approved_by = current_user.id
    await db.commit()
    return {"message": "Disbursement approved"}
