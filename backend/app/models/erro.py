"""Modelo do erro só para aparecer na documentação (/docs)."""
from pydantic import BaseModel


class DetalheErro(BaseModel):
    codigo: str
    mensagem: str
    campos: dict[str, str] | None = None


class RespostaErro(BaseModel):
    erro: DetalheErro
