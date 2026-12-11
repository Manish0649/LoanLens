"""Eligibility: PostgreSQL lending-rule lookup plus EMI and OTI tools."""

from decimal import Decimal
import json

from backend.schemas.applicant import ApplicantProfile
from backend.schemas.eligibility import EligibilityResult
from backend.tools.calculations import (
    emi_calculator_tool,
    obligation_to_income_calculator_tool,
)
from backend.tools.rule_lookup import lending_rule_lookup_tool


def evaluate_eligibility(
    applicant: ApplicantProfile,
    rule_code: str
) -> EligibilityResult:
    """Eligibility: evaluate affordability using PostgreSQL rules and calculator tools."""

    rule = json.loads(lending_rule_lookup_tool.invoke({"rule_code": rule_code}))

    annual_interest_rate = Decimal(str(rule["annual_interest_rate"]))
    max_oti_ratio = Decimal(str(rule["max_oti_ratio"]))

    emi = Decimal(emi_calculator_tool.invoke({
        "principal": str(applicant.requested_loan_amount),
        "annual_interest_rate": str(annual_interest_rate),
        "tenure_months": applicant.requested_tenure_months,
    }))

    total_obligations = (
        applicant.existing_monthly_obligations + emi
    )

    oti = Decimal(obligation_to_income_calculator_tool.invoke({
        "existing_obligations": str(applicant.existing_monthly_obligations),
        "proposed_emi": str(emi),
        "monthly_income": str(applicant.monthly_net_income),
    }))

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
