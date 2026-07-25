import json
import os
from datetime import datetime, timezone
from typing import Any, AsyncGenerator

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from workyy_master_orchestrator import FounderInput, JarvisOrchestrator
from startup_backend_auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from startup_backend_db import get_db, init_db
from startup_backend_models import (
    AgentRecord,
    ExecutionEvent,
    OutputRecord,
    ReviewRecord,
    Run,
    Startup,
    TaskRecord,
    User,
)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)


class StartupCreateRequest(FounderInput):
    pass


class RetryTaskRequest(BaseModel):
    task_id: str


app = FastAPI(
    title="FounderOS Startup Backend",
    version="1.0.0",
    description="Startup-grade backend for persistent AI orchestration runs with auth, storage, review, and streaming.",
)

frontend_origin = os.getenv("FRONTEND_ORIGIN", "*")
allowed_origins = [frontend_origin] if frontend_origin != "*" else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = JarvisOrchestrator()


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
async def root() -> dict[str, Any]:
    return {
        "service": "FounderOS Startup Backend",
        "status": "online",
        "provider": "demo" if orchestrator.demo_mode else "gemini",
        "docs": "/docs",
    }


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "ok": True,
        "provider": "demo" if orchestrator.demo_mode else "gemini",
        "model": orchestrator.model_name,
    }


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def dumps(data: Any) -> str:
    return json.dumps(data)


def loads(data: str | None, fallback: Any) -> Any:
    if not data:
        return fallback
    try:
        return json.loads(data)
    except json.JSONDecodeError:
        return fallback


def make_scoped_id(run_id: str, raw_id: str | None) -> str | None:
    if raw_id is None:
        return None
    raw = str(raw_id)
    if raw.startswith(f"{run_id}:"):
        return raw
    return f"{run_id}:{raw}"


def to_public_id(scoped_id: str | None) -> str | None:
    if scoped_id is None:
        return None
    value = str(scoped_id)
    if ":" not in value:
        return value
    return value.split(":", 1)[1]


def map_task_id(task_id_map: dict[str, str], run_id: str, raw_task_id: str | None) -> str | None:
    if raw_task_id is None:
        return None
    raw = str(raw_task_id)
    return task_id_map.get(raw, make_scoped_id(run_id, raw))


def get_current_user(
    authorization: str = Header(default=""),
    db: Session = Depends(get_db),
) -> User:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")

    token = authorization.replace("Bearer ", "", 1).strip()

    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    user_id = payload.get("sub")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user


@app.post("/api/v1/auth/register")
async def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(email=payload.email, hashed_password=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)

    return {
        "success": True,
        "data": {"user_id": user.id, "email": user.email, "access_token": token},
        "meta": {"created_at": now_iso()},
    }


@app.post("/api/v1/auth/login")
async def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(user.id)

    return {
        "success": True,
        "data": {"user_id": user.id, "email": user.email, "access_token": token},
        "meta": {"logged_in_at": now_iso()},
    }


@app.post("/api/v1/startups")
async def create_startup(
    payload: StartupCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    startup = Startup(
        user_id=user.id,
        startup_name=payload.startup_name,
        idea=payload.idea,
        target_users=payload.target_users,
        problem=payload.problem,
        business_model=payload.business_model,
        budget=payload.budget,
        timeline=payload.timeline,
        stage=payload.stage,
        differentiation=payload.differentiation,
        constraints_json=dumps(payload.constraints),
        goals_json=dumps(payload.goals),
        preferred_channels_json=dumps(payload.preferred_channels),
    )
    db.add(startup)
    db.commit()
    db.refresh(startup)

    return {
        "success": True,
        "data": {
            "startup_id": startup.id,
            "startup_name": startup.startup_name,
            "stage": startup.stage,
            "created_at": startup.created_at.isoformat(),
        },
        "meta": {"owner": user.email},
    }


@app.get("/api/v1/startups/{startup_id}")
async def get_startup(
    startup_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    startup = (
        db.query(Startup)
        .filter(Startup.id == startup_id, Startup.user_id == user.id)
        .first()
    )
    if not startup:
        raise HTTPException(status_code=404, detail="Startup not found")

    return {
        "success": True,
        "data": {
            "id": startup.id,
            "startup_name": startup.startup_name,
            "idea": startup.idea,
            "target_users": startup.target_users,
            "problem": startup.problem,
            "business_model": startup.business_model,
            "budget": startup.budget,
            "timeline": startup.timeline,
            "stage": startup.stage,
            "differentiation": startup.differentiation,
            "constraints": loads(startup.constraints_json, []),
            "goals": loads(startup.goals_json, []),
            "preferred_channels": loads(startup.preferred_channels_json, []),
        },
        "meta": {"run_count": len(startup.runs)},
    }


def startup_to_founder_input(startup: Startup) -> FounderInput:
    return FounderInput(
        startup_name=startup.startup_name,
        idea=startup.idea,
        target_users=startup.target_users,
        problem=startup.problem,
        business_model=startup.business_model,
        budget=startup.budget,
        timeline=startup.timeline,
        stage=startup.stage,
        differentiation=startup.differentiation,
        constraints=loads(startup.constraints_json, []),
        goals=loads(startup.goals_json, []),
        preferred_channels=loads(startup.preferred_channels_json, []),
    )


def persist_run_result(db: Session, run: Run, result: Any) -> None:
    run.status = "DONE" if result.review.verdict == "APPROVED" else "REVIEW"
    run.current_stage = "FINAL_REVIEW"
    run.final_score = result.review.score
    run.summary = result.review.final_summary
    run.startup_profile_json = dumps(result.startup_profile.model_dump())
    run.blueprint_json = dumps(result.blueprint)
    run.agent_memory_json = dumps(result.agent_memory)
    run.updated_at = datetime.now(timezone.utc)

    agent_id_map: dict[str, str] = {}
    for agent in result.agents:
        raw_agent_id = str(agent.id)
        db_agent_id = make_scoped_id(run.id, raw_agent_id)
        agent_id_map[raw_agent_id] = db_agent_id

        db.add(
            AgentRecord(
                id=db_agent_id,
                run_id=run.id,
                name=agent.name,
                role=agent.role,
                department=agent.department,
                reason_created=agent.reason_created,
                mission=agent.mission,
                tools_json=dumps(agent.tools),
                permissions_json=dumps(agent.permissions),
                output_contract_json=dumps(agent.output_contract),
                status=agent.status,
            )
        )

    task_id_map: dict[str, str] = {}
    for task in result.tasks:
        raw_task_id = str(task.id)
        db_task_id = make_scoped_id(run.id, raw_task_id)
        task_id_map[raw_task_id] = db_task_id

    for task in result.tasks:
        raw_task_id = str(task.id)
        db_task_id = task_id_map[raw_task_id]
        scoped_depends_on = [
            map_task_id(task_id_map, run.id, dep)
            for dep in (task.depends_on or [])
        ]

        db.add(
            TaskRecord(
                id=db_task_id,
                run_id=run.id,
                title=task.title,
                assigned_role=task.assigned_role,
                department=task.department,
                objective=task.objective,
                deliverable=task.deliverable,
                priority=task.priority,
                depends_on_json=dumps(scoped_depends_on),
                status=task.status,
                review_score=task.review_score,
                revision_count=task.revision_count,
            )
        )

    for output in result.outputs:
        db.add(
            OutputRecord(
                run_id=run.id,
                task_id=map_task_id(task_id_map, run.id, output.task_id),
                role=output.role,
                title=output.title,
                summary=output.summary,
                content=output.content,
                confidence=output.confidence,
            )
        )

    for review in result.task_reviews:
        db.add(
            ReviewRecord(
                run_id=run.id,
                task_id=map_task_id(task_id_map, run.id, review.task_id),
                score=review.score,
                verdict=review.verdict,
                strengths_json=dumps(review.strengths),
                weaknesses_json=dumps(review.weaknesses),
                revision_notes_json=dumps(review.revision_notes),
                final_summary=None,
            )
        )

    db.add(
        ReviewRecord(
            run_id=run.id,
            task_id=None,
            score=result.review.score,
            verdict=result.review.verdict,
            strengths_json=dumps(result.review.strengths),
            weaknesses_json=dumps(result.review.weaknesses),
            revision_notes_json=dumps([]),
            final_summary=result.review.final_summary,
        )
    )

    for event in result.execution_trace:
        db.add(
            ExecutionEvent(
                run_id=run.id,
                sequence=event.sequence,
                stage=event.stage,
                status=event.status,
                message=event.message,
                timestamp=datetime.fromisoformat(event.timestamp),
                task_id=map_task_id(task_id_map, run.id, event.task_id),
                role=event.role,
                metadata_json=dumps(event.metadata),
            )
        )

    db.commit()
    db.refresh(run)


@app.post("/api/v1/runs")
async def create_run(
    startup_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    startup = (
        db.query(Startup)
        .filter(Startup.id == startup_id, Startup.user_id == user.id)
        .first()
    )
    if not startup:
        raise HTTPException(status_code=404, detail="Startup not found")

    run = Run(startup_id=startup.id, status="CREATED", current_stage="QUEUED")
    db.add(run)
    db.commit()
    db.refresh(run)

    founder_input = startup_to_founder_input(startup)
    result = await orchestrator.run_full_cycle(founder_input)
    persist_run_result(db, run, result)

    return {
        "success": True,
        "data": {
            "run_id": run.id,
            "startup_id": run.startup_id,
            "status": run.status,
            "current_stage": run.current_stage,
            "final_score": run.final_score,
            "summary": run.summary,
        },
        "meta": {
            "created_at": run.created_at.isoformat(),
            "updated_at": run.updated_at.isoformat(),
        },
    }


@app.get("/api/v1/runs/{run_id}")
async def get_run(
    run_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = (
        db.query(Run)
        .join(Startup)
        .filter(Run.id == run_id, Startup.user_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    return {
        "success": True,
        "data": {
            "id": run.id,
            "startup_id": run.startup_id,
            "status": run.status,
            "current_stage": run.current_stage,
            "final_score": run.final_score,
            "summary": run.summary,
            "startup_profile": loads(run.startup_profile_json, {}),
            "blueprint": loads(run.blueprint_json, {}),
            "agent_memory": loads(run.agent_memory_json, {}),
        },
        "meta": {
            "created_at": run.created_at.isoformat(),
            "updated_at": run.updated_at.isoformat(),
        },
    }


@app.get("/api/v1/runs/{run_id}/agents")
async def get_run_agents(
    run_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = (
        db.query(Run)
        .join(Startup)
        .filter(Run.id == run_id, Startup.user_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    agents = db.query(AgentRecord).filter(AgentRecord.run_id == run.id).all()

    return {
        "success": True,
        "data": [
            {
                "id": to_public_id(agent.id),
                "name": agent.name,
                "role": agent.role,
                "department": agent.department,
                "reason_created": agent.reason_created,
                "mission": agent.mission,
                "tools": loads(agent.tools_json, []),
                "permissions": loads(agent.permissions_json, []),
                "output_contract": loads(agent.output_contract_json, []),
                "status": agent.status,
            }
            for agent in agents
        ],
        "meta": {"count": len(agents)},
    }


@app.get("/api/v1/runs/{run_id}/tasks")
async def get_run_tasks(
    run_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = (
        db.query(Run)
        .join(Startup)
        .filter(Run.id == run_id, Startup.user_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    tasks = db.query(TaskRecord).filter(TaskRecord.run_id == run.id).all()

    return {
        "success": True,
        "data": [
            {
                "id": to_public_id(task.id),
                "title": task.title,
                "assigned_role": task.assigned_role,
                "department": task.department,
                "objective": task.objective,
                "deliverable": task.deliverable,
                "priority": task.priority,
                "depends_on": [to_public_id(dep) for dep in loads(task.depends_on_json, [])],
                "status": task.status,
                "review_score": task.review_score,
                "revision_count": task.revision_count,
            }
            for task in tasks
        ],
        "meta": {"count": len(tasks)},
    }


@app.get("/api/v1/runs/{run_id}/reviews")
async def get_run_reviews(
    run_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = (
        db.query(Run)
        .join(Startup)
        .filter(Run.id == run_id, Startup.user_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    reviews = db.query(ReviewRecord).filter(ReviewRecord.run_id == run.id).all()

    return {
        "success": True,
        "data": [
            {
                "id": review.id,
                "task_id": to_public_id(review.task_id),
                "score": review.score,
                "verdict": review.verdict,
                "strengths": loads(review.strengths_json, []),
                "weaknesses": loads(review.weaknesses_json, []),
                "revision_notes": loads(review.revision_notes_json, []),
                "final_summary": review.final_summary,
            }
            for review in reviews
        ],
        "meta": {"count": len(reviews)},
    }


@app.get("/api/v1/runs/{run_id}/events")
async def get_run_events(
    run_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = (
        db.query(Run)
        .join(Startup)
        .filter(Run.id == run_id, Startup.user_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    events = (
        db.query(ExecutionEvent)
        .filter(ExecutionEvent.run_id == run.id)
        .order_by(ExecutionEvent.sequence.asc())
        .all()
    )

    return {
        "success": True,
        "data": [
            {
                "sequence": event.sequence,
                "stage": event.stage,
                "status": event.status,
                "message": event.message,
                "timestamp": event.timestamp.isoformat(),
                "task_id": to_public_id(event.task_id),
                "role": event.role,
                "metadata": loads(event.metadata_json, {}),
            }
            for event in events
        ],
        "meta": {"count": len(events)},
    }


@app.post("/api/v1/runs/{run_id}/retry-task")
async def retry_task(
    run_id: str,
    payload: RetryTaskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = (
        db.query(Run)
        .join(Startup)
        .filter(Run.id == run_id, Startup.user_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    requested_task_id = payload.task_id.strip()
    scoped_task_id = make_scoped_id(run.id, requested_task_id)

    task = (
        db.query(TaskRecord)
        .filter(
            TaskRecord.run_id == run.id,
            TaskRecord.id.in_([requested_task_id, scoped_task_id]),
        )
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.status = "READY"
    task.revision_count += 1
    run.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "success": True,
        "data": {
            "run_id": run.id,
            "task_id": to_public_id(task.id),
            "status": task.status,
            "revision_count": task.revision_count,
        },
        "meta": {"updated_at": run.updated_at.isoformat()},
    }


@app.get("/api/v1/runs/{run_id}/stream")
async def stream_run(
    run_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    run = (
        db.query(Run)
        .join(Startup)
        .filter(Run.id == run_id, Startup.user_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    async def event_generator() -> AsyncGenerator[str, None]:
        events = (
            db.query(ExecutionEvent)
            .filter(ExecutionEvent.run_id == run.id)
            .order_by(ExecutionEvent.sequence.asc())
            .all()
        )

        for event in events:
            payload = {
                "type": "event",
                "data": {
                    "sequence": event.sequence,
                    "stage": event.stage,
                    "status": event.status,
                    "message": event.message,
                    "timestamp": event.timestamp.isoformat(),
                    "task_id": to_public_id(event.task_id),
                    "role": event.role,
                    "metadata": loads(event.metadata_json, {}),
                },
            }
            yield f"data: {json.dumps(payload)}\n\n"

        result_payload = {
            "type": "result",
            "data": {
                "run_id": run.id,
                "status": run.status,
                "current_stage": run.current_stage,
                "final_score": run.final_score,
                "summary": run.summary,
                "startup_profile": loads(run.startup_profile_json, {}),
                "blueprint": loads(run.blueprint_json, {}),
                "agent_memory": loads(run.agent_memory_json, {}),
            },
        }
        yield f"data: {json.dumps(result_payload)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "startup_backend_app:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )
