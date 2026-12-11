from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel


class TipoArquivo(str, Enum):
    REFERENCIA = "referencia"
    AUTORIZACAO_RESPONSAVEL = "autorizacao_responsavel"


@dataclass(frozen=True)
class ArquivoValidado:
    """Arquivo que já passou por todas as verificações e pode ser gravado."""

    tipo: TipoArquivo
    nome_original: str  # só para exibição; nunca usado como caminho
    mime_type: str
    extensao: str
    conteudo: bytes

    @property
    def tamanho_bytes(self) -> int:
        return len(self.conteudo)


class Arquivo(BaseModel):
    """Formato de saída do contrato (GET /agendamentos/{id}/arquivos)."""

    id: int
    agendamento_id: int
    nome: str
    tipo: TipoArquivo
    mime_type: str
    tamanho_bytes: int
