from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, condecimal

class ApplicantProfile(BaseModel):
    """Validated applicant information for personal loan pre-screening"""

    model_config = ConfigDict(extra = "forbid")
    applicant_id: str = Field(min_length = 2, description = "Unique application reference ID")
    full_name: str = Field(min_length = 2, description = "Applicant's full name")
    age: int = Field(ge = 18, le = 100, description = "Applicant's age")
    employment_type: Literal["salaried", "self-employed"]
    employer_name: str | None = Field(default = None, description = "Employer or business name")
    monthly_net_income: Decimal = Field(gt = 0, description = "Applicant's monthly income after deductions")
    existing_monthly_obligations: Decimal = Field(ge = 0, description = "Total monthly EMI and debt obligations")
    requested_loan_amount: Decimal = Field(gt = 0, description = "Loan amount requested by the applicant")
    requested_tenure_months: int = Field(gt = 0, le = 84, description = "Requested repayment period in months")
