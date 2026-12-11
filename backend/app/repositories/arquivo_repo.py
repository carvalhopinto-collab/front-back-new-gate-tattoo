from psycopg2.extensions import connection as Conexao

from app.models.arquivo import ArquivoValidado


def criar(conn: Conexao, id_agendamento: int, arquivo: ArquivoValidado, chave: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO arquivo (id_agendamento, tipo, nome_original, chave_armazenamento, mime_type, tamanho_bytes)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id_arquivo;
            """,
            (
                id_agendamento,
                arquivo.tipo.value,
                arquivo.nome_original,
                chave,
                arquivo.mime_type,
                arquivo.tamanho_bytes,
            ),
        )
        return cur.fetchone()["id_arquivo"]


def listar_por_agendamento(conn: Conexao, id_agendamento: int) -> list[dict]:
    """Para a rota privada GET /agendamentos/{id}/arquivos (quando a autenticação estiver pronta)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id_arquivo AS id, id_agendamento AS agendamento_id, nome_original AS nome,
                   tipo, mime_type, tamanho_bytes
            FROM arquivo WHERE id_agendamento = %s ORDER BY id_arquivo;
            """,
            (id_agendamento,),
        )
        return cur.fetchall()
