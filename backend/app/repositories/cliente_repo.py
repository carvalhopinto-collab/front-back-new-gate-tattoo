from datetime import date

from psycopg2.extensions import connection as Conexao


def criar(conn: Conexao, nome: str, data_nascimento: date, whatsapp: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO cliente (nome, data_nascimento, whatsapp)
            VALUES (%s, %s, %s)
            RETURNING id_cliente;
            """,
            (nome, data_nascimento, whatsapp),
        )
        return cur.fetchone()["id_cliente"]
