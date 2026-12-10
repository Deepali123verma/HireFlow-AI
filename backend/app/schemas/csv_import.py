from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class CSVPreviewRow(BaseModel):
    row_number: int
    status: Literal["valid", "invalid", "duplicate"]
    record: dict
    errors: list[str]


class CSVPreviewResponse(BaseModel):
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    cleaned_candidate_records: list[dict]
    rows: list[CSVPreviewRow]


class ImportedCandidate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    skills: str | None = None
    experience: float | None = Field(default=None, ge=0)
    current_stage: Literal["Applied", "Screening", "Interview", "Selected", "Rejected", "Hired"] = "Applied"


class CandidateImportRequest(BaseModel):
    job_id: int = Field(gt=0)
    candidates: list[ImportedCandidate]


class CandidateImportResponse(BaseModel):
    imported: int
    skipped: int
    duplicate: int
    invalid: int
