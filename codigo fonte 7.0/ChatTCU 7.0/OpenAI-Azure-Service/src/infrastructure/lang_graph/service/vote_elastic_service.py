import logging
import traceback
from datetime import datetime
from http.client import INTERNAL_SERVER_ERROR
from typing import Optional, Tuple

from src.conf.env import get_configs
from src.domain.llm.base.llm_base_elasticsearch import LLMBaseElasticSearch
from src.domain.mensagem import Mensagem
from src.domain.papel_enum import PapelEnum
from src.domain.peca_etcu import PecaEtcu
from src.domain.schemas import ChatGptInput
from src.exceptions import BusinessException
from src.infrastructure.elasticsearch.elasticsearch import ElasticSearch
from src.infrastructure.env import INDICE_ELASTIC
from src.infrastructure.lang_graph.dto.vote_request import VoteRequestDTO
from src.infrastructure.lang_graph.state.vote_states import DocumentoVoto
from src.infrastructure.realtimeaudio.util_realtime import Bcolors
from src.infrastructure.security_tokens import DecodedToken
from src.service import chatgpt_service

logger = logging.getLogger(__name__)

configs = get_configs()


class VoteElasticService:
    """
    Essa classe tem o objetvo de persistir objetos relacionados ao voto, mantendo a compatibilidade
    e fazendo o cast de objetos de diferentes camadas.

        Obs.: Fora usada a herança da classe LLMBaseElasticSearch e não da LLMBaseOperations,
        pois a segunda possui muito métodos que não são utilizados nesse contexto, além de possuir
        alto acoplamento com AgentCore no que tange a (msg0) de prompt.

    """

    def __init__(self) -> None:
        self.message_elastic_search = ElasticSearch(
            configs.ELASTIC_LOGIN.get_secret_value(),
            configs.ELASTIC_PASSWORD.get_secret_value(),
            configs.ELASTIC_URL,
            INDICE_ELASTIC,
        )

    async def create_vote_chat(
        self, vote_request: VoteRequestDTO, token_usr: DecodedToken, app_origem: str
    ) -> Tuple[str, str]:
        """Cria um novo chat com base em um objeto vote_request."""

        try:
            chat_input = self._cast_voterequest_to_chatinput(vote_request)
            tipo_geracao = (
                vote_request.tipo_geracao.lower()
                if vote_request.tipo_geracao
                else "voto"
            )
            chat_id, titulo, _ = await LLMBaseElasticSearch.criar_novo_chat_com_input(
                chat_input, tipo_geracao, token_usr, app_origem
            )
            return chat_id, titulo
        except Exception as e:
            traceback.print_exc()
            logger.error(f"Erro ao criar chat de voto {e}")
            raise BusinessException(
                message=f"Erro ao criar chat de voto {e}", code=INTERNAL_SERVER_ERROR
            )

    async def add_message_to_chat(
        self,
        chat_id: str,
        content: str,
        role: PapelEnum,
        vote_request: VoteRequestDTO,
        raciocionio_content: Optional[str] = None,
    ):
        """Adiciona uma mensagem a um chat. Realizando o cast de objetos."""

        try:
            date_hour = datetime.now()
            index = self._cast_papelenum_to_index(role)
            code_msg = self._gerar_codigo_mensagem(chat_id, date_hour, index)

            msg = Mensagem(
                codigo=code_msg,
                chat_id=chat_id,
                conteudo=content,
                data_envio=date_hour,
                papel=role,
                parametro_modelo_llm=vote_request.parametro_modelo_llm,
                especialista_utilizado=None,
                arquivos_busca="Agente",
                raciocinio=raciocionio_content,
            )

            await LLMBaseElasticSearch.adicionar_mensagem(chat_id, msg)
            return code_msg

        except Exception as e:
            logger.error(f"Erro ao add_message_to_chat de voto {e}")
            raise BusinessException(
                message=f"Erro ao adicionar mensagem ao chat: {e}",
                code=INTERNAL_SERVER_ERROR,
            )

    async def buscar_chat(self, chat_id: str, token_usr: DecodedToken, app_origem: str):
        """Obtém um chat pelo id."""

        chat = await chatgpt_service.buscar_chat(chat_id, token_usr.login, app_origem)

        Bcolors.print_bold_blue(
            f"Chat obtido em VoteElasticService.get_chat_by_id: {chat}"
        )

        return chat

    @staticmethod
    def _cast_voterequest_to_chatinput(vote_request: VoteRequestDTO) -> ChatGptInput:
        """Realiza o cast de VoteRequestDTO para ChatGptInput."""

        return ChatGptInput(
            stream=vote_request.stream,
            prompt_usuario=vote_request.prompt_usuario,
            prompt_sistema=vote_request.prompt_sistema,
            parametro_modelo_llm=vote_request.parametro_modelo_llm,
            correlacao_chamada_id=vote_request.correlacao_chamada_id,
            thread_id_checkpoint=vote_request.thread_id_checkpoint,
            checkpoint_id=vote_request.checkpoint_id,
        )

    @staticmethod
    def _gerar_codigo_mensagem(chat_id, date_hour, index):
        return f"c_{chat_id}_" + f"{date_hour.strftime('%Y%m%d%H%M')}_" + f"{index}"

    @staticmethod
    def _cast_papelenum_to_index(role: PapelEnum) -> int:
        """
        Realiza o cast de PapelEnum para index do arquivo ll_base_operations.py.
        foi retirado dessa classe LLMBaseOperations as referências de índice.
            index = 1 -> msg SYSTEM
            index = 2 -> msg1 USER
            index = 3 -> msg1 ASSISTANT
        """
        match role:
            case PapelEnum.SYSTEM:
                return 1
            case PapelEnum.USER:
                return 2
            case PapelEnum.ASSISTANT:
                return 3
            case _:
                raise ValueError(f"Papel para índice: {role}")

    @staticmethod
    def validate_peace_to_generate_vote(
        peace: list[int], documents: list[DocumentoVoto]
    ):
        if not (2 <= len(peace) <= 3):
            raise BusinessException(
                message="A lista de peças deve ter no mínimo 2 e no máximo 3 itens",
                code=INTERNAL_SERVER_ERROR,
            )
        document_codes = {doc.codigo for doc in documents}
        for p in peace:
            if p not in document_codes:
                raise BusinessException(
                    message=f"Peça de voto com codigo {p} não encontrada nos documentos",
                    code=INTERNAL_SERVER_ERROR,
                )

    @staticmethod
    def get_allegation(documents: list[DocumentoVoto]):
        if len(documents) == 3:
            return f"Considere também as alegações do recorrente:\n {documents[2].conteudo_peca}"

    async def update_message_pecas_processo(
        self,
        chat_id: str,
        message_id: str,
        pecas_processo: list[PecaEtcu],
    ):
        """Atualiza a mensagem X com as peças do ETCU."""

        try:
            if pecas_processo:
                await self.message_elastic_search.atualizar_pecas_processo(
                    chat_id,
                    message_id,
                    [PecaEtcu.peca_etcu_para_dict(peca) for peca in pecas_processo],
                )
                Bcolors.print_bold_blue(
                    f"Mensagem atualizada com sucesso com as peças do ETCU: {message_id}"
                )
                logger.info(
                    f"Mensagem atualizada com sucesso com as peças do ETCU: {message_id}"
                )
            else:
                raise BusinessException(
                    message="Lista de peças do ETCU vazia.",
                    code=INTERNAL_SERVER_ERROR,
                )

        except Exception as e:
            logger.error(f"Erro ao atualizar mensagem com peças do ETCU {e}")
            raise BusinessException(
                message=f"Erro ao atualizar mensagem com peças do ETCU {e}",
                code=INTERNAL_SERVER_ERROR,
            )
