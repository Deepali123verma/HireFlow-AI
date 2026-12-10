import re
from typing import Literal

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models.candidate import Candidate
from app.models.job import Job
from app.models.user import User
from app.schemas.candidate import CandidateCreate, CandidateResponse, CandidateStageUpdate, CandidateUpdate
from app.schemas.csv_import import CandidateImportRequest, CandidateImportResponse, CSVPreviewResponse
from app.services.csv_service import (
    map_columns,
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_skills,
    parse_experience,
    read_csv_preview,
)

router = APIRouter(prefix="/candidates", tags=["Candidates"])

HiringStageFilter = Literal["Applied", "Screening", "Interview", "Selected", "Rejected", "Hired"]


def get_job_or_404(db: Session, job_id: int) -> Job:
    job = db.query(Job).filter(Job.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
def create_candidate(
    payload: CandidateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Admin", "Recruiter")),
):
    get_job_or_404(db, payload.job_id)
    candidate = Candidate(**payload.model_dump())
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate


@router.post("/upload-csv", response_model=CSVPreviewResponse)
async def upload_candidates_csv(
    job_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Admin", "Recruiter")),
):
    get_job_or_404(db, job_id)

    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded CSV file is empty")

    try:
        dataframe = read_csv_preview(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    dataframe = dataframe.rename(columns=map_columns(dataframe.columns))
    existing_emails = {
        normalize_email(email)
        for (email,) in db.query(Candidate.email).all()
        if email
    }

    seen_emails: set[str] = set()
    rows: list[dict] = []
    cleaned_records: list[dict] = []

    for row_offset, (_, source_row) in enumerate(dataframe.iterrows(), start=2):
        name = normalize_name(source_row.get("name", ""))
        email = normalize_email(source_row.get("email", ""))
        phone = normalize_phone(source_row.get("phone", ""))
        skills = normalize_skills(source_row.get("skills", ""))
        experience = parse_experience(source_row.get("experience", None))

        errors: list[str] = []
        if not name:
            errors.append("Name is required")
        if not email:
            errors.append("Email is required")
        elif not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            errors.append("Email format is invalid")

        raw_experience = source_row.get("experience", None)
        if raw_experience is not None and not pd.isna(raw_experience):
            if parse_experience(raw_experience) is None:
                errors.append("Experience must be zero or a positive number")

        record = {
            "name": name,
            "email": email,
            "phone": phone or None,
            "skills": skills or None,
            "experience": experience,
            "current_stage": "Applied",
            "job_id": job_id,
        }

        if errors:
            status_name = "invalid"
        elif email in seen_emails or email in existing_emails:
            status_name = "duplicate"
            errors.append("Duplicate email address")
        else:
            status_name = "valid"
            seen_emails.add(email)
            cleaned_records.append(record)

        rows.append({"row_number": row_offset, "status": status_name, "record": record, "errors": errors})

    valid_rows = sum(row["status"] == "valid" for row in rows)
    invalid_rows = sum(row["status"] == "invalid" for row in rows)
    duplicate_rows = sum(row["status"] == "duplicate" for row in rows)

    return CSVPreviewResponse(
        total_rows=len(rows),
        valid_rows=valid_rows,
        invalid_rows=invalid_rows,
        duplicate_rows=duplicate_rows,
        cleaned_candidate_records=cleaned_records,
        rows=rows,
    )


@router.post("/import-csv", response_model=CandidateImportResponse)
def import_candidates_csv(payload: CandidateImportRequest, db: Session = Depends(get_db), current_user: User = Depends(require_roles("Admin", "Recruiter"))):
    get_job_or_404(db, payload.job_id)

    existing_emails = {
        normalize_email(email)
        for (email,) in db.query(Candidate.email).all()
        if email
    }
    seen_emails = set(existing_emails)
    imported = 0
    duplicate = 0
    invalid = 0

    for candidate_payload in payload.candidates:
        email = normalize_email(str(candidate_payload.email))
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            invalid += 1
            continue
        if email in seen_emails:
            duplicate += 1
            continue

        candidate = Candidate(
            name=normalize_name(candidate_payload.name),
            email=email,
            phone=normalize_phone(candidate_payload.phone),
            skills=normalize_skills(candidate_payload.skills),
            experience=candidate_payload.experience,
            current_stage=candidate_payload.current_stage,
            job_id=payload.job_id,
        )
        db.add(candidate)
        seen_emails.add(email)
        imported += 1

    db.commit()
    return CandidateImportResponse(
        imported=imported,
        skipped=duplicate + invalid,
        duplicate=duplicate,
        invalid=invalid,
    )


@router.get("", response_model=list[CandidateResponse])
def list_candidates(
    job_id: int | None = None,
    current_stage: HiringStageFilter | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Candidate)
    if job_id is not None:
        query = query.filter(Candidate.job_id == job_id)
    if current_stage is not None:
        query = query.filter(Candidate.current_stage == current_stage)
    return query.order_by(Candidate.id).all()


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate(candidate_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate


@router.put("/{candidate_id}", response_model=CandidateResponse)
def update_candidate(candidate_id: int, payload: CandidateUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_roles("Admin", "Recruiter"))):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    updates = payload.model_dump(exclude_unset=True)
    if "job_id" in updates:
        get_job_or_404(db, updates["job_id"])

    for field, value in updates.items():
        setattr(candidate, field, value)

    db.commit()
    db.refresh(candidate)
    return candidate


@router.patch("/{candidate_id}/stage", response_model=CandidateResponse)
def update_candidate_stage(candidate_id: int, payload: CandidateStageUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_roles("Admin", "Recruiter", "Hiring Manager"))):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    candidate.current_stage = payload.current_stage
    db.commit()
    db.refresh(candidate)
    return candidate


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(candidate_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_roles("Admin", "Recruiter"))):
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    db.delete(candidate)
    db.commit()
