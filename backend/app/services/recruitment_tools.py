from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.job import Job


VALID_STAGES = {"Applied", "Screening", "Interview", "Selected", "Rejected", "Hired"}


def count_jobs(db: Session) -> dict:
    total = db.query(func.count(Job.id)).scalar() or 0
    active = db.query(func.count(Job.id)).filter(func.lower(Job.status) == "open").scalar() or 0
    closed = total - active
    return {
        "total_jobs": total,
        "active_jobs": active,
        "closed_jobs": closed,
        "source": "Jobs table",
    }


def count_candidates(db: Session) -> dict:
    total = db.query(func.count(Candidate.id)).scalar() or 0
    return {"total_candidates": total, "source": "Candidates table"}


def get_hiring_stages(db: Session) -> dict:
    rows = db.query(Candidate.current_stage, func.count(Candidate.id)).group_by(Candidate.current_stage).all()
    grouped = [{"stage": stage, "count": count} for stage, count in rows]
    known = [{"stage": stage, "count": 0} for stage in sorted(VALID_STAGES) if stage not in {row["stage"] for row in grouped}]
    return {
        "stages": sorted(grouped + known, key=lambda item: item["stage"]),
        "source": "Candidates table grouped by current_stage",
    }


def candidates_by_stage(db: Session, stage: str) -> dict:
    stage = stage.strip().title()
    if stage not in VALID_STAGES:
        raise ValueError("Invalid hiring stage")

    rows = db.query(Candidate).filter(Candidate.current_stage == stage).order_by(Candidate.created_at.desc()).all()
    return {
        "stage": stage,
        "count": len(rows),
        "candidates": [_candidate_summary(row) for row in rows],
        "source": f"Candidates table filtered by current_stage = {stage}",
    }


def candidates_by_job(db: Session, job_id: int | None = None, job_title: str | None = None) -> dict:
    query = db.query(Candidate).join(Job, Candidate.job_id == Job.id)

    if job_id is not None:
        if job_id < 1:
            raise ValueError("job_id must be a positive integer")
        query = query.filter(Candidate.job_id == job_id)
        source = f"Candidates and Jobs tables filtered by job_id = {job_id}"
    elif job_title:
        title = job_title.strip()
        if not title:
            raise ValueError("job_title cannot be empty")
        query = query.filter(func.lower(Job.title).contains(title.lower()))
        source = f"Candidates and Jobs tables filtered by job title containing '{title}'"
    else:
        raise ValueError("Provide job_id or job_title")

    rows = query.order_by(Candidate.created_at.desc()).all()
    return {
        "count": len(rows),
        "candidates": [_candidate_summary(row) for row in rows],
        "source": source,
    }


def candidate_details(db: Session, query: str) -> dict:
    search = query.strip().lower()
    if not search:
        raise ValueError("Candidate name or email is required")

    rows = db.query(Candidate).filter(
        func.lower(Candidate.name).contains(search)
        | func.lower(Candidate.email).contains(search)
    ).order_by(Candidate.created_at.desc()).limit(20).all()

    return {
        "count": len(rows),
        "candidates": [_candidate_detail(row) for row in rows],
        "source": f"Candidates table filtered by name or email matching '{query.strip()}'",
    }


def recent_candidates(db: Session, limit: int = 5) -> dict:
    limit = max(1, min(limit, 50))
    rows = db.query(Candidate).order_by(Candidate.created_at.desc()).limit(limit).all()
    return {
        "limit": limit,
        "count": len(rows),
        "candidates": [_candidate_summary(row) for row in rows],
        "source": f"Candidates table ordered by created_at descending (limit {limit})",
    }


def get_all_jobs(db: Session) -> dict:
    rows = db.query(Job).order_by(Job.id).all()
    return {
        "count": len(rows),
        "jobs": [{"id": row.id, "title": row.title, "department": row.department, "description": row.description, "status": row.status, "created_at": row.created_at.isoformat() if row.created_at else None} for row in rows],
        "source": "PostgreSQL - Jobs table",
    }


def get_job_by_id(db: Session, job_id: int) -> dict:
    if job_id < 1:
        raise ValueError("job_id must be a positive integer")
    row = db.query(Job).filter(Job.id == job_id).first()
    if row is None:
        return {"found": False, "job": None, "source": "PostgreSQL - Jobs table"}
    return {"found": True, "job": {"id": row.id, "title": row.title, "department": row.department, "description": row.description, "status": row.status, "created_at": row.created_at.isoformat() if row.created_at else None}, "source": "PostgreSQL - Jobs table"}


def get_all_candidates(db: Session) -> dict:
    rows = db.query(Candidate).order_by(Candidate.id).all()
    return {"count": len(rows), "candidates": [_candidate_summary(row) for row in rows], "source": "PostgreSQL - Candidates table"}


def get_candidate_by_id(db: Session, candidate_id: int) -> dict:
    if candidate_id < 1:
        raise ValueError("candidate_id must be a positive integer")
    row = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if row is None:
        return {"found": False, "candidate": None, "source": "PostgreSQL - Candidates table"}
    return {"found": True, "candidate": _candidate_detail(row), "source": "PostgreSQL - Candidates table"}


def get_candidates_by_stage(db: Session, stage: str) -> dict:
    return candidates_by_stage(db, stage)


def get_candidates_by_job(db: Session, job_id: int) -> dict:
    return candidates_by_job(db, job_id=job_id)


def get_candidate_statistics(db: Session) -> dict:
    total = db.query(func.count(Candidate.id)).scalar() or 0
    rows = db.query(Candidate.current_stage, func.count(Candidate.id)).group_by(Candidate.current_stage).all()
    return {"total_candidates": total, "by_stage": {stage: count for stage, count in rows}, "source": "PostgreSQL - Candidates table"}


def get_job_statistics(db: Session) -> dict:
    return count_jobs(db)


def _candidate_summary(candidate: Candidate) -> dict:
    return {
        "id": candidate.id,
        "name": candidate.name,
        "email": candidate.email,
        "phone": candidate.phone,
        "stage": candidate.current_stage,
        "job_id": candidate.job_id,
        "experience": candidate.experience,
        "skills": candidate.skills,
    }


def _candidate_detail(candidate: Candidate) -> dict:
    return {
        **_candidate_summary(candidate),
        "created_at": candidate.created_at.isoformat() if candidate.created_at else None,
    }
