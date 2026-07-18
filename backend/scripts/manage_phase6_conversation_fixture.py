"""Create or remove a deterministic completed investigation for browser QA.

This script never dispatches Celery work and never calls a model provider.
"""

import argparse
import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, select

from repointel_api.config import Settings
from repointel_api.domain.investigations import (
    InvestigationClaim,
    InvestigationEvidence,
    InvestigationResponse,
    InvestigationResponseDraft,
    InvestigationUiAction,
    VisualScene,
)
from repointel_api.domain.project_model import VerifiedProjectModel
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.investigations import InvestigationStore
from repointel_api.infrastructure.database.models import (
    InvestigationThreadRecord,
    ProjectModelRecord,
    RepositorySnapshotRecord,
)


async def create_fixture() -> UUID:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    try:
        async with database.session() as session:
            row = (
                await session.execute(
                    select(ProjectModelRecord, RepositorySnapshotRecord)
                    .join(
                        RepositorySnapshotRecord,
                        ProjectModelRecord.snapshot_id == RepositorySnapshotRecord.id,
                    )
                    .order_by(ProjectModelRecord.updated_at.desc())
                    .limit(1)
                )
            ).one()
        model_record, snapshot = row
        model = VerifiedProjectModel.model_validate(model_record.payload)
        entity = next(item for item in model.entities if item.evidence)
        source = entity.evidence[0]

        store = InvestigationStore(database)
        thread = await store.create_thread(
            snapshot.repository_id,
            title="Browser QA conversation",
        )
        if thread is None:
            raise RuntimeError("A verified project model is required for the fixture.")
        submitted = await store.submit_message(
            thread.id,
            text=f"How does {entity.name} fit into the architecture?",
            client_message_id=uuid4(),
        )
        if submitted is None:
            raise RuntimeError("The deterministic fixture message could not be created.")
        await store.claim(submitted.response.id, stale_after_seconds=3_600)
        await store.transition_verifying(submitted.response.id)

        evidence = InvestigationEvidence(
            id="fixture_evidence",
            path=source.path,
            start_line=source.start_line,
            end_line=source.end_line,
            reason=source.reason,
        )
        draft = InvestigationResponseDraft(
            answer=(
                f"{entity.name} is responsible for {entity.responsibility.rstrip('.').lower()}. "
                "RepoIntel ties this explanation to the highlighted system and its source evidence."
            ),
            claims=[
                InvestigationClaim(
                    id="fixture_claim",
                    text=entity.responsibility,
                    confidence=entity.confidence,
                    evidence_ids=[evidence.id],
                )
            ],
            evidence=[evidence],
            visual_scene=VisualScene(
                entity_ids=[entity.id],
                relationship_ids=[],
                flow_ids=[],
                focus_entity_id=entity.id,
            ),
            ui_actions=[
                InvestigationUiAction(
                    type="focus_node",
                    entity_ids=[entity.id],
                    explanation=f"Focused {entity.name} from the persisted response.",
                )
            ],
            uncertainties=[],
            suggested_questions=[
                f"What calls into {entity.name}?",
                f"Which execution flows include {entity.name}?",
            ],
        )
        await store.complete(
            InvestigationResponse(
                **draft.model_dump(),
                response_id=submitted.response.id,
                thread_id=thread.id,
                usage=[],
                created_at=datetime.now(UTC),
            )
        )
        return thread.id
    finally:
        await database.close()


async def remove_fixture(thread_id: UUID) -> None:
    settings = Settings()
    database = Database(settings.database_url.get_secret_value())
    try:
        async with database.session() as session:
            await session.execute(
                delete(InvestigationThreadRecord).where(
                    InvestigationThreadRecord.id == thread_id,
                    InvestigationThreadRecord.title == "Browser QA conversation",
                )
            )
            await session.commit()
    finally:
        await database.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cleanup", type=UUID)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    if arguments.cleanup is not None:
        asyncio.run(remove_fixture(arguments.cleanup))
    else:
        print(asyncio.run(create_fixture()))
