from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from startup_backend_db import Base


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def gen_id() -> str:
    return str(uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_id)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=now_utc, nullable=False)

    startups = relationship("Startup", back_populates="user", cascade="all, delete-orphan")


class Startup(Base):
    __tablename__ = "startups"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    startup_name = Column(String, nullable=False)
    idea = Column(Text, nullable=False)
    target_users = Column(Text, nullable=False)
    problem = Column(Text, nullable=False)
    business_model = Column(String, nullable=False, default="")
    budget = Column(String, nullable=False, default="Bootstrapped")
    timeline = Column(String, nullable=False, default="30 days")
    stage = Column(String, nullable=False, default="idea")
    differentiation = Column(Text, nullable=False, default="")
    constraints_json = Column(Text, nullable=False, default="[]")
    goals_json = Column(Text, nullable=False, default="[]")
    preferred_channels_json = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime(timezone=True), default=now_utc, nullable=False)

    user = relationship("User", back_populates="startups")
    runs = relationship("Run", back_populates="startup", cascade="all, delete-orphan")


class Run(Base):
    __tablename__ = "runs"

    id = Column(String, primary_key=True, default=gen_id)
    startup_id = Column(String, ForeignKey("startups.id"), nullable=False, index=True)
    status = Column(String, nullable=False, default="CREATED")
    current_stage = Column(String, nullable=False, default="CREATED")
    final_score = Column(Integer, nullable=True)
    summary = Column(Text, nullable=True)
    startup_profile_json = Column(Text, nullable=False, default="{}")
    blueprint_json = Column(Text, nullable=False, default="{}")
    agent_memory_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=now_utc, nullable=False)

    startup = relationship("Startup", back_populates="runs")
    agents = relationship("AgentRecord", back_populates="run", cascade="all, delete-orphan")
    tasks = relationship("TaskRecord", back_populates="run", cascade="all, delete-orphan")
    outputs = relationship("OutputRecord", back_populates="run", cascade="all, delete-orphan")
    reviews = relationship("ReviewRecord", back_populates="run", cascade="all, delete-orphan")
    events = relationship("ExecutionEvent", back_populates="run", cascade="all, delete-orphan")
    founder_input_snapshot = relationship(
        "FounderInputSnapshot",
        back_populates="run",
        uselist=False,
        cascade="all, delete-orphan",
    )
    master_context_snapshot = relationship(
        "MasterContextSnapshot",
        back_populates="run",
        uselist=False,
        cascade="all, delete-orphan",
    )


class AgentRecord(Base):
    __tablename__ = "agents"

    id = Column(String, primary_key=True)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    department = Column(String, nullable=False)
    reason_created = Column(Text, nullable=False, default="")
    mission = Column(Text, nullable=False)
    tools_json = Column(Text, nullable=False, default="[]")
    permissions_json = Column(Text, nullable=False, default="[]")
    output_contract_json = Column(Text, nullable=False, default="[]")
    status = Column(String, nullable=False, default="READY")

    run = relationship("Run", back_populates="agents")
    input_snapshot = relationship(
        "AgentInputSnapshot",
        back_populates="agent",
        uselist=False,
        cascade="all, delete-orphan",
    )


class TaskRecord(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    assigned_role = Column(String, nullable=False)
    department = Column(String, nullable=False)
    objective = Column(Text, nullable=False)
    deliverable = Column(String, nullable=False)
    priority = Column(String, nullable=False, default="HIGH")
    depends_on_json = Column(Text, nullable=False, default="[]")
    status = Column(String, nullable=False, default="CREATED")
    review_score = Column(Integer, nullable=True)
    revision_count = Column(Integer, nullable=False, default=0)

    run = relationship("Run", back_populates="tasks")
    input_snapshot = relationship(
        "TaskInputSnapshot",
        back_populates="task",
        uselist=False,
        cascade="all, delete-orphan",
    )


class OutputRecord(Base):
    __tablename__ = "outputs"

    id = Column(String, primary_key=True, default=gen_id)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    task_id = Column(String, nullable=False, index=True)
    role = Column(String, nullable=False)
    title = Column(String, nullable=False)
    summary = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False, default=0.0)

    run = relationship("Run", back_populates="outputs")


class ReviewRecord(Base):
    __tablename__ = "reviews"

    id = Column(String, primary_key=True, default=gen_id)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    task_id = Column(String, nullable=True, index=True)
    score = Column(Integer, nullable=False)
    verdict = Column(String, nullable=False)
    strengths_json = Column(Text, nullable=False, default="[]")
    weaknesses_json = Column(Text, nullable=False, default="[]")
    revision_notes_json = Column(Text, nullable=False, default="[]")
    final_summary = Column(Text, nullable=True)

    run = relationship("Run", back_populates="reviews")


class ExecutionEvent(Base):
    __tablename__ = "execution_events"

    id = Column(String, primary_key=True, default=gen_id)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    sequence = Column(Integer, nullable=False)
    stage = Column(String, nullable=False)
    status = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), default=now_utc, nullable=False)
    task_id = Column(String, nullable=True, index=True)
    role = Column(String, nullable=True)
    metadata_json = Column(Text, nullable=False, default="{}")

    run = relationship("Run", back_populates="events")


class FounderInputSnapshot(Base):
    __tablename__ = "founder_input_snapshots"

    id = Column(String, primary_key=True, default=gen_id)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, unique=True, index=True)
    startup_name = Column(String, nullable=False)
    idea = Column(Text, nullable=False)
    target_users = Column(Text, nullable=False)
    problem = Column(Text, nullable=False)
    business_model = Column(String, nullable=False, default="")
    budget = Column(String, nullable=False, default="Bootstrapped")
    timeline = Column(String, nullable=False, default="30 days")
    stage = Column(String, nullable=False, default="idea")
    differentiation = Column(Text, nullable=False, default="")
    constraints_json = Column(Text, nullable=False, default="[]")
    goals_json = Column(Text, nullable=False, default="[]")
    preferred_channels_json = Column(Text, nullable=False, default="[]")
    raw_payload_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), default=now_utc, nullable=False)

    run = relationship("Run", back_populates="founder_input_snapshot")


class MasterContextSnapshot(Base):
    __tablename__ = "master_context_snapshots"

    id = Column(String, primary_key=True, default=gen_id)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, unique=True, index=True)
    startup_summary = Column(Text, nullable=False, default="")
    market_category = Column(String, nullable=False, default="")
    customer_profile = Column(Text, nullable=False, default="")
    priority_stack_json = Column(Text, nullable=False, default="[]")
    risks_json = Column(Text, nullable=False, default="[]")
    assumptions_json = Column(Text, nullable=False, default="[]")
    success_definition = Column(Text, nullable=False, default="")
    context_payload_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), default=now_utc, nullable=False)

    run = relationship("Run", back_populates="master_context_snapshot")


class AgentInputSnapshot(Base):
    __tablename__ = "agent_input_snapshots"

    id = Column(String, primary_key=True, default=gen_id)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False, unique=True, index=True)
    inherited_founder_context_json = Column(Text, nullable=False, default="{}")
    inherited_master_context_json = Column(Text, nullable=False, default="{}")
    agent_specific_instruction_json = Column(Text, nullable=False, default="{}")
    visible_dependencies_json = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime(timezone=True), default=now_utc, nullable=False)

    agent = relationship("AgentRecord", back_populates="input_snapshot")


class TaskInputSnapshot(Base):
    __tablename__ = "task_input_snapshots"

    id = Column(String, primary_key=True, default=gen_id)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False, index=True)
    task_id = Column(String, ForeignKey("tasks.id"), nullable=False, unique=True, index=True)
    founder_context_used_json = Column(Text, nullable=False, default="{}")
    master_context_used_json = Column(Text, nullable=False, default="{}")
    dependency_outputs_json = Column(Text, nullable=False, default="[]")
    execution_instruction = Column(Text, nullable=False, default="")
    success_criteria_json = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime(timezone=True), default=now_utc, nullable=False)

    task = relationship("TaskRecord", back_populates="input_snapshot")
