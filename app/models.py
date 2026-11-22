from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Request(Strict):
    supplier_id: str = Field(pattern=r"^SUP-[0-9]{3}$")


class Evidence(Strict):
    supplier_id: str
    source_id: str
    text: str = Field(max_length=4000)
    overdue_percent: float = Field(ge=0, le=100)
    screening: Literal["clear", "match", "unknown"]


class Narrative(Strict):
    summary: str = Field(min_length=1, max_length=2000)
    citations: list[str] = Field(min_length=1, max_length=5)


class Approval(Strict):
    decision: Literal["approve", "reject"]
    reason: str = Field(min_length=10, max_length=500)
