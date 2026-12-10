from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, normalize_role
from app.db.session import get_db
from app.models.action import ActionProposal
from app.models.candidate import Candidate
from app.models.job import Job
from app.models.user import User


router = APIRouter(prefix="/actions", tags=["Approved Actions"])

VALID_STAGES = {"Applied", "Screening", "Interview", "Selected", "Rejected", "Hired"}


def require_action_role(user: User, action_type: str) -> None:
    role = normalize_role(user.role)
    if action_type == "update_candidate_stage":
        allowed = {"Admin", "Recruiter", "Hiring Manager"}
    else:
        allowed = {"Admin", "Recruiter"}
    if role not in allowed:
        raise HTTPException(status_code=403, detail="You do not have permission to perform this action")


@router.post("/{action_id}/confirm")
def confirm_action(action_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proposal = db.query(ActionProposal).filter(ActionProposal.id == action_id).first()
    if proposal is None:
        raise HTTPException(status_code=404, detail="Action proposal not found")
    if proposal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="This action proposal belongs to another user")
    if proposal.status != "pending":
        raise HTTPException(status_code=409, detail=f"Action is already {proposal.status}")

    require_action_role(current_user, proposal.action_type)
    payload = proposal.payload or {}

    try:
        if proposal.action_type == "update_candidate_stage":
            candidate_id = int(payload["candidate_id"])
            stage = str(payload["stage"])
            if stage not in VALID_STAGES:
                raise ValueError("Invalid hiring stage")
            candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
            if candidate is None:
                raise HTTPException(status_code=404, detail="Candidate not found")
            if candidate.current_stage == stage:
                raise HTTPException(status_code=409, detail="Candidate is already in this hiring stage")
            candidate.current_stage = stage
            result = {"candidate_id": candidate.id, "current_stage": candidate.current_stage}

        elif proposal.action_type == "update_candidate_details":
            candidate_id = int(payload["candidate_id"])
            candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
            if candidate is None:
                raise HTTPException(status_code=404, detail="Candidate not found")
            updates = payload.get("updates") or {}
            for field in ("name", "email", "phone", "skills", "experience", "job_id", "current_stage"):
                if field in updates:
                    setattr(candidate, field, updates[field])
            result = {"candidate_id": candidate.id, "updated": True}

        elif proposal.action_type == "create_job":
            title = str(payload["title"]).strip()
            if not title:
                raise ValueError("Job title is required")
            if db.query(Job).filter(Job.title == title).first():
                raise HTTPException(status_code=409, detail="A job with this title already exists")
            job = Job(
                title=title,
                department=str(payload["department"]),
                description=payload.get("description"),
                status=str(payload.get("status", "open")),
            )
            db.add(job)
            db.flush()
            result = {"job_id": job.id, "title": job.title}

        elif proposal.action_type == "update_job":
            job_id = int(payload["job_id"])
            job = db.query(Job).filter(Job.id == job_id).first()
            if job is None:
                raise HTTPException(status_code=404, detail="Job not found")
            updates = payload.get("updates") or {}
            for field in ("title", "department", "description", "status"):
                if field in updates:
                    setattr(job, field, updates[field])
            result = {"job_id": job.id, "updated": True}

        elif proposal.action_type == "assign_candidate_to_job":
            candidate_id = int(payload["candidate_id"])
            job_id = int(payload["job_id"])
            candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
            job = db.query(Job).filter(Job.id == job_id).first()
            if candidate is None:
                raise HTTPException(status_code=404, detail="Candidate not found")
            if job is None:
                raise HTTPException(status_code=404, detail="Job not found")
            if candidate.job_id == job_id:
                raise HTTPException(status_code=409, detail="Candidate is already assigned to this job")
            candidate.job_id = job_id
            result = {"candidate_id": candidate.id, "job_id": job.id}

        else:
            raise ValueError("Unknown action type")

        proposal.status = "confirmed"
        db.commit()
        return {"status": "confirmed", "action_id": proposal.id, "result": result}
    except (ValueError, KeyError) as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/{action_id}/reject")
def reject_action(action_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proposal = db.query(ActionProposal).filter(ActionProposal.id == action_id).first()
    if proposal is None:
        raise HTTPException(status_code=404, detail="Action proposal not found")
    if proposal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="This action proposal belongs to another user")
    if proposal.status != "pending":
        raise HTTPException(status_code=409, detail=f"Action is already {proposal.status}")
    proposal.status = "rejected"
    db.commit()
    return {"status": "rejected", "action_id": proposal.id}
