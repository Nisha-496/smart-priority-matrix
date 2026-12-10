"""Shapes of the data the API accepts. Pydantic rejects anything invalid."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Rating = Field(ge=1, le=5)
Impact = Literal["Low", "Medium", "High"]
Priority = Literal["High", "Medium", "Low"]
Quadrant = Literal["do_first", "schedule", "delegate", "defer"]
TaskStatus = Literal["Pending", "In Progress", "Done", "Cancelled"]
RiskStatus = Literal["Open", "Mitigating", "Closed"]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class RegisterIn(Input):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)


class LoginIn(Input):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class PasswordChangeIn(Input):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class DeleteAccountIn(Input):
    password: str = Field(max_length=128)


class Weights(Input):
    importance: int = Field(ge=0, le=100)
    urgency: int = Field(ge=0, le=100)
    impact: int = Field(ge=0, le=100)
    deadline: int = Field(ge=0, le=100)
    blocking: int = Field(ge=0, le=100)

    @model_validator(mode="after")
    def total_is_100(self):
        if sum(self.model_dump().values()) != 100:
            raise ValueError("Weights must add up to 100")
        return self


class ScoringConfig(Input):
    weights: Weights
    important_threshold: int = Field(ge=2, le=5)
    urgent_threshold: int = Field(ge=2, le=5)


class ProjectIn(Input):
    name: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=2000)


class TaskIn(Input):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    importance: int = Rating
    urgency: int = Rating
    business_impact: Impact = "Medium"
    effort_hours: float | None = Field(default=None, gt=0, le=10000)
    due_date: date | None = None
    status: TaskStatus = "Pending"


class OverrideIn(Input):
    """A manual decision. value=None removes the override."""
    field: Literal["priority", "quadrant"]
    value: str | None
    reason: str = Field(min_length=3, max_length=1000)

    @model_validator(mode="after")
    def value_matches_field(self):
        allowed = (
            ("High", "Medium", "Low")
            if self.field == "priority"
            else ("do_first", "schedule", "delegate", "defer")
        )
        if self.value is not None and self.value not in allowed:
            raise ValueError(f"value must be one of {allowed}")
        return self


class DependencyIn(Input):
    predecessor_id: int
    successor_id: int


class RiskIn(Input):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    probability: int = Rating
    impact: int = Rating
    owner: str = Field(default="", max_length=100)
    mitigation: str = Field(default="", max_length=2000)
    status: RiskStatus = "Open"
    task_id: int | None = None


class AIConsentIn(Input):
    # Project text is sent to a language model only when the user says so.
    use_ai: bool = False


class AskIn(AIConsentIn):
    question: str = Field(default="", max_length=1000)


class DecideIn(Input):
    task_id: int
    action: Literal["accepted", "rejected", "edited"]
    final_priority: Priority | None = None
    reason: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def check(self):
        if self.action == "edited" and self.final_priority is None:
            raise ValueError("final_priority is required when editing")
        if self.action != "accepted" and len(self.reason) < 3:
            raise ValueError("Please give a reason when you reject or edit")
        return self
