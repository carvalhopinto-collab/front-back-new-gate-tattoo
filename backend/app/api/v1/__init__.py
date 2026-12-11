"""Junta as rotas da versão 1. Novas áreas (auth, painel do tatuador, arquivos,
conversas) entram aqui como novos arquivos em rotas/."""
from fastapi import APIRouter

from app.api.v1.rotas import agendamentos, tatuadores

router = APIRouter()
router.include_router(tatuadores.router)
router.include_router(agendamentos.router)
