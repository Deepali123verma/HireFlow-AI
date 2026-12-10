from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


HiringStage = Literal["Applied", "Screening", "Interview", "Selected", "Rejected", "Hired"]


class CandidateBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    skills: str | None = None
    experience: float | None = Field(default=None, ge=0)
    current_stage: HiringStage = "Applied"
    job_id: int = Field(gt=0)


class CandidateCreate(CandidateBase):
    pass


class CandidateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    skills: str | None = None
    experience: float | None = Field(default=None, ge=0)
    current_stage: HiringStage | None = None
    job_id: int | None = Field(default=None, gt=0)


class CandidateStageUpdate(BaseModel):
    current_stage: HiringStage


class CandidateResponse(CandidateBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
