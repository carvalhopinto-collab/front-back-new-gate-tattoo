from fastapi import APIRouter, Path

from app.models.erro import RespostaErro
from app.models.tatuador import Estilo, TatuadorPublico
from app.services import tatuador_service

router = APIRouter(tags=["Público · Tatuadores"])


@router.get("/tatuadores", response_model=list[TatuadorPublico])
def listar_tatuadores():
    return tatuador_service.listar_tatuadores()


@router.get(
    "/tatuadores/{tatuador_id}",
    response_model=TatuadorPublico,
    responses={404: {"model": RespostaErro}},
)
def detalhar_tatuador(tatuador_id: int = Path(gt=0)):
    return tatuador_service.buscar_tatuador(tatuador_id)


# Rota que já existia no main.py antigo. Não está no contrato v1:
# confirmar com a equipe se continua ou sai.
@router.get("/estilos", response_model=list[Estilo], tags=["Fora do contrato"])
def listar_estilos():
    return tatuador_service.listar_estilos()
