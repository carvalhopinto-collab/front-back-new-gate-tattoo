from app.core.erros import ErroApi
from app.db.conexao import transacao
from app.models.tatuador import Estilo, TatuadorPublico
from app.repositories import estilo_repo, tatuador_repo


def listar_tatuadores() -> list[TatuadorPublico]:
    with transacao() as conn:
        return [TatuadorPublico.model_validate(linha) for linha in tatuador_repo.listar(conn)]


def buscar_tatuador(tatuador_id: int) -> TatuadorPublico:
    with transacao() as conn:
        linha = tatuador_repo.buscar(conn, tatuador_id)
    if linha is None:
        raise ErroApi(404, "NAO_ENCONTRADO", "Tatuador não encontrado")
    return TatuadorPublico.model_validate(linha)


def listar_estilos() -> list[Estilo]:
    with transacao() as conn:
        return [Estilo.model_validate(linha) for linha in estilo_repo.listar(conn)]
