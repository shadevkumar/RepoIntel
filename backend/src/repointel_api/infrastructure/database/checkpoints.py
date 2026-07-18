from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


def _psycopg_connection_string(sqlalchemy_url: str) -> str:
    return sqlalchemy_url.replace("postgresql+psycopg://", "postgresql://", 1)


@asynccontextmanager
async def postgres_checkpointer(database_url: str) -> AsyncIterator[AsyncPostgresSaver]:
    """Open the supported durable LangGraph checkpointer without mutating schema."""

    connection_string = _psycopg_connection_string(database_url)
    async with AsyncPostgresSaver.from_conn_string(connection_string) as checkpointer:
        yield checkpointer
