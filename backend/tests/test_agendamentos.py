from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.tempo import calcular_idade
from app.main import app
from tests.conftest import PDF_MINIMO, imagem_png

cliente = TestClient(app, raise_server_exceptions=False)
AMANHA = (date.today() + timedelta(days=2)).isoformat()


def anos_atras(anos: int) -> str:
    hoje = date.today()
    return hoje.replace(year=hoje.year - anos).isoformat() if not (hoje.month == 2 and hoje.day == 29) \
        else date(hoje.year - anos, 2, 28).isoformat()


def form(**extra):
    base = {
        "nome": "Monkey D. Luffy",
        "whatsapp": "+55 (84) 99999-8888",
        "data_nascimento": anos_atras(25),
        "tatuador_id": "1",
        "data": AMANHA,
        "horario": "14:30",
        "descricao": "Chapéu de palha no antebraço, traço fino",
    }
    base.update(extra)
    return base


def arquivos_dirs(pasta):
    return [p for p in pasta.rglob("*") if p.is_file()]


def test_idade():
    assert calcular_idade(date(2008, 12, 12), date(2026, 12, 11)) == 17
    assert calcular_idade(date(2008, 12, 11), date(2026, 12, 11)) == 18


def test_cria_solicitacao_adulto_com_referencias(banco_falso):
    r = cliente.post(
        "/api/v1/agendamentos",
        data=form(),
        files=[("referencias", ("../../main.py.png", imagem_png(), "image/png"))] * 2,
    )
    assert r.status_code == 201, r.text
    assert r.json() == {"id": 1, "status": "pendente", "mensagem": r.json()["mensagem"]}
    assert banco_falso["clientes"][0][2] == "+5584999998888"  # WhatsApp normalizado
    salvos = arquivos_dirs(banco_falso["pasta"])
    assert len(salvos) == 2
    # nome do cliente nunca vira caminho
    assert all(p.parent.parent.parent.name == "referencia" and "main" not in p.name for p in salvos)
    assert banco_falso["arquivos"][0][1].nome_original == "main.py.png"


def test_menor_sem_autorizacao_e_recusado(banco_falso):
    r = cliente.post("/api/v1/agendamentos", data=form(data_nascimento=anos_atras(16)))
    assert r.status_code == 422
    assert "autorizacao_responsavel" in r.json()["erro"]["campos"]
    assert banco_falso["agendamentos"] == []


def test_menor_com_autorizacao_pdf(banco_falso):
    r = cliente.post(
        "/api/v1/agendamentos",
        data=form(data_nascimento=anos_atras(17)),
        files={"autorizacao_responsavel": ("autorizacao.pdf", PDF_MINIMO, "application/pdf")},
    )
    assert r.status_code == 201, r.text
    assert banco_falso["arquivos"][0][1].tipo.value == "autorizacao_responsavel"


def test_adulto_com_autorizacao_nao_guarda_documento(banco_falso):
    r = cliente.post(
        "/api/v1/agendamentos",
        data=form(),
        files={"autorizacao_responsavel": ("doc.pdf", PDF_MINIMO, "application/pdf")},
    )
    assert r.status_code == 201
    assert banco_falso["arquivos"] == []


def test_arquivo_falsificado_e_recusado(banco_falso):
    r = cliente.post(
        "/api/v1/agendamentos",
        data=form(),
        files={"referencias": ("foto.png", b"MZ\x90\x00 executavel disfarcado", "image/png")},
    )
    assert r.status_code == 415
    assert r.json()["erro"]["codigo"] == "TIPO_NAO_SUPORTADO"


def test_pdf_nao_aceito_como_referencia(banco_falso):
    r = cliente.post(
        "/api/v1/agendamentos", data=form(), files={"referencias": ("ref.pdf", PDF_MINIMO, "application/pdf")}
    )
    assert r.status_code == 415


def test_arquivo_grande(banco_falso, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "max_tamanho_arquivo_mb", 1)
    grande = imagem_png() + b"\0" * (1024 * 1024 + 10)
    r = cliente.post("/api/v1/agendamentos", data=form(), files={"referencias": ("a.png", grande, "image/png")})
    assert r.status_code == 413


def test_limite_de_referencias(banco_falso):
    r = cliente.post(
        "/api/v1/agendamentos", data=form(), files=[("referencias", ("a.png", imagem_png(), "image/png"))] * 6
    )
    assert r.status_code == 422
    assert "referencias" in r.json()["erro"]["campos"]


def test_imagem_corrompida(banco_falso):
    corrompida = imagem_png()[:40]
    r = cliente.post("/api/v1/agendamentos", data=form(), files={"referencias": ("a.png", corrompida, "image/png")})
    assert r.status_code == 422


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("whatsapp", "84999998888"),
        ("data", "18/12/2026"),
        ("data", (date.today() - timedelta(days=1)).isoformat()),
        ("horario", "25:00"),
        ("horario", "9h"),
        ("tatuador_id", "abc"),
        ("tatuador_id", "999"),
        ("data_nascimento", (date.today() + timedelta(days=1)).isoformat()),
        ("descricao", "curta"),
        ("nome", "   "),
    ],
)
def test_validacoes_de_campo(banco_falso, campo, valor):
    r = cliente.post("/api/v1/agendamentos", data=form(**{campo: valor}))
    assert r.status_code == 422, r.text
    assert campo in r.json()["erro"]["campos"]


def test_campo_faltando_formato_do_contrato(banco_falso):
    dados = form()
    del dados["nome"]
    r = cliente.post("/api/v1/agendamentos", data=dados)
    assert r.status_code == 422
    assert r.json() == {"erro": {"codigo": "VALIDACAO", "mensagem": "Confira os dados", "campos": {"nome": "Campo obrigatório"}}}


def test_horario_confirmado_gera_409(banco_falso):
    from datetime import time

    banco_falso["confirmados"].add((1, date.fromisoformat(AMANHA), time(14, 30)))
    r = cliente.post("/api/v1/agendamentos", data=form())
    assert r.status_code == 409


def test_falha_no_banco_remove_arquivos_e_nao_vaza_erro(banco_falso):
    banco_falso["falhar_arquivo"] = True
    r = cliente.post("/api/v1/agendamentos", data=form(), files={"referencias": ("a.png", imagem_png(), "image/png")})
    assert r.status_code == 500
    assert "falha simulada" not in r.text
    assert arquivos_dirs(banco_falso["pasta"]) == []


def test_armazenamento_bloqueia_path_traversal(tmp_path):
    from app.storage.local import ArmazenamentoLocal

    arm = ArmazenamentoLocal(tmp_path / "storage")
    with pytest.raises(ValueError):
        arm.caminho("../../etc/passwd")
