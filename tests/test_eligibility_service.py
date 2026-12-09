
import pytest
from decimal import Decimal

from backend.database.connection import SessionLocal
from backend.database.models import LendingRule
from backend.schemas.applicant import ApplicantProfile
from backend.services.eligibility_service import evaluate_eligibility


def create_applicant(age=28):
    return ApplicantProfile(
        applicant_id="APP001",
        full_name="Test Applicant",
        age=age,
        employment_type="salaried",
        employer_name="ABC Ltd",
        monthly_net_income=Decimal("100000"),
        existing_monthly_obligations=Decimal("20000"),
        requested_loan_amount=Decimal("120000"),
        requested_tenure_months=12
    )


def create_rule(rule_code, max_oti=50, min_age=21, max_age=60):
    db = SessionLocal()
    try:
        db.query(LendingRule).filter(
            LendingRule.rule_code == rule_code
        ).delete()

        db.add(LendingRule(
            rule_code=rule_code,
            annual_interest_rate=Decimal("12.00"),
            max_oti_ratio=Decimal(str(max_oti)),
            min_age=min_age,
            max_age=max_age,
            is_active=True
        ))
        db.commit()
    finally:
        db.close()


def delete_rule(rule_code):
    db = SessionLocal()
    try:
        db.query(LendingRule).filter(
            LendingRule.rule_code == rule_code
        ).delete()
        db.commit()
    finally:
        db.close()


def test_eligibility_using_database_rule():
    code = "TEST_ELIGIBLE_001"
    create_rule(code, max_oti=50)

    try:
        result = evaluate_eligibility(create_applicant(), code)

        assert result.status == "eligible"
        assert result.oti_ratio == Decimal("30.66")
        assert result.rule_references == [code]
    finally:
        delete_rule(code)


def test_oti_exceeding_limit_requires_manual_review():
    code = "TEST_OTI_001"
    create_rule(code, max_oti=25)

    try:
        result = evaluate_eligibility(create_applicant(), code)

        assert result.status == "manual_review"
        assert result.oti_ratio > Decimal("25")
    finally:
        delete_rule(code)


def test_age_outside_rule_range_requires_manual_review():
    code = "TEST_AGE_001"
    create_rule(code, min_age=21, max_age=60)

    try:
        result = evaluate_eligibility(create_applicant(age=19), code)

        assert result.status == "manual_review"
        assert "age" in result.reasons[0].lower()
    finally:
        delete_rule(code)


def test_missing_rule_raises_error():
    with pytest.raises(LookupError):
        evaluate_eligibility(
            create_applicant(),
            "RULE_DOES_NOT_EXIST"
        )
