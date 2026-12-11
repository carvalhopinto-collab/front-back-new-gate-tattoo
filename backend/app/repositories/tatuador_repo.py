"""Acesso à tabela tatuador. Repositórios só fazem SQL; regras ficam nos serviços."""
from psycopg2.extensions import connection as Conexao

_COLUNAS = "id_tatuador AS id, nome, bio, especialidades, foto AS foto_url"


def listar(conn: Conexao) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(f"SELECT {_COLUNAS} FROM tatuador ORDER BY nome;")
        return cur.fetchall()


def buscar(conn: Conexao, tatuador_id: int) -> dict | None:
    with conn.cursor() as cur:
        cur.execute(f"SELECT {_COLUNAS} FROM tatuador WHERE id_tatuador = %s;", (tatuador_id,))
        return cur.fetchone()


def existe(conn: Conexao, tatuador_id: int) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM tatuador WHERE id_tatuador = %s;", (tatuador_id,))
        return cur.fetchone() is not None
