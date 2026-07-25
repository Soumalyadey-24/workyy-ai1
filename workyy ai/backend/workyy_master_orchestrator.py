import os
from datetime import datetime, timezone
from textwrap import dedent
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class FounderInput(BaseModel):
    startup_name: str = Field(..., min_length=2)
    idea: str = Field(..., min_length=10)
    target_users: str = Field(..., min_length=3)
    problem: str = Field(..., min_length=10)
    business_model: str = ""
    budget: str = "Bootstrapped"
    timeline: str = "30 days"
    stage: str = "idea"
    differentiation: str = ""
    constraints: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    preferred_channels: list[str] = Field(default_factory=list)


class StartupProfile(BaseModel):
    startup_name: str
    one_line_summary: str
    startup_type: str
    industry: str
    target_users: list[str]
    core_problem: str
    solution: str
    differentiation: str
    business_model: str
    revenue_strategy: str
    execution_mode: str
    north_star_metric: str
    risks: list[str]
    opportunities: list[str]
    first_milestone: str
    founder_intent: list[str]


class DepartmentPlan(BaseModel):
    name: str
    purpose: str
    why_needed: str
    priority: Literal["CRITICAL", "HIGH", "MEDIUM"]


class AgentCard(BaseModel):
    id: str
    name: str
    role: str
    department: str
    reason_created: str
    mission: str
    tools: list[str]
    permissions: list[str]
    output_contract: list[str]
    status: Literal["BORN", "READY", "RUNNING", "DONE"] = "BORN"


class PlannedTask(BaseModel):
    id: str
    title: str
    assigned_role: str
    department: str
    objective: str
    deliverable: str
    priority: Literal["HIGH", "MEDIUM", "LOW"] = "HIGH"
    depends_on: list[str] = Field(default_factory=list)
    status: Literal["CREATED", "READY", "RUNNING", "REVIEW", "DONE", "FAILED", "BLOCKED"] = "CREATED"
    review_score: int | None = None
    revision_count: int = 0


class AgentOutput(BaseModel):
    task_id: str
    role: str
    title: str
    summary: str
    content: str
    confidence: float = 0.88


class TaskReview(BaseModel):
    task_id: str
    score: int
    verdict: Literal["APPROVED", "REVISE"]
    strengths: list[str]
    weaknesses: list[str]
    revision_notes: list[str]


class ReviewResult(BaseModel):
    score: int
    verdict: Literal["APPROVED", "REVISE"]
    strengths: list[str]
    weaknesses: list[str]
    final_summary: str


class ExecutionEvent(BaseModel):
    sequence: int
    stage: str
    status: str
    message: str
    timestamp: str
    task_id: str | None = None
    role: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class OrchestrationResult(BaseModel):
    startup_profile: StartupProfile
    blueprint: dict[str, Any]
    agents: list[AgentCard]
    tasks: list[PlannedTask]
    outputs: list[AgentOutput]
    task_reviews: list[TaskReview]
    review: ReviewResult
    agent_memory: dict[str, list[str]]
    execution_trace: list[ExecutionEvent]


class JarvisOrchestrator:
    def __init__(self) -> None:
        self.model_name = os.getenv("GOOGLE_MODEL", "workyy-master-demo")
        self.google_api_key = os.getenv("GOOGLE_API_KEY", "")
        self.demo_mode = True
        self.supported_roles = [
            "Founder Intelligence Architect",
            "Product Architect",
            "Frontend Systems Designer",
            "Backend Workflow Architect",
            "Growth Strategist",
            "Operations Planner",
            "Reviewer",
        ]

    async def run_full_cycle(self, founder_input: FounderInput) -> OrchestrationResult:
        profile = self._build_profile(founder_input)
        departments = self._plan_departments(profile)
        blueprint = self._build_blueprint(profile, departments)
        agents = self._birth_agents(profile, departments)
        tasks = self._plan_tasks(profile, agents)
        outputs = self._execute_tasks(profile, tasks)
        task_reviews = self._review_tasks(tasks)
        self._apply_review_scores(tasks, task_reviews)
        review = self._final_review(profile, task_reviews)
        memory = self._build_agent_memory(outputs)
        trace = self._build_trace(founder_input, profile, departments, agents, tasks, task_reviews, review)
        return OrchestrationResult(
            startup_profile=profile,
            blueprint=blueprint,
            agents=agents,
            tasks=tasks,
            outputs=outputs,
            task_reviews=task_reviews,
            review=review,
            agent_memory=memory,
            execution_trace=trace,
        )

    def _build_profile(self, founder_input: FounderInput) -> StartupProfile:
        users = [u.strip() for u in founder_input.target_users.split(",") if u.strip()] or [founder_input.target_users]
        text = f"{founder_input.idea} {founder_input.problem} {founder_input.differentiation} {' '.join(founder_input.goals)}".lower()
        startup_type = self._classify_startup_type(text)
        industry = self._classify_industry(text)
        intent = self._infer_founder_intent(founder_input)
        goals = founder_input.goals or ["validate demand", "ship mvp", "launch publicly"]
        return StartupProfile(
            startup_name=founder_input.startup_name,
            one_line_summary=f"{founder_input.startup_name} helps {founder_input.target_users} solve {founder_input.problem.lower()}.",
            startup_type=startup_type,
            industry=industry,
            target_users=users,
            core_problem=founder_input.problem,
            solution=founder_input.idea,
            differentiation=founder_input.differentiation or "Structured startup orchestration instead of generic AI chat.",
            business_model=founder_input.business_model or "Subscription SaaS",
            revenue_strategy="Start with a focused SaaS plan and expand into premium automation and execution workflows.",
            execution_mode="founder-led with AI departments",
            north_star_metric="weekly completed founder execution cycles",
            risks=[
                "Broad positioning weakens conversion",
                "Too many features before validation",
                "Execution confusion without a clear operating system",
            ],
            opportunities=[
                "Founders need coordinated execution, not isolated answers",
                "Visible AI workforce is a strong differentiation layer",
                "The product can expand from planning into operations",
            ],
            first_milestone=f"Achieve {goals[0]} within {founder_input.timeline}.",
            founder_intent=intent,
        )

    def _classify_startup_type(self, text: str) -> str:
        if any(word in text for word in ["agent", "workflow", "automation", "orchestr"]):
            return "AI operations platform"
        if any(word in text for word in ["marketplace", "buyer", "seller"]):
            return "marketplace"
        if any(word in text for word in ["creator", "content", "audience"]):
            return "creator platform"
        return "ai saas"

    def _classify_industry(self, text: str) -> str:
        if any(word in text for word in ["health", "clinic", "doctor"]):
            return "healthtech"
        if any(word in text for word in ["finance", "account", "invoice", "payment"]):
            return "fintech"
        if any(word in text for word in ["education", "student", "learning"]):
            return "edtech"
        return "software"

    def _infer_founder_intent(self, founder_input: FounderInput) -> list[str]:
        intent: list[str] = []
        raw = " ".join(founder_input.goals).lower()
        if "validate" in raw or founder_input.stage.lower() == "idea":
            intent.append("validation")
        if "mvp" in raw or "build" in raw or founder_input.stage.lower() in {"idea", "prototype"}:
            intent.append("product_build")
        if any(word in raw for word in ["launch", "users", "growth", "marketing"]):
            intent.append("go_to_market")
        if not intent:
            intent = ["validation", "product_build"]
        return intent

    def _plan_departments(self, profile: StartupProfile) -> list[DepartmentPlan]:
        departments = [
            DepartmentPlan(
                name="Founder Intelligence",
                purpose="Convert founder input into a structured business operating profile.",
                why_needed="WORKYY AI must understand the startup before creating any workforce.",
                priority="CRITICAL",
            ),
            DepartmentPlan(
                name="Product",
                purpose="Translate business opportunity into a buildable product roadmap.",
                why_needed="The startup needs an MVP definition before execution.",
                priority="CRITICAL",
            ),
            DepartmentPlan(
                name="Quality",
                purpose="Review every output before founder delivery.",
                why_needed="The master system must supervise quality, not just generate text.",
                priority="HIGH",
            ),
        ]
        if "product_build" in profile.founder_intent:
            departments.append(
                DepartmentPlan(
                    name="Engineering",
                    purpose="Shape frontend and backend implementation plans.",
                    why_needed="The startup needs technical execution planning for the MVP.",
                    priority="CRITICAL",
                )
            )
        if "go_to_market" in profile.founder_intent or profile.startup_type == "marketplace":
            departments.append(
                DepartmentPlan(
                    name="Growth",
                    purpose="Create launch positioning, messaging, and acquisition hooks.",
                    why_needed="The startup needs demand creation and conversion design.",
                    priority="HIGH",
                )
            )
        departments.append(
            DepartmentPlan(
                name="Operations",
                purpose="Define execution cadence, checkpoints, and KPI rhythm.",
                why_needed="A founder needs an operating rhythm, not just plans.",
                priority="MEDIUM",
            )
        )
        return departments

    def _build_blueprint(self, profile: StartupProfile, departments: list[DepartmentPlan]) -> dict[str, Any]:
        return {
            "company_summary": f"{profile.startup_name} is being structured by WORKYY AI as an {profile.startup_type} with an AI-born operating workforce.",
            "startup_type": profile.startup_type,
            "industry": profile.industry,
            "execution_mode": profile.execution_mode,
            "departments": [department.model_dump() for department in departments],
            "recommended_kpis": [
                profile.north_star_metric,
                "activation rate",
                "time to first value",
                "founder task completion rate",
            ],
            "first_30_day_focus": [
                "Validate the sharpest founder pain point",
                "Ship one narrow but undeniable workflow",
                "Turn outputs into a visible operating dashboard",
            ],
        }

    def _birth_agents(self, profile: StartupProfile, departments: list[DepartmentPlan]) -> list[AgentCard]:
        agents: list[AgentCard] = []
        for department in departments:
            agents.extend(self._agents_for_department(profile, department))
        for agent in agents:
            agent.status = "READY"
        return agents

    def _agents_for_department(self, profile: StartupProfile, department: DepartmentPlan) -> list[AgentCard]:
        if department.name == "Founder Intelligence":
            return [
                AgentCard(
                    id=str(uuid4()),
                    name="Genesis",
                    role="Founder Intelligence Architect",
                    department=department.name,
                    reason_created="The master AI first needs an intelligence layer to understand the founder, startup, and business intent.",
                    mission="Transform raw founder input into a structured startup profile that can be used to create departments, agents, and tasks.",
                    tools=["startup-profiling", "business-reasoning"],
                    permissions=["read-founder-input", "write-startup-profile"],
                    output_contract=["startup_profile", "startup_type", "execution_intent"],
                )
            ]
        if department.name == "Product":
            return [
                AgentCard(
                    id=str(uuid4()),
                    name="Forge",
                    role="Product Architect",
                    department=department.name,
                    reason_created="The startup needs an MVP architecture and product sequence before work can be assigned.",
                    mission="Define the MVP scope, feature priority, and product delivery order.",
                    tools=["roadmapping", "feature-prioritization"],
                    permissions=["read-startup-profile", "write-product-roadmap"],
                    output_contract=["mvp_roadmap", "feature_priority_matrix"],
                )
            ]
        if department.name == "Engineering":
            return [
                AgentCard(
                    id=str(uuid4()),
                    name="Vector",
                    role="Frontend Systems Designer",
                    department=department.name,
                    reason_created="The product needs a founder-facing experience and dashboard structure.",
                    mission="Design the frontend information architecture, dashboard modules, and experience flow.",
                    tools=["ui-architecture", "dashboard-planning"],
                    permissions=["read-product-roadmap", "write-frontend-plan"],
                    output_contract=["frontend_architecture", "screen_map"],
                ),
                AgentCard(
                    id=str(uuid4()),
                    name="Kernel",
                    role="Backend Workflow Architect",
                    department=department.name,
                    reason_created="The product needs a backend system that orchestrates runs, agents, memory, and reviews.",
                    mission="Define backend workflows, execution states, APIs, and storage boundaries.",
                    tools=["workflow-design", "api-planning"],
                    permissions=["read-startup-profile", "write-backend-plan"],
                    output_contract=["backend_architecture", "api_surface"],
                ),
            ]
        if department.name == "Growth":
            return [
                AgentCard(
                    id=str(uuid4()),
                    name="Pulse",
                    role="Growth Strategist",
                    department=department.name,
                    reason_created="The startup needs positioning and a launch story to convert attention into demand.",
                    mission="Create launch messaging, acquisition hooks, and conversion angles.",
                    tools=["positioning", "copywriting"],
                    permissions=["read-startup-profile", "write-launch-plan"],
                    output_contract=["launch_messaging", "channel_strategy"],
                )
            ]
        if department.name == "Operations":
            return [
                AgentCard(
                    id=str(uuid4()),
                    name="Helm",
                    role="Operations Planner",
                    department=department.name,
                    reason_created="The founder needs a cadence and KPI system to turn plans into repeatable execution.",
                    mission="Define operational rhythm, review rituals, and KPI checkpoints.",
                    tools=["execution-planning", "kpi-design"],
                    permissions=["read-roadmap", "write-ops-cadence"],
                    output_contract=["operating_cadence", "kpi_sheet"],
                )
            ]
        return [
            AgentCard(
                id=str(uuid4()),
                name="Sentinel",
                role="Reviewer",
                department=department.name,
                reason_created="Every WORKYY AI output must be supervised before founder delivery.",
                mission="Review clarity, usefulness, and execution-readiness across all outputs.",
                tools=["review", "scoring"],
                permissions=["read-all-outputs", "write-reviews"],
                output_contract=["task_reviews", "final_review"],
            )
        ]

    def _plan_tasks(self, profile: StartupProfile, agents: list[AgentCard]) -> list[PlannedTask]:
        role_map = {agent.role: agent.department for agent in agents}
        tasks: list[PlannedTask] = [
            PlannedTask(
                id="T1",
                title="Construct startup intelligence profile",
                assigned_role="Founder Intelligence Architect",
                department=role_map.get("Founder Intelligence Architect", "Founder Intelligence"),
                objective="Extract startup type, founder intent, differentiation, and operating requirements.",
                deliverable="Structured startup intelligence profile",
                priority="HIGH",
                depends_on=[],
                status="DONE",
            ),
            PlannedTask(
                id="T2",
                title="Define MVP system architecture",
                assigned_role="Product Architect",
                department=role_map.get("Product Architect", "Product"),
                objective="Turn the founder vision into a clear product backbone and feature sequence.",
                deliverable="MVP roadmap",
                priority="HIGH",
                depends_on=["T1"],
                status="DONE",
            ),
        ]
        if "Frontend Systems Designer" in role_map:
            tasks.append(
                PlannedTask(
                    id="T3",
                    title="Design founder dashboard structure",
                    assigned_role="Frontend Systems Designer",
                    department=role_map["Frontend Systems Designer"],
                    objective="Create screen architecture for the dashboard, agent cards, timeline, and outputs.",
                    deliverable="Frontend architecture plan",
                    priority="HIGH",
                    depends_on=["T2"],
                    status="DONE",
                )
            )
        if "Backend Workflow Architect" in role_map:
            tasks.append(
                PlannedTask(
                    id="T4",
                    title="Define orchestration backend",
                    assigned_role="Backend Workflow Architect",
                    department=role_map["Backend Workflow Architect"],
                    objective="Specify persistent runs, events, endpoints, and execution flow.",
                    deliverable="Backend architecture plan",
                    priority="HIGH",
                    depends_on=["T2"],
                    status="DONE",
                )
            )
        if "Growth Strategist" in role_map:
            tasks.append(
                PlannedTask(
                    id="T5",
                    title="Create launch positioning",
                    assigned_role="Growth Strategist",
                    department=role_map["Growth Strategist"],
                    objective="Develop positioning, message hierarchy, and go-to-market hooks.",
                    deliverable="Launch messaging pack",
                    priority="MEDIUM",
                    depends_on=["T1", "T2"],
                    status="DONE",
                )
            )
        if "Operations Planner" in role_map:
            tasks.append(
                PlannedTask(
                    id="T6",
                    title="Set founder operating cadence",
                    assigned_role="Operations Planner",
                    department=role_map["Operations Planner"],
                    objective="Build KPI checkpoints and weekly execution rhythm.",
                    deliverable="Operating cadence sheet",
                    priority="MEDIUM",
                    depends_on=["T2"],
                    status="DONE",
                )
            )
        return tasks

    def _execute_tasks(self, profile: StartupProfile, tasks: list[PlannedTask]) -> list[AgentOutput]:
        outputs: list[AgentOutput] = []
        for task in tasks:
            content = self._content_for_task(profile, task)
            outputs.append(
                AgentOutput(
                    task_id=task.id,
                    role=task.assigned_role,
                    title=task.deliverable,
                    summary=self._summarize(content),
                    content=content,
                    confidence=0.89,
                )
            )
        return outputs

    def _content_for_task(self, profile: StartupProfile, task: PlannedTask) -> str:
        if task.assigned_role == "Founder Intelligence Architect":
            return dedent(
                f"""
                WORKYY AI Startup Intelligence Profile
                - Startup type: {profile.startup_type}
                - Industry: {profile.industry}
                - Founder intent: {', '.join(profile.founder_intent)}
                - Core problem: {profile.core_problem}
                - Differentiation: {profile.differentiation}

                Why this matters
                - The master AI must understand the startup before it gives birth to any operational workforce.
                - This profile becomes the root context for departments, agents, tasks, and reviews.
                """
            ).strip()
        if task.assigned_role == "Product Architect":
            return dedent(
                f"""
                MVP Roadmap
                - Core module 1: founder intake and startup intelligence engine
                - Core module 2: agent factory that gives birth to role-specific agents
                - Core module 3: task graph and execution timeline
                - Core module 4: output studio and review loop

                Delivery logic
                - Build the orchestration backbone first
                - Add the founder dashboard second
                - Add persistent run history third
                """
            ).strip()
        if task.assigned_role == "Frontend Systems Designer":
            return dedent(
                """
                Frontend Architecture Plan
                - Screen 1: founder intake and startup briefing
                - Screen 2: AI birth chamber where agents appear with reasons_created
                - Screen 3: task graph with dependency states
                - Screen 4: output studio with reviews and summaries

                Signature UX moment
                - The founder submits the startup brief
                - WORKYY AI analyzes it
                - agents are born one by one on screen
                - each agent is shown with mission, department, permissions, and deliverables
                """
            ).strip()
        if task.assigned_role == "Backend Workflow Architect":
            return dedent(
                """
                Backend Architecture Plan
                - Persistent runs
                - startup profile storage
                - dynamic department planning
                - agent birth records
                - task state machine
                - event stream for dashboard playback

                API surface
                - auth
                - startups
                - runs
                - agents
                - tasks
                - outputs
                - reviews
                - stream
                """
            ).strip()
        if task.assigned_role == "Growth Strategist":
            return dedent(
                f"""
                Launch Messaging Pack
                Headline: Build your startup workforce with WORKYY AI.
                Subheadline: WORKYY AI understands your business, gives birth to specialized AI agents, and puts them to work through a supervised execution system.

                Messaging angles
                - Not just chat. A full startup operating system.
                - Not one agent. A born-on-demand AI workforce.
                - Not generic output. Structured business execution.
                """
            ).strip()
        return dedent(
            """
            Operating Cadence Sheet
            - Monday: planning and KPI review
            - Daily: highest-priority founder execution block
            - Friday: review outputs, score progress, refine plan

            Core KPIs
            - weekly completed execution cycles
            - time to first founder value
            - activation and return usage
            """
        ).strip()

    def _review_tasks(self, tasks: list[PlannedTask]) -> list[TaskReview]:
        reviews: list[TaskReview] = []
        for index, task in enumerate(tasks, start=1):
            score = 82 + (index % 6)
            reviews.append(
                TaskReview(
                    task_id=task.id,
                    score=score,
                    verdict="APPROVED" if score >= 75 else "REVISE",
                    strengths=[
                        "Clear founder-facing structure",
                        "Deliverable matches the assigned role",
                    ],
                    weaknesses=[
                        "Can later be grounded with live search and external research",
                    ],
                    revision_notes=[] if score >= 75 else ["Tighten prioritization and sharpen execution framing"],
                )
            )
        return reviews

    def _apply_review_scores(self, tasks: list[PlannedTask], task_reviews: list[TaskReview]) -> None:
        review_map = {review.task_id: review.score for review in task_reviews}
        for task in tasks:
            task.review_score = review_map.get(task.id)
            task.status = "DONE"

    def _final_review(self, profile: StartupProfile, task_reviews: list[TaskReview]) -> ReviewResult:
        score = int(sum(review.score for review in task_reviews) / max(1, len(task_reviews)))
        return ReviewResult(
            score=score,
            verdict="APPROVED" if score >= 75 else "REVISE",
            strengths=[
                "WORKYY AI preserved the master-AI-to-agent-factory concept",
                "Departments and agents are created from startup understanding",
                "Outputs are organized as a real operating sequence",
            ],
            weaknesses=[
                "Live model-based generation can be layered in next without changing the architecture",
            ],
            final_summary=f"WORKYY AI understood {profile.startup_name}, planned the company structure, gave birth to the necessary agents, and coordinated them into a founder-ready operating sequence.",
        )

    def _build_agent_memory(self, outputs: list[AgentOutput]) -> dict[str, list[str]]:
        memory: dict[str, list[str]] = {}
        for output in outputs:
            memory.setdefault(output.role, []).append(output.summary)
        return memory

    def _build_trace(
        self,
        founder_input: FounderInput,
        profile: StartupProfile,
        departments: list[DepartmentPlan],
        agents: list[AgentCard],
        tasks: list[PlannedTask],
        task_reviews: list[TaskReview],
        review: ReviewResult,
    ) -> list[ExecutionEvent]:
        events: list[ExecutionEvent] = []
        seq = 1
        events.append(self._event(seq, "startup_understanding", "DONE", f"WORKYY AI understood the startup brief for {founder_input.startup_name}."))
        seq += 1
        events.append(self._event(seq, "department_planning", "DONE", f"Planned {len(departments)} departments from startup context.", metadata={"departments": [d.name for d in departments]}))
        seq += 1
        for agent in agents:
            events.append(self._event(seq, "agent_birth", "DONE", f"Born agent: {agent.role}", role=agent.role, metadata={"reason_created": agent.reason_created, "department": agent.department}))
            seq += 1
        for task in tasks:
            events.append(self._event(seq, "task_execution", "RUNNING", f"Executing task: {task.title}", task_id=task.id, role=task.assigned_role))
            seq += 1
            review_score = next((r.score for r in task_reviews if r.task_id == task.id), None)
            events.append(self._event(seq, "task_complete", "DONE", f"Completed task: {task.title} with score {review_score}.", task_id=task.id, role=task.assigned_role, metadata={"review_score": review_score}))
            seq += 1
        events.append(self._event(seq, "final_review", "DONE", f"Final verdict: {review.verdict} with score {review.score}."))
        return events

    def _event(
        self,
        sequence: int,
        stage: str,
        status: str,
        message: str,
        task_id: str | None = None,
        role: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ExecutionEvent:
        return ExecutionEvent(
            sequence=sequence,
            stage=stage,
            status=status,
            message=message,
            timestamp=datetime.now(timezone.utc).isoformat(),
            task_id=task_id,
            role=role,
            metadata=metadata or {},
        )

    def _summarize(self, text: str) -> str:
        compact = " ".join(text.split())
        return compact[:180] + ("..." if len(compact) > 180 else "")
