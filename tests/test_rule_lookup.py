
import pytest
from decimal import Decimal

from backend.database.connection import SessionLocal
from backend.database.models import LendingRule
from backend.tools.rule_lookup import get_active_lending_rule


def insert_rule(rule_code, is_active=True):
    db = SessionLocal()

    try:
        rule = LendingRule(
            rule_code=rule_code,
            annual_interest_rate=Decimal("12.00"),
            max_oti_ratio=Decimal("50.00"),
            min_age=21,
            max_age=60,
            is_active=is_active
        )

        db.add(rule)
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


def test_get_active_lending_rule():
    rule_code = "TEST_ACTIVE_001"
    delete_rule(rule_code)
    insert_rule(rule_code)

    try:
        result = get_active_lending_rule(rule_code)

        assert result["rule_code"] == rule_code
        assert result["annual_interest_rate"] == Decimal("12.00")
        assert result["max_oti_ratio"] == Decimal("50.00")
    finally:
        delete_rule(rule_code)


def test_inactive_rule_is_not_returned():
    rule_code = "TEST_INACTIVE_001"
    delete_rule(rule_code)
    insert_rule(rule_code, is_active=False)

    try:
        with pytest.raises(LookupError):
            get_active_lending_rule(rule_code)
    finally:
        delete_rule(rule_code)


def test_missing_rule_raises_error():
    with pytest.raises(LookupError):
        get_active_lending_rule("RULE_DOES_NOT_EXIST")


def test_empty_rule_code_is_rejected():
    with pytest.raises(ValueError):
        get_active_lending_rule(" ")

