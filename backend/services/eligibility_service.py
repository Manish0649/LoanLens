
from decimal import Decimal

from backend.schemas.applicant import ApplicantProfile
from backend.schemas.eligibility import EligibilityResult
from backend.tools.calculations import calculate_emi, calculate_oti
from backend.tools.rule_lookup import get_active_lending_rule


def evaluate_eligibility(
    applicant: ApplicantProfile,
    rule_code: str
) -> EligibilityResult:
    """Evaluate loan affordability using rules stored in PostgreSQL."""

    rule = get_active_lending_rule(rule_code)

    annual_interest_rate = Decimal(str(rule["annual_interest_rate"]))
    max_oti_ratio = Decimal(str(rule["max_oti_ratio"]))

    emi = calculate_emi(
        principal=applicant.requested_loan_amount,
        annual_interest_rate=annual_interest_rate,
        tenure_months=applicant.requested_tenure_months
    )

    total_obligations = (
        applicant.existing_monthly_obligations + emi
    )

    oti = calculate_oti(
        existing_obligations=applicant.existing_monthly_obligations,
        proposed_emi=emi,
        monthly_income=applicant.monthly_net_income
    )

    reasons = []

    age_valid = rule["min_age"] <= applicant.age <= rule["max_age"]
    oti_valid = oti <= max_oti_ratio

    if not age_valid:
        status = "manual_review"
        reasons.append("Applicant age is outside the configured rule range.")

    elif not oti_valid:
        status = "manual_review"
        reasons.append("OTI exceeds the configured lending limit.")

    else:
        status = "eligible"
        reasons.append("Age and OTI are within the configured rule limits.")

    return EligibilityResult(
        applicant_id=applicant.applicant_id,
        status=status,
        monthly_emi=emi,
        total_monthly_obligations=total_obligations,
        oti_ratio=oti,
        reasons=reasons,
        rule_references=[rule["rule_code"]]
    )
