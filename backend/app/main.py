"""Ponto de entrada. Aqui só se monta a aplicação: nada de SQL ou regra de negócio.

Rodar em desenvolvimento (dentro da pasta backend):
    uvicorn app.main:app --reload
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import router as api_v1
from app.core.config import get_settings
from app.core.erros import registrar_handlers
from app.db.conexao import fechar_pool, iniciar_pool
from app.storage.local import get_armazenamento

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def criar_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        iniciar_pool(settings)
        get_armazenamento()  # cria a pasta de armazenamento se não existir
        yield
        fechar_pool()

    app = FastAPI(
        title="Newgate Tattoo API",
        version="1.0.0",
        lifespan=lifespan,
        # Em produção, a documentação interativa fica desligada.
        docs_url=None if settings.em_producao else "/docs",
        redoc_url=None,
        openapi_url=None if settings.em_producao else "/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.lista_cors,
        allow_credentials=False,  # usamos Bearer token no cabeçalho, não cookies
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    registrar_handlers(app)
    app.include_router(api_v1, prefix="/api/v1")
    return app


app = criar_app()
