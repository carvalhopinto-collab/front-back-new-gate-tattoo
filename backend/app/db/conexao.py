"""Pool de conexões com o PostgreSQL.

Antes, cada requisição abria e fechava uma conexão nova. O pool reaproveita
conexões e o `search_path` já vem configurado, sem um SET extra por consulta.
"""
from contextlib import contextmanager
from typing import Iterator

from psycopg2.extensions import connection as Conexao
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool

from app.core.config import Settings

_pool: ThreadedConnectionPool | None = None


def iniciar_pool(settings: Settings) -> None:
    global _pool
    if _pool is None:
        _pool = ThreadedConnectionPool(
            settings.db_pool_min,
            settings.db_pool_max,
            dsn=settings.database_url,
            options=f"-c search_path={settings.db_schema}",
            cursor_factory=RealDictCursor,
        )


def fechar_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.closeall()
        _pool = None


@contextmanager
def transacao() -> Iterator[Conexao]:
    """Abre uma transação: commit se tudo der certo, rollback se qualquer erro acontecer."""
    if _pool is None:
        raise RuntimeError("Pool de conexões não iniciado")
    conn = _pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        _pool.putconn(conn)
