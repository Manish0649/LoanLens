"""Statement Analysis: Pandas-based bank-statement metrics and quality checks."""

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pandas as pd

from backend.schemas.statement import (
    StatementMetrics,
    MonthlyStatementSummary,
)


REQUIRED_COLUMNS = {
    "transaction_id",
    "date",
    "description",
    "transaction_type",
    "amount",
    "balance",
    "status",
}


def to_decimal(value) -> Decimal:
    """Convert a numeric value to a two-decimal Decimal."""
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def analyze_bank_statement(
    file_path: str | Path,
    applicant_id: str,
) -> StatementMetrics:
    """
    Analyze a standardized bank statement CSV.

    Calculates monthly inflows, observed balances, salary
    regularity, and bounced payment count.
    """

    if not applicant_id or len(applicant_id.strip()) < 2:
        raise ValueError("A valid applicant ID is required.")

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Bank statement file not found: {file_path}"
        )

    df = pd.read_csv(file_path)

    # Validate required columns.
    missing_columns = REQUIRED_COLUMNS - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    if df.empty:
        raise ValueError("Bank statement contains no transactions.")

    # Validate missing values.
    if df[list(REQUIRED_COLUMNS)].isnull().any().any():
        raise ValueError(
            "Bank statement contains missing required values."
        )

    # Validate transaction IDs.
    if df["transaction_id"].duplicated().any():
        raise ValueError("Duplicate transaction IDs found.")

    # Normalize and validate transaction types and statuses.
    df["transaction_type"] = (
        df["transaction_type"].astype(str).str.strip().str.upper()
    )
    df["status"] = df["status"].astype(str).str.strip().str.upper()
    df["description"] = df["description"].astype(str).str.strip()

    if not df["transaction_type"].isin(["CREDIT", "DEBIT"]).all():
        raise ValueError("Invalid transaction type found.")

    if not df["status"].isin(["SUCCESS", "BOUNCED"]).all():
        raise ValueError("Invalid transaction status found.")

    # Validate dates and numeric fields.
    df["date"] = pd.to_datetime(
        df["date"],
        format="%Y-%m-%d",
        errors="raise",
    )

    df["amount"] = pd.to_numeric(df["amount"], errors="raise")
    df["balance"] = pd.to_numeric(df["balance"], errors="raise")

    if (df["amount"] < 0).any():
        raise ValueError("Transaction amounts cannot be negative.")

    df = df.sort_values("date").copy()

    # A successful credit contributes to monthly inflow.
    successful_credits = df[
        (df["transaction_type"] == "CREDIT")
        & (df["status"] == "SUCCESS")
    ]

    # Identify salary transactions using their descriptions.
    salary_transactions = successful_credits[
        successful_credits["description"].str.contains(
            "salary",
            case=False,
            na=False,
        )
    ]

    # Group transactions by calendar month.
    df["month"] = df["date"].dt.to_period("M").astype(str)

    successful_credits = successful_credits.copy()
    successful_credits["month"] = (
        successful_credits["date"].dt.to_period("M").astype(str)
    )

    salary_transactions = salary_transactions.copy()
    salary_transactions["month"] = (
        salary_transactions["date"].dt.to_period("M").astype(str)
    )

    monthly_summaries = []

    for month, monthly_data in df.groupby("month", sort=True):
        monthly_inflow = successful_credits.loc[
            successful_credits["month"] == month,
            "amount",
        ].sum()

        monthly_balance = monthly_data["balance"].mean()

        salary_credited = (
            month in set(salary_transactions["month"])
        )

        monthly_summaries.append(
            MonthlyStatementSummary(
                month=month,
                total_inflow=to_decimal(monthly_inflow),
                average_balance=to_decimal(monthly_balance),
                salary_credited=salary_credited,
            )
        )

    months_analysed = len(monthly_summaries)

    average_monthly_inflow = (
        sum(
            (item.total_inflow for item in monthly_summaries),
            Decimal("0"),
        )
        / Decimal(months_analysed)
    )

    average_monthly_balance = (
        sum(
            (item.average_balance for item in monthly_summaries),
            Decimal("0"),
        )
        / Decimal(months_analysed)
    )

    salary_credit_count = sum(
        1 for item in monthly_summaries if item.salary_credited
    )

    bounced_payment_count = int(
        (df["status"] == "BOUNCED").sum()
    )

    salary_regular = salary_credit_count == months_analysed

    observations = [
        f"Analyzed {months_analysed} calendar month(s).",
        f"Salary was credited in {salary_credit_count} month(s).",
        f"Found {bounced_payment_count} bounced transaction(s).",
        (
            "Average balance is based on recorded transaction balances, "
            "not daily account balances."
        ),
        (
            "Salary detection currently uses the transaction description "
            "and may need bank-specific configuration."
        ),
    ]

    if not salary_regular:
        observations.append(
            "Salary was not detected in every analyzed month."
        )

    if bounced_payment_count > 0:
        observations.append(
            "Bounced transactions were found and may require manual review."
        )

    return StatementMetrics(
        applicant_id=applicant_id,
        months_analysed=months_analysed,
        total_transactions=len(df),
        average_monthly_inflow=to_decimal(average_monthly_inflow),
        average_monthly_balance=to_decimal(average_monthly_balance),
        salary_credit_count=salary_credit_count,
        bounced_payment_count=bounced_payment_count,
        salary_regular=salary_regular,
        monthly_summaries=monthly_summaries,
        observations=observations,
    )
