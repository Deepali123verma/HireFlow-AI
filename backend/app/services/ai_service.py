
import uuid
import logging

from google import genai
from google.genai import types
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import normalize_role
from app.models.action import ActionProposal
from app.models.candidate import Candidate
from app.models.document import Document, DocumentChunk
from app.models.job import Job
from app.models.user import User
from app.services import recruitment_tools


logger = logging.getLogger(__name__)


SYSTEM_INSTRUCTION = (
    "You are HireFlow AI, a professional recruitment management assistant. "
    "Help recruiters understand recruitment workflows, job descriptions, candidate "
    "communication, interviews, hiring stages, and process best practices. "
    "Use only predefined read-only recruitment tools for database questions. "
    "Never generate or execute arbitrary SQL and never invent candidate, job, or policy data. "
    "Never execute database changes directly. All modifications must be proposed "
    "for explicit user approval."
)


class GeminiConfigurationError(RuntimeError):
    pass


class GeminiServiceError(RuntimeError):
    pass


class DatabaseUnavailableError(RuntimeError):
    pass


def execute_recruitment_tool(
    db: Session | None,
    current_user: User,
    name: str,
    arguments: dict,
) -> dict:

    if db is None:
        raise DatabaseUnavailableError("PostgreSQL is not configured")

    role = normalize_role(current_user.role)

    # Read-only recruitment tools
    if name == "get_all_jobs":
        return recruitment_tools.get_all_jobs(db)

    if name == "get_job_by_id":
        return recruitment_tools.get_job_by_id(
            db, int(arguments["job_id"])
        )

    if name == "get_all_candidates":
        return recruitment_tools.get_all_candidates(db)

    if name == "get_candidate_by_id":
        return recruitment_tools.get_candidate_by_id(
            db, int(arguments["candidate_id"])
        )

    if name == "get_candidates_by_stage":
        return recruitment_tools.get_candidates_by_stage(
            db, str(arguments["stage"])
        )

    if name == "get_candidates_by_job":
        return recruitment_tools.get_candidates_by_job(
            db, int(arguments["job_id"])
        )

    if name == "get_candidate_statistics":
        return recruitment_tools.get_candidate_statistics(db)

    if name == "get_job_statistics":
        return recruitment_tools.get_job_statistics(db)

    if name == "count_jobs":
        return recruitment_tools.count_jobs(db)

    if name == "count_candidates":
        return recruitment_tools.count_candidates(db)

    # Uploaded document search
    if name == "search_documents":
        query = str(arguments.get("query", "")).strip()

        if len(query) < 2:
            raise ValueError("Document search query is too short")

        return search_documents(db, current_user, query)

    # Permission rules
    write_allowed = role in {"Admin", "Recruiter"}

    stage_allowed = role in {
        "Admin",
        "Recruiter",
        "Hiring Manager",
    }

    # Update candidate stage
    if name == "update_candidate_stage" and stage_allowed:
        candidate_id = int(arguments["candidate_id"])
        stage = str(arguments["stage"])

        candidate = (
            db.query(Candidate)
            .filter(Candidate.id == candidate_id)
            .first()
        )

        if candidate is None:
            raise ValueError("Candidate not found")

        if stage not in recruitment_tools.VALID_STAGES:
            raise ValueError("Invalid hiring stage")

        if candidate.current_stage == stage:
            raise ValueError(
                "Candidate is already in this hiring stage"
            )

        proposal = create_action_proposal(
            db,
            current_user,
            "update_candidate_stage",
            {
                "candidate_id": candidate_id,
                "stage": stage,
            },
        )

        return {
            "pending_action": True,
            "action_id": proposal.id,
            "action_type": proposal.action_type,
            "preview": {
                "candidate": candidate.name,
                "candidate_id": candidate_id,
                "from_stage": candidate.current_stage,
                "to_stage": stage,
            },
            "source": "PostgreSQL - Candidates table",
        }

    # Update candidate details
    if name == "update_candidate_details" and write_allowed:
        candidate_id = int(arguments["candidate_id"])

        candidate = (
            db.query(Candidate)
            .filter(Candidate.id == candidate_id)
            .first()
        )

        if candidate is None:
            raise ValueError("Candidate not found")

        updates = {
            key: arguments[key]
            for key in (
                "name",
                "email",
                "phone",
                "skills",
                "experience",
                "job_id",
                "current_stage",
            )
            if key in arguments
        }

        proposal = create_action_proposal(
            db,
            current_user,
            "update_candidate_details",
            {
                "candidate_id": candidate_id,
                "updates": updates,
            },
        )

        return {
            "pending_action": True,
            "action_id": proposal.id,
            "action_type": proposal.action_type,
            "preview": {
                "candidate": candidate.name,
                "candidate_id": candidate_id,
                "changes": updates,
            },
            "source": "PostgreSQL - Candidates table",
        }

    # Create job
    if name == "create_job" and write_allowed:
        title = str(arguments["title"]).strip()

        if not title:
            raise ValueError("Job title is required")

        existing_job = (
            db.query(Job)
            .filter(Job.title == title)
            .first()
        )

        if existing_job:
            raise ValueError(
                "A job with this title already exists"
            )

        proposal = create_action_proposal(
            db,
            current_user,
            "create_job",
            {
                "title": title,
                "department": str(arguments["department"]),
                "description": arguments.get("description"),
                "status": str(arguments.get("status", "open")),
            },
        )

        return {
            "pending_action": True,
            "action_id": proposal.id,
            "action_type": proposal.action_type,
            "preview": proposal.payload,
            "source": "PostgreSQL - Jobs table",
        }

    # Update job
    if name == "update_job" and write_allowed:
        job_id = int(arguments["job_id"])

        job = (
            db.query(Job)
            .filter(Job.id == job_id)
            .first()
        )

        if job is None:
            raise ValueError("Job not found")

        updates = {
            key: arguments[key]
            for key in (
                "title",
                "department",
                "description",
                "status",
            )
            if key in arguments
        }

        proposal = create_action_proposal(
            db,
            current_user,
            "update_job",
            {
                "job_id": job_id,
                "updates": updates,
            },
        )

        return {
            "pending_action": True,
            "action_id": proposal.id,
            "action_type": proposal.action_type,
            "preview": {
                "job_id": job_id,
                "job": job.title,
                "changes": updates,
            },
            "source": "PostgreSQL - Jobs table",
        }

    # Assign candidate to job
    if name == "assign_candidate_to_job" and write_allowed:
        candidate_id = int(arguments["candidate_id"])
        job_id = int(arguments["job_id"])

        candidate = (
            db.query(Candidate)
            .filter(Candidate.id == candidate_id)
            .first()
        )

        job = (
            db.query(Job)
            .filter(Job.id == job_id)
            .first()
        )

        if candidate is None:
            raise ValueError("Candidate not found")

        if job is None:
            raise ValueError("Job not found")

        if candidate.job_id == job_id:
            raise ValueError(
                "Candidate is already assigned to this job"
            )

        proposal = create_action_proposal(
            db,
            current_user,
            "assign_candidate_to_job",
            {
                "candidate_id": candidate_id,
                "job_id": job_id,
            },
        )

        return {
            "pending_action": True,
            "action_id": proposal.id,
            "action_type": proposal.action_type,
            "preview": {
                "candidate": candidate.name,
                "candidate_id": candidate_id,
                "job": job.title,
                "job_id": job_id,
            },
            "source": "PostgreSQL - Candidates and Jobs tables",
        }

    # Reject unauthorized write operations
    write_actions = {
        "update_candidate_stage",
        "update_candidate_details",
        "create_job",
        "update_job",
        "assign_candidate_to_job",
    }

    if name in write_actions:
        raise PermissionError(
            "Your role is not permitted to perform this action"
        )

    raise ValueError("Unknown recruitment tool")


def create_action_proposal(
    db: Session,
    user: User,
    action_type: str,
    payload: dict,
) -> ActionProposal:

    proposal = ActionProposal(
        id=str(uuid.uuid4()),
        user_id=user.id,
        action_type=action_type,
        payload=payload,
        status="pending",
    )

    db.add(proposal)
    db.commit()
    db.refresh(proposal)

    return proposal


def search_documents(
    db: Session,
    user: User,
    query: str,
) -> dict:

    role = normalize_role(user.role)

    rows = (
        db.query(DocumentChunk, Document)
        .join(
            Document,
            DocumentChunk.document_id == Document.id,
        )
    )

    if role not in {"Admin", "Recruiter"}:
        rows = rows.filter(Document.uploader_id == user.id)

    rows = (
        rows.filter(
            func.lower(DocumentChunk.text).contains(
                query.lower().strip()
            )
        )
        .limit(10)
        .all()
    )

    results = []

    for chunk, document in rows:
        excerpt = chunk.text

        if len(excerpt) > 600:
            excerpt = excerpt[:600].rsplit(" ", 1)[0] + "..."

        results.append({
            "document_id": document.id,
            "filename": document.filename,
            "reference": chunk.reference,
            "excerpt": excerpt,
        })

    return {
        "count": len(results),
        "matches": results,
        "source": "Uploaded documents",
    }


def _format_live_answer(results: list[dict]) -> str:

    parts = []

    for result in results:

        if "total_candidates" in result:
            parts.append(
                f"There are {result['total_candidates']} "
                "candidates currently in the database."
            )

        elif "active_jobs" in result and "total_jobs" in result:
            parts.append(
                f"There are {result['total_jobs']} jobs, "
                f"including {result['active_jobs']} active jobs "
                f"and {result['closed_jobs']} closed jobs."
            )

        elif "count" in result and "jobs" in result:
            parts.append(
                f"There are {result['count']} jobs in the database."
            )

        elif "count" in result and "candidates" in result:
            names = ", ".join(
                candidate["name"]
                for candidate in result["candidates"][:10]
            )

            parts.append(
                f"Found {result['count']} candidates."
                + (f" Candidates: {names}." if names else "")
            )

        elif "by_stage" in result:
            summary = ", ".join(
                f"{stage} ({count})"
                for stage, count in result["by_stage"].items()
            )

            parts.append(
                f"Candidate hiring-stage statistics: {summary}."
            )

        elif "stage" in result and "candidates" in result:
            names = ", ".join(
                candidate["name"]
                for candidate in result["candidates"][:10]
            )

            parts.append(
                f"There are {result['count']} candidates "
                f"in the {result['stage']} stage."
                + (f" Candidates: {names}." if names else "")
            )

        elif "candidate" in result:
            if result.get("found"):
                candidate = result["candidate"]

                parts.append(
                    f"Candidate {candidate['name']} has "
                    f"{candidate.get('experience') or 0} years of "
                    f"experience, skills: "
                    f"{candidate.get('skills') or 'not specified'}, "
                    f"and is currently in "
                    f"{candidate.get('stage')} stage."
                )
            else:
                parts.append(
                    "No candidate was found with that ID."
                )

        elif "job" in result:
            if result.get("found"):
                job = result["job"]

                parts.append(
                    f"Job {job['id']} is {job['title']} in "
                    f"{job['department']}; status: {job['status']}."
                )
            else:
                parts.append("No job was found with that ID.")

        else:
            parts.append(
                "The database returned no matching records."
            )

    return " ".join(parts)


def generate_chat_response(
    message: str,
    history: list[dict],
    db: Session | None,
    current_user: User,
) -> dict:

    if not settings.gemini_api_key:
        raise GeminiConfigurationError(
            "GEMINI_API_KEY is not configured"
        )

    try:
        client = genai.Client(
            api_key=settings.gemini_api_key
        )

        contents: list[types.Content] = []

        # Prepare conversation history
        for item in history:
            role = (
                "model"
                if item.get("role") == "model"
                else "user"
            )

            content = item.get("content", "")

            if content:
                contents.append(
                    types.Content(
                        role=role,
                        parts=[types.Part(text=content)],
                    )
                )

        # Add current message
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part(text=message)],
            )
        )

        # Gemini function declarations
        declarations = [
            types.FunctionDeclaration(
                name="get_all_jobs",
                description="Retrieve all recruitment jobs from PostgreSQL.",
                parameters={
                    "type": "object",
                    "properties": {},
                },
            ),
            types.FunctionDeclaration(
                name="get_job_by_id",
                description="Retrieve one recruitment job by ID.",
                parameters={
                    "type": "object",
                    "properties": {
                        "job_id": {"type": "integer"},
                    },
                    "required": ["job_id"],
                },
            ),
            types.FunctionDeclaration(
                name="get_all_candidates",
                description="Retrieve all candidate records from PostgreSQL.",
                parameters={
                    "type": "object",
                    "properties": {},
                },
            ),
            types.FunctionDeclaration(
                name="get_candidate_by_id",
                description="Retrieve one candidate by ID.",
                parameters={
                    "type": "object",
                    "properties": {
                        "candidate_id": {"type": "integer"},
                    },
                    "required": ["candidate_id"],
                },
            ),
            types.FunctionDeclaration(
                name="get_candidates_by_stage",
                description="Retrieve candidates in a hiring stage.",
                parameters={
                    "type": "object",
                    "properties": {
                        "stage": {"type": "string"},
                    },
                    "required": ["stage"],
                },
            ),
            types.FunctionDeclaration(
                name="get_candidates_by_job",
                description="Retrieve candidates assigned to a job.",
                parameters={
                    "type": "object",
                    "properties": {
                        "job_id": {"type": "integer"},
                    },
                    "required": ["job_id"],
                },
            ),
            types.FunctionDeclaration(
                name="get_candidate_statistics",
                description="Retrieve candidate totals grouped by hiring stage.",
                parameters={
                    "type": "object",
                    "properties": {},
                },
            ),
            types.FunctionDeclaration(
                name="get_job_statistics",
                description="Retrieve active and closed job totals.",
                parameters={
                    "type": "object",
                    "properties": {},
                },
            ),
            types.FunctionDeclaration(
                name="count_jobs",
                description="Count recruitment jobs in PostgreSQL.",
                parameters={
                    "type": "object",
                    "properties": {},
                },
            ),
            types.FunctionDeclaration(
                name="count_candidates",
                description="Count candidate records in PostgreSQL.",
                parameters={
                    "type": "object",
                    "properties": {},
                },
            ),
            types.FunctionDeclaration(
                name="search_documents",
                description="Search uploaded recruitment documents and resumes.",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                    },
                    "required": ["query"],
                },
            ),
            types.FunctionDeclaration(
                name="update_candidate_stage",
                description="Propose changing a candidate hiring stage. This never executes without approval.",
                parameters={
                    "type": "object",
                    "properties": {
                        "candidate_id": {"type": "integer"},
                        "stage": {"type": "string"},
                    },
                    "required": ["candidate_id", "stage"],
                },
            ),
            types.FunctionDeclaration(
                name="update_candidate_details",
                description="Propose updating candidate details. This never executes without approval.",
                parameters={
                    "type": "object",
                    "properties": {
                        "candidate_id": {"type": "integer"},
                        "name": {"type": "string"},
                        "email": {"type": "string"},
                        "phone": {"type": "string"},
                        "skills": {"type": "string"},
                        "experience": {"type": "number"},
                        "job_id": {"type": "integer"},
                        "current_stage": {"type": "string"},
                    },
                    "required": ["candidate_id"],
                },
            ),
            types.FunctionDeclaration(
                name="create_job",
                description="Propose creating a job posting. This never executes without approval.",
                parameters={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "department": {"type": "string"},
                        "description": {"type": "string"},
                        "status": {"type": "string"},
                    },
                    "required": ["title", "department"],
                },
            ),
            types.FunctionDeclaration(
                name="update_job",
                description="Propose updating a job posting. This never executes without approval.",
                parameters={
                    "type": "object",
                    "properties": {
                        "job_id": {"type": "integer"},
                        "title": {"type": "string"},
                        "department": {"type": "string"},
                        "description": {"type": "string"},
                        "status": {"type": "string"},
                    },
                    "required": ["job_id"],
                },
            ),
            types.FunctionDeclaration(
                name="assign_candidate_to_job",
                description="Propose assigning a candidate to a job. This never executes without approval.",
                parameters={
                    "type": "object",
                    "properties": {
                        "candidate_id": {"type": "integer"},
                        "job_id": {"type": "integer"},
                    },
                    "required": ["candidate_id", "job_id"],
                },
            ),
        ]

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=[
                types.Tool(
                    function_declarations=declarations
                )
            ],
        )

        result = client.models.generate_content(
            model=settings.gemini_model,
            contents=contents,
            config=config,
        )

        function_calls = (
            getattr(result, "function_calls", None) or []
        )

        tool_results: list[dict] = []

        # Execute requested recruitment tools
        for function_call in function_calls[:3]:
            name = function_call.name
            arguments = dict(function_call.args or {})

            try:
                tool_results.append(
                    execute_recruitment_tool(
                        db,
                        current_user,
                        name,
                        arguments,
                    )
                )

            except (PermissionError, ValueError) as exc:
                return {
                    "answer": str(exc),
                    "sources": [],
                    "data": None,
                    "document_sources": [],
                    "pending_action": None,
                }

        # Process pending approval actions
        if tool_results:
            pending = next(
                (
                    item for item in tool_results
                    if item.get("pending_action")
                ),
                None,
            )

            if pending:
                return {
                    "answer": (
                        "I prepared this change for approval. "
                        "Confirm or reject it below; "
                        "no database change has been made."
                    ),
                    "sources": [
                        pending.get("source", "PostgreSQL")
                    ],
                    "data": pending,
                    "document_sources": [],
                    "pending_action": pending,
                }

            # Process document search results
            document_results = [
                item
                for item in tool_results
                if item.get("source") == "Uploaded documents"
            ]

            if document_results:
                document_sources = []

                for item in document_results:
                    for match in item.get("matches", []):
                        document_sources.append({
                            "filename": match["filename"],
                            "reference": match["reference"],
                        })

                if not document_sources:
                    return {
                        "answer": (
                            "No reliable document source was found "
                            "for this question."
                        ),
                        "sources": [],
                        "data": None,
                        "document_sources": [],
                        "pending_action": None,
                    }

                answer = " ".join(
                    match["excerpt"]
                    for item in document_results
                    for match in item.get("matches", [])[:3]
                )

                return {
                    "answer": answer,
                    "sources": ["Uploaded documents"],
                    "data": document_results,
                    "document_sources": document_sources,
                    "pending_action": None,
                }

            # Process live recruitment data
            answer = _format_live_answer(tool_results)

            sources = list(dict.fromkeys(
                item["source"]
                for item in tool_results
                if item.get("source")
                and item["source"] != "Uploaded documents"
            ))

            return {
                "answer": answer,
                "sources": sources,
                "data": (
                    tool_results[0]
                    if len(tool_results) == 1
                    else tool_results
                ),
                "document_sources": [],
                "pending_action": None,
            }

        # Normal conversational response
        response_text = (result.text or "").strip()

        if not response_text:
            raise GeminiServiceError(
                "Gemini returned an empty response"
            )

        return {
            "answer": response_text,
            "sources": [],
            "data": None,
            "document_sources": [],
            "pending_action": None,
        }

    except DatabaseUnavailableError:
        raise

    except (
        GeminiConfigurationError,
        GeminiServiceError,
    ):
        raise

    except Exception as exc:
        logger.exception(
            "Gemini request failed: %s: %s",
            type(exc).__name__,
            exc,
        )

        raise GeminiServiceError(
            "Gemini request failed"
        ) from exc
