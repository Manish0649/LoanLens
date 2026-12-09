from backend.utils.pii import mask_applicant_pii, mask_pii


def test_masks_common_indian_pii():
    text = "Call 9876543210 or email user@example.com. PAN ABCDE1234F."
    masked = mask_pii(text)
    assert "9876543210" not in masked
    assert "user@example.com" not in masked
    assert "ABCDE1234F" not in masked
    assert "[PHONE_MASKED]" in masked
    assert "[EMAIL_MASKED]" in masked
    assert "[PAN_MASKED]" in masked


def test_preserves_non_pii_financial_values():
    text = "Monthly income is 65000 and EMI is 12000."
    assert mask_pii(text) == text



def test_masks_known_applicant_and_employer_names():
    masked = mask_applicant_pii(
        "Rahul Sharma works at ABC Technologies.",
        full_name="Rahul Sharma",
        employer_name="ABC Technologies",
    )
    assert "Rahul Sharma" not in masked
    assert "ABC Technologies" not in masked
