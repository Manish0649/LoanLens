
import pytest
from pydantic import ValidationError

from backend.schemas.eligibility import EligibilityResult


def get_valid_result():
    return {
        "applicant_id": "LN-1001",
        "status": "eligible",
        "monthly_emi": "12200.50",
        "total_monthly_obligations": "24200.50",
        "oti_ratio": "37.23",
        "reasons": ["Applicant meets initial screening criteria"],
        "rule_references": ["RULE-001", "RULE-002"],
    }


def test_valid_eligibility_result():
    result = EligibilityResult(**get_valid_result())
    assert result.status == "eligible"


def test_invalid_status():
    data = get_valid_result()
    data["status"] = "approved"

    with pytest.raises(ValidationError):
        EligibilityResult(**data)


def test_negative_emi():
    data = get_valid_result()
    data["monthly_emi"] = "-1000"

    with pytest.raises(ValidationError):
        EligibilityResult(**data)


def test_oti_above_100_is_allowed():
    data = get_valid_result()
    data["oti_ratio"] = "125.50"

    result = EligibilityResult(**data)
    assert result.oti_ratio == 125.50


def test_unexpected_field():
    data = get_valid_result()
    data["credit_score"] = 750

    with pytest.raises(ValidationError):
        EligibilityResult(**data)
