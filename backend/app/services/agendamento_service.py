"""Regras de negócio da solicitação de agendamento (formulário público)."""
from datetime import timedelta

from fastapi import UploadFile

from app.core.config import Settings
from app.core.erros import ErroApi, ErroValidacao
from app.core.tempo import agora_no_estudio, calcular_idade
from app.db.conexao import transacao
from app.models.agendamento import AgendamentoCriado, SolicitacaoAgendamento
from app.models.arquivo import ArquivoValidado, TipoArquivo
from app.repositories import agendamento_repo, arquivo_repo, cliente_repo, tatuador_repo
from app.services.arquivo_service import validar_upload
from app.storage.local import ArmazenamentoLocal

IDADE_MAXIMA_PLAUSIVEL = 120


def _tem_arquivo(upload: UploadFile | None) -> bool:
    # Inputs de arquivo vazios chegam com filename "".
    return upload is not None and bool(upload.filename)


def validar_regras(
    dados: SolicitacaoAgendamento,
    qtd_referencias: int,
    tem_autorizacao: bool,
    settings: Settings,
) -> bool:
    """Valida regras que dependem da data de hoje. Retorna True se o cliente é menor de idade.

    Junta todos os problemas num único erro 422, para o front mostrar tudo de uma vez.
    """
    agora = agora_no_estudio(settings)
    hoje = agora.date()
    erros: dict[str, str] = {}
    menor = False

    # Idade
    if dados.data_nascimento >= hoje:
        erros["data_nascimento"] = "Data de nascimento inválida"
    else:
        idade = calcular_idade(dados.data_nascimento, hoje)
        if idade > IDADE_MAXIMA_PLAUSIVEL:
            erros["data_nascimento"] = "Data de nascimento inválida"
        elif settings.idade_minima and idade < settings.idade_minima:
            erros["data_nascimento"] = f"Idade mínima para agendar: {settings.idade_minima} anos"
        else:
            menor = idade < settings.idade_maioridade
            if menor and not tem_autorizacao:
                erros["autorizacao_responsavel"] = (
                    f"Obrigatória para menores de {settings.idade_maioridade} anos"
                )

    # Data e horário desejados
    if dados.data < hoje:
        erros["data"] = "A data não pode estar no passado"
    elif dados.data > hoje + timedelta(days=settings.max_dias_antecedencia):
        erros["data"] = f"Agende com no máximo {settings.max_dias_antecedencia} dias de antecedência"
    elif dados.data == hoje and dados.horario <= agora.time().replace(tzinfo=None):
        erros["horario"] = "Esse horário já passou"

    # Quantidade de referências
    if qtd_referencias > settings.max_referencias:
        erros["referencias"] = f"Máximo de {settings.max_referencias} imagens de referência"

    if erros:
        raise ErroValidacao(erros)
    return menor


def criar_solicitacao(
    dados: SolicitacaoAgendamento,
    referencias: list[UploadFile],
    autorizacao: UploadFile | None,
    settings: Settings,
    armazenamento: ArmazenamentoLocal,
) -> AgendamentoCriado:
    referencias = [r for r in referencias if _tem_arquivo(r)]
    tem_autorizacao = _tem_arquivo(autorizacao)

    menor = validar_regras(dados, len(referencias), tem_autorizacao, settings)

    # Valida TODOS os arquivos antes de tocar no banco ou no disco.
    arquivos: list[ArquivoValidado] = [
        validar_upload(r, TipoArquivo.REFERENCIA, "referencias", settings) for r in referencias
    ]
    if menor:
        arquivos.append(
            validar_upload(autorizacao, TipoArquivo.AUTORIZACAO_RESPONSAVEL, "autorizacao_responsavel", settings)
        )
    # Se o cliente é maior de idade, uma autorização enviada por engano é descartada
    # (não guardamos documento pessoal sem necessidade).

    chaves_salvas: list[str] = []
    try:
        with transacao() as conn:
            if not tatuador_repo.existe(conn, dados.tatuador_id):
                raise ErroValidacao({"tatuador_id": "Tatuador não encontrado"})

            if agendamento_repo.horario_ja_confirmado(conn, dados.tatuador_id, dados.data, dados.horario):
                raise ErroApi(409, "CONFLITO", "Horário já reservado", {"horario": "Escolha outro horário"})

            # TODO: quando a tabela de disponibilidade existir, conferir aqui se
            # data/horário estão dentro dos períodos do tatuador.

            id_cliente = cliente_repo.criar(conn, dados.nome, dados.data_nascimento, dados.whatsapp)
            id_agendamento = agendamento_repo.criar(
                conn, id_cliente, dados.tatuador_id, dados.data, dados.horario, dados.descricao
            )

            for arquivo in arquivos:
                chave = armazenamento.salvar(arquivo.conteudo, arquivo.tipo.value, arquivo.extensao)
                chaves_salvas.append(chave)
                arquivo_repo.criar(conn, id_agendamento, arquivo, chave)
    except Exception:
        # Se o banco falhou (inclusive no commit), apaga os arquivos já gravados
        # para não sobrar arquivo órfão no disco.
        for chave in chaves_salvas:
            armazenamento.remover(chave)
        raise

    return AgendamentoCriado(
        id=id_agendamento,
        mensagem="Solicitação enviada! O tatuador vai analisar e entrar em contato pelo WhatsApp.",
    )
