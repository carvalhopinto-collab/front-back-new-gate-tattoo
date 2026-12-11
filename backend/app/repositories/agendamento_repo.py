from datetime import date, time

from psycopg2.extensions import connection as Conexao

from app.models.agendamento import StatusAgendamento


def criar(
    conn: Conexao,
    id_cliente: int,
    tatuador_id: int,
    data: date,
    horario: time,
    descricao: str,
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO agendamento (id_cliente, id_tatuador, data_preferida, horario, descricao_ideia, status)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id_agendamento;
            """,
            (id_cliente, tatuador_id, data, horario, descricao, StatusAgendamento.PENDENTE.value),
        )
        return cur.fetchone()["id_agendamento"]


def horario_ja_confirmado(conn: Conexao, tatuador_id: int, data: date, horario: time) -> bool:
    """Solicitação pendente não bloqueia o horário; só um agendamento confirmado bloqueia."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT 1 FROM agendamento
            WHERE id_tatuador = %s AND data_preferida = %s AND horario = %s AND status = %s
            LIMIT 1;
            """,
            (tatuador_id, data, horario, StatusAgendamento.CONFIRMADO.value),
        )
        return cur.fetchone() is not None
