
from decimal import Decimal, ROUND_HALF_UP, localcontext


def calculate_emi(
    principal: Decimal,
    annual_interest_rate: Decimal,
    tenure_months: int
) -> Decimal:
    """
    Calculate the fixed monthly instalment using the reducing-balance method.

    Inputs:
      principal: loan principal in currency units (e.g. INR).
      annual_interest_rate: nominal annual rate as a percentage (12 means 12%).
      tenure_months: repayment term in whole months.

    Convert the annual percentage to a monthly decimal rate:
        r = annual_interest_rate / (12 * 100)

    For r > 0:
        EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)

    For r = 0:
        EMI = P / n

    The returned EMI is rounded to two decimal places using ROUND_HALF_UP.
    This is a reducing-balance EMI, not a flat/simple-interest estimate.
    """

    principal = Decimal(str(principal))
    annual_interest_rate = Decimal(str(annual_interest_rate))

    if principal <= 0:
        raise ValueError("Principal must be greater than zero.")

    if annual_interest_rate < 0:
        raise ValueError("Interest rate cannot be negative.")

    if tenure_months <= 0:
        raise ValueError("Tenure must be greater than zero.")

    with localcontext() as context:
        context.prec = 28

        monthly_rate = annual_interest_rate / Decimal("1200")

        if monthly_rate == 0:
            emi = principal / Decimal(tenure_months)
        else:
            factor = (Decimal("1") + monthly_rate) ** tenure_months

            emi = (
                principal * monthly_rate * factor / (factor - Decimal("1"))
            )

        return emi.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )


def calculate_oti(
    existing_obligations: Decimal,
    proposed_emi: Decimal,
    monthly_income: Decimal
) -> Decimal:
    """
    Calculate obligation-to-income ratio as a percentage.
    """

    existing_obligations = Decimal(str(existing_obligations))
    proposed_emi = Decimal(str(proposed_emi))
    monthly_income = Decimal(str(monthly_income))

    if existing_obligations < 0:
        raise ValueError("Existing obligations cannot be negative.")

    if proposed_emi < 0:
        raise ValueError("Proposed EMI cannot be negative.")

    if monthly_income <= 0:
        raise ValueError("Monthly income must be greater than zero.")

    with localcontext() as context:
        context.prec = 28

        total_obligations = existing_obligations + proposed_emi

        oti = (
            total_obligations / monthly_income * Decimal("100")
        )

        return oti.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )


# LangChain tool wrappers expose deterministic calculators with explicit schemas
# and descriptions. The Eligibility service invokes these tools; the LLM does
# not invent or calculate financial figures.
from langchain_core.tools import tool


@tool("emi_calculator")
def emi_calculator_tool(
    principal: Decimal,
    annual_interest_rate: Decimal,
    tenure_months: int,
) -> str:
    """Calculate the proposed monthly loan EMI in INR.

    Use the reducing-balance method. `annual_interest_rate` is a percentage
    per annum (for example, 12 means 12%), not a decimal fraction. The tool
    converts it to a monthly rate, handles zero-interest loans, validates
    positive principal and tenure, and returns the EMI rounded to 2 decimals.
    """
    return str(
        calculate_emi(
            principal=principal,
            annual_interest_rate=annual_interest_rate,
            tenure_months=tenure_months,
        )
    )


@tool("obligation_to_income_calculator")
def obligation_to_income_calculator_tool(
    existing_obligations: Decimal,
    proposed_emi: Decimal,
    monthly_income: Decimal,
) -> str:
    """Calculate monthly obligation-to-income ratio as a percentage.

    OTI = ((existing monthly obligations + proposed loan EMI) /
    monthly net income) * 100. All monetary inputs must use the same currency
    and monthly period. Returns a percentage rounded to 2 decimals.
    """
    return str(
        calculate_oti(
            existing_obligations=existing_obligations,
            proposed_emi=proposed_emi,
            monthly_income=monthly_income,
        )
    )
