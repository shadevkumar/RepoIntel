import asyncio
from typing import Any, Protocol, cast
from uuid import UUID

from repointel_api.domain.project_model import (
    AnalysisBudget,
    VerifiedProjectModel,
)
from repointel_api.intelligence.graphs.baseline import (
    GRAPH_VERSION,
    PROMPT_VERSION,
    SCHEMA_VERSION,
    BaselineContext,
    build_baseline_graph,
    initial_baseline_state,
)


class BaselineAnalysisRunner:
    """Execute one bounded, checkpointed baseline project investigation."""

    def __init__(self, *, checkpointer: Any) -> None:
        self._graph = build_baseline_graph(checkpointer=checkpointer)

    async def run(
        self,
        *,
        snapshot_id: UUID,
        thread_id: UUID,
        context: BaselineContext,
        budget: AnalysisBudget | None = None,
    ) -> VerifiedProjectModel:
        effective_budget = budget or AnalysisBudget()
        configuration = {
            "configurable": {"thread_id": str(thread_id)},
            "recursion_limit": 100,
        }
        async with asyncio.timeout(effective_budget.timeout_seconds):
            result = await self._graph.ainvoke(
                initial_baseline_state(snapshot_id, effective_budget),
                config=configuration,
                context=context,
            )
        model = result.get("verified_model")
        if model is None:
            raise RuntimeError("Baseline analysis completed without a verified project model.")
        return cast(VerifiedProjectModel, model)


class ProjectModelCache(Protocol):
    async def load(
        self,
        snapshot_id: UUID,
        *,
        schema_version: str,
        graph_version: str,
        prompt_version: str,
    ) -> VerifiedProjectModel | None: ...


class BaselineRunner(Protocol):
    async def run(
        self,
        *,
        snapshot_id: UUID,
        thread_id: UUID,
        context: BaselineContext,
        budget: AnalysisBudget | None = None,
    ) -> VerifiedProjectModel: ...


class CachedBaselineAnalysisRunner:
    """Reuse a completed snapshot before spending model or tool budget again."""

    def __init__(self, runner: BaselineRunner, cache: ProjectModelCache) -> None:
        self._runner = runner
        self._cache = cache

    async def run(
        self,
        *,
        snapshot_id: UUID,
        thread_id: UUID,
        context: BaselineContext,
        budget: AnalysisBudget | None = None,
    ) -> VerifiedProjectModel:
        cached = await self._cache.load(
            snapshot_id,
            schema_version=SCHEMA_VERSION,
            graph_version=GRAPH_VERSION,
            prompt_version=PROMPT_VERSION,
        )
        if cached is not None:
            return cached
        return await self._runner.run(
            snapshot_id=snapshot_id,
            thread_id=thread_id,
            context=context,
            budget=budget,
        )
