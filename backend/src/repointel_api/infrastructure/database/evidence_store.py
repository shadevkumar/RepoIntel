from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from repointel_api.domain.evidence import (
    IndexedEvidenceChunk,
    IndexedSourceFile,
    IndexedSourceRelationship,
    IndexedSourceSymbol,
    RepositoryEvidenceIndex,
    SourceLanguage,
    SourceRelationshipKind,
    SourceSymbolKind,
)
from repointel_api.infrastructure.database.models import (
    EvidenceChunkRecord,
    SourceFileRecord,
    SourceRelationshipRecord,
    SourceSymbolRecord,
)


class EvidenceIndexStore:
    """Replace one snapshot's derived evidence in a single database transaction."""

    async def replace(
        self,
        session: AsyncSession,
        snapshot_id: UUID,
        evidence: RepositoryEvidenceIndex,
    ) -> None:
        await session.execute(
            delete(SourceFileRecord).where(SourceFileRecord.snapshot_id == snapshot_id)
        )
        await session.flush()

        file_ids = {source.path: uuid4() for source in evidence.files}
        session.add_all(
            [
                SourceFileRecord(
                    id=file_ids[source.path],
                    snapshot_id=snapshot_id,
                    path=source.path,
                    language=source.language.value,
                    size=source.size,
                    content_hash=source.content_hash,
                    line_count=source.line_count,
                )
                for source in evidence.files
            ]
        )
        await session.flush()

        symbol_ids = {symbol.key: uuid4() for symbol in evidence.symbols}
        session.add_all(
            [
                SourceSymbolRecord(
                    id=symbol_ids[symbol.key],
                    snapshot_id=snapshot_id,
                    file_id=file_ids[symbol.path],
                    symbol_key=symbol.key,
                    name=symbol.name,
                    qualified_name=symbol.qualified_name,
                    kind=symbol.kind.value,
                    start_line=symbol.start_line,
                    end_line=symbol.end_line,
                    signature=symbol.signature,
                )
                for symbol in evidence.symbols
            ]
        )
        await session.flush()
        session.add_all(
            [
                SourceRelationshipRecord(
                    snapshot_id=snapshot_id,
                    source_file_id=file_ids[relationship.source_path],
                    target_file_id=(
                        file_ids.get(relationship.target_path) if relationship.target_path else None
                    ),
                    source_symbol_id=(
                        symbol_ids.get(relationship.source_symbol_key)
                        if relationship.source_symbol_key
                        else None
                    ),
                    target_symbol_id=(
                        symbol_ids.get(relationship.target_symbol_key)
                        if relationship.target_symbol_key
                        else None
                    ),
                    kind=relationship.kind.value,
                    target_text=relationship.target_text,
                    evidence_line=relationship.evidence_line,
                )
                for relationship in evidence.relationships
            ]
        )
        session.add_all(
            [
                EvidenceChunkRecord(
                    snapshot_id=snapshot_id,
                    file_id=file_ids[chunk.path],
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    content_hash=chunk.content_hash,
                    text=chunk.text,
                )
                for chunk in evidence.chunks
            ]
        )
        await session.flush()

    async def load(
        self, session: AsyncSession, snapshot_id: UUID
    ) -> RepositoryEvidenceIndex | None:
        files = list(
            (
                await session.scalars(
                    select(SourceFileRecord)
                    .where(SourceFileRecord.snapshot_id == snapshot_id)
                    .order_by(SourceFileRecord.path)
                )
            ).all()
        )
        if not files:
            return None
        symbols = list(
            (
                await session.scalars(
                    select(SourceSymbolRecord)
                    .where(SourceSymbolRecord.snapshot_id == snapshot_id)
                    .order_by(SourceSymbolRecord.symbol_key)
                )
            ).all()
        )
        relationships = list(
            (
                await session.scalars(
                    select(SourceRelationshipRecord)
                    .where(SourceRelationshipRecord.snapshot_id == snapshot_id)
                    .order_by(SourceRelationshipRecord.id)
                )
            ).all()
        )
        chunks = list(
            (
                await session.scalars(
                    select(EvidenceChunkRecord)
                    .where(EvidenceChunkRecord.snapshot_id == snapshot_id)
                    .order_by(EvidenceChunkRecord.file_id, EvidenceChunkRecord.start_line)
                )
            ).all()
        )
        paths = {record.id: record.path for record in files}
        symbol_keys = {record.id: record.symbol_key for record in symbols}
        return RepositoryEvidenceIndex(
            files=[
                IndexedSourceFile(
                    path=record.path,
                    language=SourceLanguage(record.language),
                    size=record.size,
                    content_hash=record.content_hash,
                    line_count=record.line_count,
                )
                for record in files
            ],
            symbols=[
                IndexedSourceSymbol(
                    key=record.symbol_key,
                    path=paths[record.file_id],
                    name=record.name,
                    qualified_name=record.qualified_name,
                    kind=SourceSymbolKind(record.kind),
                    start_line=record.start_line,
                    end_line=record.end_line,
                    signature=record.signature,
                )
                for record in symbols
            ],
            relationships=[
                IndexedSourceRelationship(
                    source_path=paths[record.source_file_id],
                    target_path=(
                        paths.get(record.target_file_id)
                        if record.target_file_id is not None
                        else None
                    ),
                    source_symbol_key=(
                        symbol_keys.get(record.source_symbol_id)
                        if record.source_symbol_id is not None
                        else None
                    ),
                    target_symbol_key=(
                        symbol_keys.get(record.target_symbol_id)
                        if record.target_symbol_id is not None
                        else None
                    ),
                    kind=SourceRelationshipKind(record.kind),
                    target_text=record.target_text,
                    evidence_line=record.evidence_line,
                )
                for record in relationships
            ],
            chunks=[
                IndexedEvidenceChunk(
                    path=paths[record.file_id],
                    start_line=record.start_line,
                    end_line=record.end_line,
                    content_hash=record.content_hash,
                    text=record.text,
                )
                for record in chunks
            ],
            excluded_file_count=0,
            indexed_bytes=sum(record.size for record in files),
            parsed_file_count=len(files),
            cached_file_count=0,
            limitations=[],
        )
