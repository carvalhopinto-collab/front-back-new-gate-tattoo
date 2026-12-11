"""Erros da API no formato combinado no contrato:

    {"erro": {"codigo": "VALIDACAO", "mensagem": "Confira os dados", "campos": {"data": "Data inválida"}}}

Erros inesperados nunca devolvem a mensagem interna (ex.: erro do PostgreSQL) ao cliente;
ela vai só para o log do servidor.
"""
import logging
from typing import Any, Iterable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("newgate")

CODIGOS_HTTP = {
    400: "REQUISICAO_INVALIDA",
    401: "NAO_AUTENTICADO",
    403: "SEM_PERMISSAO",
    404: "NAO_ENCONTRADO",
    405: "METODO_NAO_PERMITIDO",
    409: "CONFLITO",
    413: "ARQUIVO_GRANDE",
    415: "TIPO_NAO_SUPORTADO",
    422: "VALIDACAO",
    429: "MUITAS_REQUISICOES",
    500: "ERRO_INTERNO",
    502: "FALHA_INTEGRACAO",
}

MENSAGENS_PYDANTIC = {
    "missing": "Campo obrigatório",
    "string_type": "Texto inválido",
    "string_too_short": "Mínimo de {min_length} caracteres",
    "string_too_long": "Máximo de {max_length} caracteres",
    "int_parsing": "Informe um número inteiro",
    "int_type": "Informe um número inteiro",
    "greater_than": "Deve ser maior que {gt}",
    "date_parsing": "Data inválida; use AAAA-MM-DD",
    "date_from_datetime_parsing": "Data inválida; use AAAA-MM-DD",
    "date_type": "Data inválida; use AAAA-MM-DD",
    "time_parsing": "Horário inválido; use HH:mm",
    "time_type": "Horário inválido; use HH:mm",
}


class ErroApi(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str, campos: dict[str, str] | None = None):
        super().__init__(mensagem)
        self.status = status
        self.codigo = codigo
        self.mensagem = mensagem
        self.campos = campos or None


class ErroValidacao(ErroApi):
    def __init__(self, campos: dict[str, str], mensagem: str = "Confira os dados"):
        super().__init__(422, "VALIDACAO", mensagem, campos)


def _mensagem_pydantic(erro: dict[str, Any]) -> str:
    tipo = erro.get("type", "")
    ctx = erro.get("ctx") or {}
    if tipo == "value_error" and "error" in ctx:
        return str(ctx["error"])
    modelo = MENSAGENS_PYDANTIC.get(tipo)
    if modelo:
        try:
            return modelo.format(**ctx)
        except (KeyError, IndexError):
            return modelo
    return str(erro.get("msg", "Valor inválido"))


def campos_de_erros(erros: Iterable[dict[str, Any]]) -> dict[str, str]:
    """Converte a lista de erros do Pydantic/FastAPI em {campo: mensagem}."""
    campos: dict[str, str] = {}
    for erro in erros:
        partes = [str(p) for p in erro.get("loc", ()) if p not in ("body", "query", "path", "form")]
        nome = partes[0] if partes else "requisicao"
        campos.setdefault(nome, _mensagem_pydantic(erro))
    return campos


def resposta_erro(status: int, codigo: str, mensagem: str, campos: dict[str, str] | None = None) -> JSONResponse:
    corpo: dict[str, Any] = {"codigo": codigo, "mensagem": mensagem}
    if campos:
        corpo["campos"] = campos
    return JSONResponse(status_code=status, content={"erro": corpo})


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(ErroApi)
    async def _erro_api(_: Request, exc: ErroApi):
        return resposta_erro(exc.status, exc.codigo, exc.mensagem, exc.campos)

    @app.exception_handler(RequestValidationError)
    async def _erro_validacao(_: Request, exc: RequestValidationError):
        return resposta_erro(422, "VALIDACAO", "Confira os dados", campos_de_erros(exc.errors()))

    @app.exception_handler(StarletteHTTPException)
    async def _erro_http(_: Request, exc: StarletteHTTPException):
        codigo = CODIGOS_HTTP.get(exc.status_code, "ERRO")
        return resposta_erro(exc.status_code, codigo, str(exc.detail))

    @app.exception_handler(Exception)
    async def _erro_inesperado(request: Request, exc: Exception):
        log.exception("Erro não tratado em %s %s", request.method, request.url.path)
        return resposta_erro(500, "ERRO_INTERNO", "Erro interno. Tente novamente mais tarde.")
