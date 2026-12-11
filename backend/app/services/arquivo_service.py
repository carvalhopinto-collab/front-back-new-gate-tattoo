"""Validação dos arquivos enviados no formulário público.

O tipo é descoberto pelo CONTEÚDO (assinatura dos primeiros bytes), não pela
extensão nem pelo Content-Type, que o cliente pode falsificar.
"""
import io
from pathlib import PurePosixPath

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.core.config import Settings
from app.core.erros import ErroApi, ErroValidacao
from app.models.arquivo import ArquivoValidado, TipoArquivo

MAX_PIXELS = 40_000_000  # ~ 8000 x 5000; barra "bombas de descompressão"

PERMITIDOS: dict[TipoArquivo, dict[str, str]] = {
    TipoArquivo.REFERENCIA: {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"},
    TipoArquivo.AUTORIZACAO_RESPONSAVEL: {"image/jpeg": "jpg", "image/png": "png", "application/pdf": "pdf"},
}

DESCRICAO_PERMITIDOS = {
    TipoArquivo.REFERENCIA: "JPG, PNG ou WebP",
    TipoArquivo.AUTORIZACAO_RESPONSAVEL: "JPG, PNG ou PDF",
}


def detectar_mime(conteudo: bytes) -> str | None:
    if conteudo.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if conteudo.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(conteudo) >= 12 and conteudo[:4] == b"RIFF" and conteudo[8:12] == b"WEBP":
        return "image/webp"
    if conteudo.startswith(b"%PDF-"):
        return "application/pdf"
    return None


def nome_para_exibicao(nome: str | None) -> str:
    """Nome original limpo, só para mostrar no painel. Nunca é usado como caminho."""
    base = PurePosixPath((nome or "").replace("\\", "/")).name
    base = "".join(c for c in base if c.isprintable()).strip()[:100]
    return base or "arquivo"


def _ler_com_limite(upload: UploadFile, limite: int, campo: str, limite_mb: int) -> bytes:
    upload.file.seek(0)
    conteudo = upload.file.read(limite + 1)
    if len(conteudo) > limite:
        raise ErroApi(413, "ARQUIVO_GRANDE", "Arquivo muito grande", {campo: f"Máximo de {limite_mb} MB por arquivo"})
    return conteudo


def _verificar_imagem(conteudo: bytes, campo: str) -> None:
    try:
        with Image.open(io.BytesIO(conteudo)) as img:
            if img.width * img.height > MAX_PIXELS:
                raise ErroValidacao({campo: "Imagem com resolução grande demais"})
            img.verify()  # confere se a imagem não está corrompida/forjada
    except ErroValidacao:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        raise ErroValidacao({campo: "Imagem corrompida ou inválida"})


def _verificar_pdf(conteudo: bytes, campo: str) -> None:
    if b"%%EOF" not in conteudo[-2048:]:
        raise ErroValidacao({campo: "PDF corrompido ou incompleto"})


def validar_upload(upload: UploadFile, tipo: TipoArquivo, campo: str, settings: Settings) -> ArquivoValidado:
    conteudo = _ler_com_limite(upload, settings.max_tamanho_arquivo_bytes, campo, settings.max_tamanho_arquivo_mb)
    if not conteudo:
        raise ErroValidacao({campo: "Arquivo vazio"})

    mime = detectar_mime(conteudo)
    permitidos = PERMITIDOS[tipo]
    if mime not in permitidos:
        raise ErroApi(
            415,
            "TIPO_NAO_SUPORTADO",
            "Tipo de arquivo não suportado",
            {campo: f"Envie {DESCRICAO_PERMITIDOS[tipo]}"},
        )

    if mime == "application/pdf":
        _verificar_pdf(conteudo, campo)
    else:
        _verificar_imagem(conteudo, campo)

    return ArquivoValidado(
        tipo=tipo,
        nome_original=nome_para_exibicao(upload.filename),
        mime_type=mime,
        extensao=permitidos[mime],
        conteudo=conteudo,
    )
