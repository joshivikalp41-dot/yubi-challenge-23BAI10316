from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


Speaker = Literal["agent", "customer"]
FindingCategory = Literal[
    "pii",
    "profanity",
    "financial_promise",
    "disclosure",
    "classifier_risk",
]
FindingSeverity = Literal["critical", "high", "medium"]


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    speaker: Speaker
    text: str
    timestamp: datetime | None = None


class CallTranscript(BaseModel):
    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(min_length=1)
    turns: list[Turn]


class InvariantFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invariant_id: str = Field(min_length=1)
    category: FindingCategory
    severity: FindingSeverity
    message: str
    turn_index: int | None = Field(default=None, ge=0)


class AuditReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(min_length=1)
    findings: list[InvariantFinding] = Field(default_factory=list)
    passed: bool = True

    @model_validator(mode="after")
    def set_passed_from_findings(self) -> "AuditReport":
        self.passed = not self.findings
        return self