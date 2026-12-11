from datetime import date, datetime

from app.core.config import Settings


def agora_no_estudio(settings: Settings) -> datetime:
    """Data e hora atuais no fuso do estúdio (o servidor pode estar em UTC)."""
    return datetime.now(settings.tz)


def calcular_idade(nascimento: date, referencia: date) -> int:
    aniversario_ainda_nao_chegou = (referencia.month, referencia.day) < (nascimento.month, nascimento.day)
    return referencia.year - nascimento.year - int(aniversario_ainda_nao_chegou)
