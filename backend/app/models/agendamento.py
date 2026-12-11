import re
from datetime import date, time
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

RE_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_HORARIO = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
RE_E164 = re.compile(r"^\+[1-9]\d{7,14}$")


class StatusAgendamento(str, Enum):
    PENDENTE = "pendente"
    CONFIRMADO = "confirmado"
    RECUSADO = "recusado"
    CANCELADO = "cancelado"
    CONCLUIDO = "concluido"


class SolicitacaoAgendamento(BaseModel):
    """Campos de texto do formulário público (POST /agendamentos).

    Aqui ficam as regras de formato. As regras que dependem da data atual ou do
    banco (idade, data no passado, tatuador existente) ficam no serviço.
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    nome: str = Field(min_length=3, max_length=120)
    whatsapp: str
    data_nascimento: date
    tatuador_id: int = Field(gt=0)
    data: date
    horario: time
    descricao: str = Field(min_length=10, max_length=2000)

    @field_validator("nome")
    @classmethod
    def _nome(cls, valor: str) -> str:
        valor = " ".join(valor.split())
        if not any(c.isalpha() for c in valor):
            raise ValueError("Informe um nome válido")
        return valor

    @field_validator("whatsapp", mode="before")
    @classmethod
    def _whatsapp(cls, valor):
        if not isinstance(valor, str):
            raise ValueError("Informe o WhatsApp")
        limpo = re.sub(r"[\s\-().]", "", valor)
        if not RE_E164.fullmatch(limpo):
            raise ValueError("Use o formato internacional, ex.: +5584999998888")
        return limpo

    @field_validator("data_nascimento", "data", mode="before")
    @classmethod
    def _formato_data(cls, valor):
        if isinstance(valor, str) and not RE_DATA.fullmatch(valor.strip()):
            raise ValueError("Data inválida; use AAAA-MM-DD")
        return valor

    @field_validator("horario", mode="before")
    @classmethod
    def _formato_horario(cls, valor):
        if isinstance(valor, str) and not RE_HORARIO.fullmatch(valor.strip()):
            raise ValueError("Horário inválido; use HH:mm")
        return valor


class AgendamentoCriado(BaseModel):
    id: int
    status: Literal["pendente"] = "pendente"
    mensagem: str
