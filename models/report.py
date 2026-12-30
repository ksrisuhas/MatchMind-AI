from typing import Literal

from pydantic import BaseModel, Field, computed_field, field_validator

from models.match import Match


class Insight(BaseModel):
    references: list[str] = Field(min_length=1, max_length=20)
    advice: str = Field(min_length=8, max_length=650)

    @field_validator("advice")
    @classmethod
    def qualitative_only(cls, text):
        if (
            len(text.strip()) < 8
            or any(c.isdigit() for c in text)
            or any(c in text for c in "<>[]\n")
        ):
            raise ValueError(
                "Keep recommendations qualitative, with references in a separate field."
            )
        return text.strip()


class Result(BaseModel):
    agent: str
    status: Literal["success", "failed", "timeout", "skipped", "simulated", "fallback"]
    seconds: float = 0
    insight: Insight | None = None
    note: str = ""


class Report(BaseModel):
    match: Match
    mode: str
    objective: str
    question: str = ""
    facts: dict[str, str]
    results: list[Result]
    plan_note: str

    @computed_field
    @property
    def status(self) -> str:
        if not any(r.insight for r in self.results):
            return "unavailable"
        if any(not r.insight for r in self.results) or "fallback" in self.plan_note.lower():
            return "partial"
        return "complete"
