
import pytest
from pydantic import ValidationError

from backend.schemas.applicant import ApplicantProfile


def get_valid_applicant():
    return {
        "applicant_id": "LN-1001",
        "full_name": "Rahul Sharma",
        "age": 28,
        "employment_type": "salaried",
        "employer_name": "ABC Technologies",
        "monthly_net_income": "65000",
        "existing_monthly_obligations": "12000",
        "requested_loan_amount": "500000",
        "requested_tenure_months": 48,
    }


def test_valid_applicant():
    applicant = ApplicantProfile(**get_valid_applicant())
    assert applicant.full_name == "Rahul Sharma"


def test_invalid_age():
    data = get_valid_applicant()
    data["age"] = 16

    with pytest.raises(ValidationError):
        ApplicantProfile(**data)


def test_negative_income():
    data = get_valid_applicant()
    data["monthly_net_income"] = "-5000"

    with pytest.raises(ValidationError):
        ApplicantProfile(**data)


def test_invalid_employment_type():
    data = get_valid_applicant()
    data["employment_type"] = "freelancer"

    with pytest.raises(ValidationError):
        ApplicantProfile(**data)


def test_unexpected_field():
    data = get_valid_applicant()
    data["credit_score"] = 750

    with pytest.raises(ValidationError):
        ApplicantProfile(**data)
