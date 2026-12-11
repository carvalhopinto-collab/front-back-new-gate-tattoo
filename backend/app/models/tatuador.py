from datetime import date

from pydantic import BaseModel, field_validator


class TatuadorPublico(BaseModel):
    id: int
    nome: str
    bio: str | None = None
    foto_url: str | None = None
    especialidades: list[str] = []

    @field_validator("especialidades", mode="before")
    @classmethod
    def _normalizar_especialidades(cls, valor):
        # Aceita text[] do banco ou texto separado por vírgula.
        if valor is None:
            return []
        if isinstance(valor, str):
            return [item.strip() for item in valor.split(",") if item.strip()]
        return valor


class HorariosDisponiveis(BaseModel):
    data: date
    horarios: list[str]


class Estilo(BaseModel):
    id: int
    nome: str
