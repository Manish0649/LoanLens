from decimal import Decimal

from backend.config import get_settings
from backend.database.connection import Base, SessionLocal, engine
from backend.database.models import (
    ConversationMessage,
    LendingRule,
    LoanApplicationCase,
    WorkflowRun,
)


def initialize_database() -> None:
    """Create all LoanLens tables and optionally seed a clearly synthetic demo rule."""
    Base.metadata.create_all(bind=engine)
    settings = get_settings()

    if settings.seed_demo_rule:
        db = SessionLocal()
        try:
            existing = db.query(LendingRule).filter(
                LendingRule.rule_code == settings.default_rule_code
            ).first()
            if existing is None:
                db.add(LendingRule(
                    rule_code=settings.default_rule_code,
                    annual_interest_rate=Decimal(str(settings.demo_annual_interest_rate)),
                    max_oti_ratio=Decimal(str(settings.demo_max_oti_ratio)),
                    min_age=settings.demo_min_age,
                    max_age=settings.demo_max_age,
                    is_active=True,
                ))
                db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    print("LoanLens database tables initialized.")


if __name__ == "__main__":
    initialize_database()
