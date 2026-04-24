import uuid
from datetime import datetime
from sqlalchemy import String, Float, Boolean, DateTime, Enum as SAEnum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.database.postgres import Base
import enum


class DonationStatus(str, enum.Enum):
    held = "held"
    disbursed = "disbursed"
    refunded = "refunded"
    pending = "pending"


class DisbursementStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class Donation(Base):
    __tablename__ = "donations"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    donor_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False)
    problem_id: Mapped[str | None] = mapped_column(String, nullable=True)
    ngo_id: Mapped[str | None] = mapped_column(String, nullable=True)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[DonationStatus] = mapped_column(SAEnum(DonationStatus), default=DonationStatus.held)
    payment_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    frequency: Mapped[str | None] = mapped_column(String, nullable=True)  # monthly, weekly
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class EscrowAccount(Base):
    __tablename__ = "escrow_accounts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    problem_id: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    total_deposited: Mapped[float] = mapped_column(Float, default=0.0)
    total_disbursed: Mapped[float] = mapped_column(Float, default=0.0)
    balance: Mapped[float] = mapped_column(Float, default=0.0)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Disbursement(Base):
    __tablename__ = "disbursements"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    escrow_id: Mapped[str] = mapped_column(String, ForeignKey("escrow_accounts.id"), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    proof_url: Mapped[str | None] = mapped_column(String, nullable=True)
    requested_by: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String, ForeignKey("users.id"), nullable=True)
    status: Mapped[DisbursementStatus] = mapped_column(SAEnum(DisbursementStatus), default=DisbursementStatus.pending)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
