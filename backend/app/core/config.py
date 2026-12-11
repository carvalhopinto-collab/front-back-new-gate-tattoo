"""Configurações lidas de variáveis de ambiente (ou do arquivo .env em desenvolvimento).

Nenhuma credencial fica no código. Em produção, defina as variáveis no painel
da hospedagem; o arquivo .env é só para a máquina de cada dev.
"""
import re
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Geral
    ambiente: str = "desenvolvimento"  # desenvolvimento | producao

    # Banco de dados (formato: postgresql://usuario:senha@host:5432/banco)
    database_url: str
    db_schema: str = "newgate"
    db_pool_min: int = Field(1, ge=1)
    db_pool_max: int = Field(10, ge=1)

    # CORS: origens do front-end separadas por vírgula
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Arquivos enviados (fora da pasta do código e nunca servida diretamente)
    storage_dir: Path = Path("storage")
    max_referencias: int = Field(5, ge=0)
    max_tamanho_arquivo_mb: int = Field(5, ge=1)

    # Regras de negócio
    fuso_estudio: str = "America/Fortaleza"
    idade_maioridade: int = 18
    idade_minima: int = 0  # 0 = sem idade mínima; ajuste conforme a política do estúdio
    max_dias_antecedencia: int = 365

    @field_validator("db_schema")
    @classmethod
    def _schema_valido(cls, valor: str) -> str:
        # O nome do schema entra no search_path, então só aceitamos identificadores simples.
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", valor):
            raise ValueError("DB_SCHEMA deve conter apenas letras minúsculas, números e _")
        return valor

    @field_validator("fuso_estudio")
    @classmethod
    def _fuso_valido(cls, valor: str) -> str:
        try:
            ZoneInfo(valor)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Fuso horário desconhecido: {valor}") from exc
        return valor

    @property
    def lista_cors(self) -> list[str]:
        return [origem.strip() for origem in self.cors_origins.split(",") if origem.strip()]

    @property
    def em_producao(self) -> bool:
        return self.ambiente.lower() == "producao"

    @property
    def max_tamanho_arquivo_bytes(self) -> int:
        return self.max_tamanho_arquivo_mb * 1024 * 1024

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.fuso_estudio)


@lru_cache
def get_settings() -> Settings:
    return Settings()
