# backend/app/agentic/hitl.py

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Literal, TypedDict, cast

import aiosqlite
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, interrupt

from app.agentic.workflow import AgenticRAGWorkflow

logger = logging.getLogger(__name__)


class HumanState(TypedDict, total=False):
    question: str
    response: dict[str, object]
    clarification_count: int
    review_decision: dict[str, object]
    workflow_steps: list[str]


class HumanInTheLoopManager:
    """Checkpointed human clarification and administrator review workflow."""

    def __init__(
        self,
        workflow: AgenticRAGWorkflow,
        database_path: str,
        max_clarifications: int = 2,
    ) -> None:
        if max_clarifications < 0 or max_clarifications > 5:
            raise ValueError("max_clarifications must be between zero and five.")

        self.workflow = workflow
        self.database_path = Path(database_path)
        self.max_clarifications = max_clarifications
        self.connection: aiosqlite.Connection | None = None
        self.checkpointer: AsyncSqliteSaver | None = None
        self.graph: CompiledStateGraph[HumanState, None, HumanState, HumanState] | None = None
        self._lock = asyncio.Lock()

    async def open(self) -> None:
        """Open persistent SQLite storage and compile the checkpointed graph."""

        if self.graph is not None:
            return

        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = await aiosqlite.connect(str(self.database_path))
        self.checkpointer = AsyncSqliteSaver(self.connection)
        await self.checkpointer.setup()

        builder = StateGraph(HumanState)
        builder.add_node("process_question", self.process_question)
        builder.add_node("request_clarification", self.request_clarification)
        builder.add_node("administrator_review", self.administrator_review)

        builder.add_edge(START, "process_question")
        builder.add_conditional_edges(
            "process_question",
            self.route_after_processing,
            {
                "clarify": "request_clarification",
                "review": "administrator_review",
                "complete": END,
            },
        )
        builder.add_edge("request_clarification", "process_question")
        builder.add_edge("administrator_review", END)

        self.graph = builder.compile(checkpointer=self.checkpointer)

    async def close(self) -> None:
        """Close the SQLite connection."""

        if self.connection is not None:
            await self.connection.close()
            self.connection = None
            self.checkpointer = None
            self.graph = None

    def _compiled(
        self,
    ) -> CompiledStateGraph[HumanState, None, HumanState, HumanState]:
        if self.graph is None:
            raise RuntimeError("Human workflow has not been initialized.")
        return self.graph

    async def process_question(self, state: HumanState) -> dict[str, object]:
        result = await self.workflow.ask(state["question"])
        return {
            "response": result.model_dump(mode="json"),
            "workflow_steps": [
                *state.get("workflow_steps", []),
                "process_question",
            ],
        }

    def route_after_processing(
        self,
        state: HumanState,
    ) -> Literal["clarify", "review", "complete"]:
        response = state.get("response", {})
        if not response.get("escalation_required", False):
            return "complete"

        if response.get("escalation_priority") == "urgent":
            return "complete"

        intent = response.get("intent")
        reason = str(response.get("escalation_reason") or "").casefold()

        if (intent == "unclear" or "needs clarification" in reason) and state.get(
            "clarification_count", 0
        ) < self.max_clarifications:
            return "clarify"

        if (
            "administrator review" in reason
            or "conflicting" in reason
            or response.get("escalation_required", False)
        ):
            return "review"

        return "complete"

    async def request_clarification(self, state: HumanState) -> dict[str, object]:
        """Pause execution until the student supplies clarification."""

        decision = interrupt(
            {
                "type": "clarification",
                "question": state["question"],
                "reason": state.get("response", {}).get("escalation_reason"),
                "message": "Please clarify your question so the assistant can search again.",
            }
        )

        if not isinstance(decision, dict):
            raise ValueError("Invalid clarification decision.")

        clarification = decision.get("clarification")
        if not isinstance(clarification, str) or len(clarification.strip()) < 3:
            raise ValueError("A valid clarification is required.")

        return {
            "question": clarification.strip(),
            "clarification_count": state.get("clarification_count", 0) + 1,
            "workflow_steps": [
                *state.get("workflow_steps", []),
                "student_clarification",
            ],
        }

    async def administrator_review(self, state: HumanState) -> dict[str, object]:
        """Pause execution for an administrator without overriding evidence."""

        decision = interrupt(
            {
                "type": "administrator_review",
                "question": state["question"],
                "response": state.get("response", {}),
                "message": (
                    "Review the insufficient-evidence result. "
                    "This decision cannot convert unsupported evidence into a verified answer."
                ),
            }
        )

        if not isinstance(decision, dict):
            raise ValueError("Invalid administrator review decision.")

        if decision.get("decision") not in {"acknowledge", "reject", "escalate"}:
            raise ValueError("Unsupported administrator review decision.")

        return {
            "review_decision": decision,
            "workflow_steps": [
                *state.get("workflow_steps", []),
                "administrator_review",
            ],
        }

    async def start(self, question: str) -> str:
        """Start a new durable workflow run."""

        if not question.strip():
            raise ValueError("Question cannot be empty.")

        run_id = str(uuid.uuid4())
        config: RunnableConfig = {"configurable": {"thread_id": run_id}}

        initial_state: HumanState = {
            "question": question.strip(),
            "clarification_count": 0,
            "workflow_steps": [],
        }

        async with self._lock:
            await self._compiled().ainvoke(initial_state, config=config)

        return run_id

    async def get_run(self, run_id: str) -> dict[str, object]:
        """Read the latest persisted workflow state."""

        config: RunnableConfig = {"configurable": {"thread_id": run_id}}
        snapshot = await self._compiled().aget_state(config)

        if not snapshot.values:
            raise KeyError("Workflow run was not found.")

        values = cast(HumanState, snapshot.values)
        pending_action: dict[str, object] | None = None

        for task in snapshot.tasks:
            for item in task.interrupts:
                if isinstance(item.value, dict):
                    pending_action = cast(dict[str, object], item.value)
                    break

        if pending_action is not None:
            if pending_action.get("type") == "clarification":
                status = "pending_clarification"
            else:
                status = "pending_admin_review"
        elif snapshot.next:
            status = "running"
        else:
            status = "completed"

        return {
            "run_id": run_id,
            "status": status,
            "question": values.get("question", ""),
            "pending_action": pending_action,
            "response": values.get("response"),
            "review_decision": values.get("review_decision"),
        }

    async def resume(
        self,
        run_id: str,
        expected_type: Literal["clarification", "administrator_review"],
        decision: dict[str, object],
    ) -> dict[str, object]:
        """Resume only a run currently waiting for the expected human action."""

        config: RunnableConfig = {"configurable": {"thread_id": run_id}}

        async with self._lock:
            current = await self.get_run(run_id)

            expected_status = (
                "pending_clarification"
                if expected_type == "clarification"
                else "pending_admin_review"
            )

            if current["status"] != expected_status:
                raise ValueError(
                    f"Run is not waiting for {expected_type}; current status is "
                    f"{current['status']}."
                )

            await self._compiled().ainvoke(
                Command(resume=decision),
                config=config,
            )

        return await self.get_run(run_id)
