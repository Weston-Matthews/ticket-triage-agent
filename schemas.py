# schemas.py

from typing import Literal
from pydantic import BaseModel, Field

CategoryId = Literal["billing", "account_access", "integrations", "scheduling", "mobile_app", "data_import", "api", "general"]
UrgencyId = Literal["low", "medium", "high", "critical"]

class Classification(BaseModel):
    category: CategoryId
    category_confidence: float = Field(ge=0, le=1)
    urgency: UrgencyId
    urgency_confidence: float = Field(ge=0, le=1)
    is_bug: bool
    is_bug_confidence: float = Field(ge=0, le=1)
    rationale: str
    
    def __str__(self) -> str:
        return (
            f"Category: {self.category} | Confidence: [{self.category_confidence}]\n"
            f"Urgency: {self.urgency} | Confidence: [{self.urgency_confidence}]\n"
            f"Is a Bug: {self.is_bug} | Confidence: [{self.is_bug_confidence}]\n"
            f"Rationale: {self.rationale}"
        )