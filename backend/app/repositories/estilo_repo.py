from psycopg2.extensions import connection as Conexao


def listar(conn: Conexao) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute("SELECT id_estilo AS id, nome FROM estilo ORDER BY nome;")
        return cur.fetchall()
