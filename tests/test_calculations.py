
import pytest
from decimal import Decimal

from backend.tools.calculations import calculate_emi, calculate_oti


def test_emi_with_zero_interest():
    result = calculate_emi(
        Decimal("120000"),
        Decimal("0"),
        12
    )

    assert result == Decimal("10000.00")


def test_emi_with_interest():
    result = calculate_emi(
        Decimal("120000"),
        Decimal("12"),
        12
    )

    assert result == Decimal("10661.85")


def test_oti_calculation():
    result = calculate_oti(
        Decimal("30000"),
        Decimal("10000"),
        Decimal("100000")
    )

    assert result == Decimal("40.00")


def test_oti_can_exceed_100_percent():
    result = calculate_oti(
        Decimal("80000"),
        Decimal("30000"),
        Decimal("100000")
    )

    assert result == Decimal("110.00")


def test_emi_rejects_negative_interest():
    with pytest.raises(ValueError):
        calculate_emi(Decimal("100000"), Decimal("-2"), 12)


def test_emi_rejects_zero_tenure():
    with pytest.raises(ValueError):
        calculate_emi(Decimal("100000"), Decimal("12"), 0)


def test_oti_rejects_zero_income():
    with pytest.raises(ValueError):
        calculate_oti(
            Decimal("10000"),
            Decimal("5000"),
            Decimal("0")
        )


def test_oti_rejects_negative_obligations():
    with pytest.raises(ValueError):
        calculate_oti(
            Decimal("-1000"),
            Decimal("5000"),
            Decimal("50000")
        )


def test_emi_for_loanlens_showcase_example():
    # INR 300,000 at 12% p.a. for 36 months, reducing-balance method.
    result = calculate_emi(
        Decimal("300000"),
        Decimal("12"),
        36,
    )
    assert result == Decimal("9964.29")


def test_emi_langchain_tool_has_expected_result():
    from backend.tools.calculations import emi_calculator_tool

    result = emi_calculator_tool.invoke({
        "principal": "300000",
        "annual_interest_rate": "12",
        "tenure_months": 36,
    })
    assert result == "9964.29"
