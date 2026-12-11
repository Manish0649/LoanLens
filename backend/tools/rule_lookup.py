
from backend.database.connection import SessionLocal
from backend.database.models import LendingRule


def get_active_lending_rule(rule_code: str) -> dict:
    """
    Fetch one active lending rule from PostgreSQL.
    """

    if not rule_code or not rule_code.strip():
        raise ValueError("Rule code cannot be empty.")

    db = SessionLocal()

    try:
        rule = (
            db.query(LendingRule)
            .filter(
                LendingRule.rule_code == rule_code,
                LendingRule.is_active.is_(True)
            )
            .first()
        )

        if rule is None:
            raise LookupError(
                f"No active lending rule found for: {rule_code}"
            )

        return {
            "rule_code": rule.rule_code,
            "annual_interest_rate": rule.annual_interest_rate,
            "max_oti_ratio": rule.max_oti_ratio,
            "min_age": rule.min_age,
            "max_age": rule.max_age,
        }

    finally:
        db.close()


# Expose the database lookup as a typed LangChain tool for the Eligibility
# workflow. The service still validates the returned rule before calculating.
import json
from langchain_core.tools import tool


@tool("lending_rule_lookup")
def lending_rule_lookup_tool(rule_code: str) -> str:
    """Fetch the active personal-loan lending rule from PostgreSQL.

    Returns the annual interest rate, maximum OTI percentage, minimum age,
    maximum age and rule code for the requested active rule. Raises an error
    when the rule is missing or inactive.
    """
    rule = get_active_lending_rule(rule_code)
    return json.dumps(rule, default=str)
