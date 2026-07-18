from hashlib import sha256
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from repointel_api.domain.project_model import VerifiedProjectModel
from repointel_api.infrastructure.database.models import ProjectModelRecord
from repointel_api.infrastructure.database.session import Database


class SqlProjectModelWriter:
    """Idempotently persist the verified output for one analysis configuration."""

    def __init__(self, database: Database, *, model_configuration: str) -> None:
        self._database = database
        self._model_configuration = sha256(model_configuration.encode()).hexdigest()

    async def save(self, model: VerifiedProjectModel) -> None:
        payload = model.model_dump(mode="json", exclude={"usage"})
        usage = [item.model_dump(mode="json") for item in model.usage]
        statement = insert(ProjectModelRecord).values(
            snapshot_id=model.snapshot_id,
            schema_version=model.schema_version,
            graph_version=model.graph_version,
            prompt_version=model.prompt_version,
            model_configuration=self._model_configuration,
            verified=model.verified,
            summary=model.summary,
            payload=payload,
            usage=usage,
        )
        statement = statement.on_conflict_do_update(
            constraint="uq_project_models_analysis_identity",
            set_={
                "verified": statement.excluded.verified,
                "summary": statement.excluded.summary,
                "payload": statement.excluded.payload,
                "usage": statement.excluded.usage,
            },
        )
        async with self._database.session() as session:
            await session.execute(statement)
            await session.commit()

    async def load(
        self,
        snapshot_id: UUID,
        *,
        schema_version: str,
        graph_version: str,
        prompt_version: str,
    ) -> VerifiedProjectModel | None:
        async with self._database.session() as session:
            record = await session.scalar(
                select(ProjectModelRecord).where(
                    ProjectModelRecord.snapshot_id == snapshot_id,
                    ProjectModelRecord.schema_version == schema_version,
                    ProjectModelRecord.graph_version == graph_version,
                    ProjectModelRecord.prompt_version == prompt_version,
                    ProjectModelRecord.model_configuration == self._model_configuration,
                )
            )
        if record is None:
            return None
        return VerifiedProjectModel.model_validate(record.payload)
