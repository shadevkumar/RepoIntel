import asyncio
from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID

from repointel_api.domain.investigations import (
    InvestigationBudget,
    InvestigationResponse,
    InvestigationResponseDraft,
)
from repointel_api.intelligence.graphs.investigation import (
    InvestigationContext,
    build_investigation_graph,
    initial_investigation_state,
)


class InvestigationRunner:
    """Execute one bounded response in its durable conversation checkpoint namespace."""

    def __init__(self, *, checkpointer: Any) -> None:
        self._graph = build_investigation_graph(checkpointer=checkpointer)

    async def run(
        self,
        *,
        thread_id: UUID,
        response_id: UUID,
        question: str,
        context: InvestigationContext,
        budget: InvestigationBudget | None = None,
    ) -> InvestigationResponse:
        effective_budget = budget or InvestigationBudget()
        configuration = {
            "configurable": {
                "thread_id": str(thread_id),
                "checkpoint_ns": f"response:{response_id}",
            },
            "recursion_limit": 20,
        }
        async with asyncio.timeout(effective_budget.timeout_seconds):
            result = await self._graph.ainvoke(
                initial_investigation_state(question, effective_budget),
                config=configuration,
                context=context,
            )
        verified = result.get("verified")
        if verified is None:
            raise RuntimeError("Investigation completed without a verified response.")
        draft = cast(InvestigationResponseDraft, verified)
        return InvestigationResponse(
            **draft.model_dump(),
            response_id=response_id,
            thread_id=thread_id,
            usage=result.get("usage", []),
            created_at=datetime.now(UTC),
        )
