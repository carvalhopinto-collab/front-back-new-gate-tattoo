import io
import os
from contextlib import contextmanager

import pytest
from PIL import Image

os.environ.setdefault("DATABASE_URL", "postgresql://teste:teste@localhost:5432/teste")


def imagem_png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(buffer, "PNG")
    return buffer.getvalue()


PDF_MINIMO = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


@pytest.fixture
def banco_falso(monkeypatch, tmp_path):
    """Substitui o banco por dicionários em memória e o disco por uma pasta temporária."""
    from app.services import agendamento_service
    from app.storage.local import ArmazenamentoLocal, get_armazenamento
    from app.main import app

    estado = {"clientes": [], "agendamentos": [], "arquivos": [], "confirmados": set(), "falhar_arquivo": False}

    @contextmanager
    def transacao_falsa():
        yield object()

    monkeypatch.setattr(agendamento_service, "transacao", transacao_falsa)
    monkeypatch.setattr(agendamento_service.tatuador_repo, "existe", lambda conn, tid: tid == 1)
    monkeypatch.setattr(
        agendamento_service.agendamento_repo,
        "horario_ja_confirmado",
        lambda conn, tid, d, h: (tid, d, h) in estado["confirmados"],
    )

    def criar_cliente(conn, *args):
        estado["clientes"].append(args)
        return len(estado["clientes"])

    def criar_agendamento(conn, *args):
        estado["agendamentos"].append(args)
        return len(estado["agendamentos"])

    def criar_arquivo(conn, id_ag, arquivo, chave):
        if estado["falhar_arquivo"]:
            raise RuntimeError("falha simulada no banco")
        estado["arquivos"].append((id_ag, arquivo, chave))
        return len(estado["arquivos"])

    monkeypatch.setattr(agendamento_service.cliente_repo, "criar", criar_cliente)
    monkeypatch.setattr(agendamento_service.agendamento_repo, "criar", criar_agendamento)
    monkeypatch.setattr(agendamento_service.arquivo_repo, "criar", criar_arquivo)

    armazenamento = ArmazenamentoLocal(tmp_path)
    app.dependency_overrides[get_armazenamento] = lambda: armazenamento
    estado["pasta"] = tmp_path
    yield estado
    app.dependency_overrides.clear()
