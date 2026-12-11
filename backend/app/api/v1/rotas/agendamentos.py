from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.erros import ErroValidacao, campos_de_erros
from app.models.agendamento import AgendamentoCriado, SolicitacaoAgendamento
from app.models.erro import RespostaErro
from app.services import agendamento_service
from app.storage.local import ArmazenamentoLocal, get_armazenamento

router = APIRouter(tags=["Público · Agendamentos"])


@router.post(
    "/agendamentos",
    status_code=201,
    response_model=AgendamentoCriado,
    responses={
        409: {"model": RespostaErro},
        413: {"model": RespostaErro},
        415: {"model": RespostaErro},
        422: {"model": RespostaErro},
    },
)
def criar_agendamento(
    nome: Annotated[str, Form()],
    whatsapp: Annotated[str, Form()],
    data_nascimento: Annotated[str, Form()],
    tatuador_id: Annotated[str, Form()],
    data: Annotated[str, Form()],
    horario: Annotated[str, Form()],
    descricao: Annotated[str, Form()],
    referencias: Annotated[list[UploadFile], File()] = [],
    autorizacao_responsavel: Annotated[UploadFile | None, File()] = None,
    settings: Settings = Depends(get_settings),
    armazenamento: ArmazenamentoLocal = Depends(get_armazenamento),
):
    """Recebe o formulário de solicitação (multipart/form-data). Sem login.

    A rota só traduz HTTP -> serviço. Toda a regra fica em agendamento_service.
    """
    try:
        dados = SolicitacaoAgendamento.model_validate(
            {
                "nome": nome,
                "whatsapp": whatsapp,
                "data_nascimento": data_nascimento,
                "tatuador_id": tatuador_id,
                "data": data,
                "horario": horario,
                "descricao": descricao,
            }
        )
    except ValidationError as exc:
        raise ErroValidacao(campos_de_erros(exc.errors()))

    return agendamento_service.criar_solicitacao(
        dados, referencias, autorizacao_responsavel, settings, armazenamento
    )
