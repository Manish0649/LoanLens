"""Best-effort PII masking for model prompts and application logs."""
from __future__ import annotations
import re

_PATTERNS = [
    (re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.IGNORECASE), "[PAN_MASKED]"),
    (re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b"), "[AADHAAR_MASKED]"),
    (re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{9}(?!\d)"), "[PHONE_MASKED]"),
    (re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE), "[EMAIL_MASKED]"),
    (re.compile(r"\b(?:account|a/c)\s*(?:number|no\.?|#)?\s*[:=-]?\s*\d{8,18}\b", re.IGNORECASE), "[ACCOUNT_MASKED]"),
]


def mask_pii(value: str) -> str:
    """Mask common Indian identity/contact/account identifiers in free text."""
    masked = value
    for pattern, replacement in _PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked



def mask_applicant_pii(value: str, full_name: str | None = None, employer_name: str | None = None) -> str:
    """Mask known applicant/employer names in addition to common identifiers."""
    masked = mask_pii(value)
    for sensitive_value, replacement in (
        (full_name, "[APPLICANT_NAME_MASKED]"),
        (employer_name, "[EMPLOYER_NAME_MASKED]"),
    ):
        if sensitive_value and sensitive_value.strip():
            masked = re.sub(
                re.escape(sensitive_value.strip()),
                replacement,
                masked,
                flags=re.IGNORECASE,
            )
    return masked
