
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class MonthlyStatementSummary(BaseModel):
    """Financial summary for one month."""

    model_config = ConfigDict(extra="forbid")

    month: str = Field(
        description="Month in YYYY-MM format"
    )

    total_inflow: Decimal = Field(ge=0)

    average_balance: Decimal

    salary_credited: bool


class StatementMetrics(BaseModel):
    """Structured output from the Statement Analysis Agent."""

    model_config = ConfigDict(extra="forbid")

    applicant_id: str = Field(min_length=2)

    months_analysed: int = Field(ge=1, le=6)

    total_transactions: int = Field(ge=0)

    average_monthly_inflow: Decimal = Field(ge=0)

    average_monthly_balance: Decimal

    salary_credit_count: int = Field(ge=0, le=6)

    bounced_payment_count: int = Field(ge=0)

    salary_regular: bool

    monthly_summaries: list[MonthlyStatementSummary] = Field(
        default_factory=list
    )

    observations: list[str] = Field(
        default_factory=list,
        description="Important findings from bank statement analysis"
    )
