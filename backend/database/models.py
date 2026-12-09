from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer,
    JSON, Numeric, String, Text,
)
from sqlalchemy.orm import relationship

from backend.database.connection import Base


class LendingRule(Base):
    __tablename__ = "lending_rules"
    __table_args__ = (
        CheckConstraint("annual_interest_rate >= 0", name="check_interest_rate"),
        CheckConstraint("max_oti_ratio > 0", name="check_max_oti"),
        CheckConstraint("min_age >= 18 AND max_age <= 100 AND min_age <= max_age", name="check_age_range"),
    )

    rule_id = Column(Integer, primary_key=True, index=True)
    rule_code = Column(String(50), unique=True, nullable=False)
    annual_interest_rate = Column(Numeric(5, 2), nullable=False)
    max_oti_ratio = Column(Numeric(5, 2), nullable=False)
    min_age = Column(Integer, nullable=False)
    max_age = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class LoanApplicationCase(Base):
    __tablename__ = "loan_application_cases"
    case_id = Column(String(80), primary_key=True)
    applicant_id = Column(String(80), nullable=False, index=True)
    status = Column(String(40), nullable=False, default="received")
    state_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    messages = relationship("ConversationMessage", back_populates="case", cascade="all, delete-orphan")


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"
    message_id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(80), ForeignKey("loan_application_cases.case_id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    case = relationship("LoanApplicationCase", back_populates="messages")


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"
    run_id = Column(String(80), primary_key=True)
    case_id = Column(String(80), ForeignKey("loan_application_cases.case_id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(40), nullable=False)
    model_name = Column(String(120), nullable=False)
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    estimated_cost_usd = Column(Numeric(12, 8), nullable=True)
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime(timezone=True))
