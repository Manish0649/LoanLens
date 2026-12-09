
from decimal import Decimal, ROUND_HALF_UP, localcontext


def calculate_emi(
    principal: Decimal,
    annual_interest_rate: Decimal,
    tenure_months: int
) -> Decimal:
    """
    Calculate monthly EMI using the reducing balance method.

    annual_interest_rate is expressed as a percentage.
    Example: 12 means 12% per annum.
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
