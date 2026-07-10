from http.client import BAD_REQUEST

from src.domain.component_config import ComponentConfig
from src.exceptions import BusinessException
from src.infrastructure.lang_graph.command.command import Command
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO
from src.infrastructure.lang_graph.dto.vote_request import DocumentoVotePartProcessDTO
from src.infrastructure.security_tokens import DecodedToken
from src.service import component_config_service
from src.service.documento_service import obter_pecas_processo


class PartProcessGetPartCommand(Command):
    def __init__(
        self,
        component_config_dto: ComponentConfigRequestDTO,
        decoded_token: DecodedToken,
    ):
        self.component_config_dto = component_config_dto
        self.decoded_token = decoded_token

    def _cast_dict_to_component_config(
        self, dict_part_process: dict
    ) -> ComponentConfig:
        return ComponentConfig(**dict_part_process)

    async def execute(self):
        numero_processo, numero_ordem_peca = (
            self._validate_and_parse_to_component_config(self.component_config_dto)
        )

        pecas = await obter_pecas_processo(
            numero_processo=str(numero_processo), token=self.decoded_token.login
        )

        peca_target = next(
            (
                peca
                for peca in pecas
                if int(peca.numero_ordem_peca) == int(numero_ordem_peca)
            ),
            None,
        )

        if peca_target is None:
            raise BusinessException(
                message=f"Não foi encontrada a peça ({numero_ordem_peca}) no processo ({numero_processo})",
                code=BAD_REQUEST,
            )

        # 1 - pegar a configuração do componente salva, onde está a seleção por chat_id, agent_id E component_name
        component_config = await component_config_service.get_component_config_by(
            self.component_config_dto.chat_id,
            self.component_config_dto.agent_id,
            self.component_config_dto.component_name,
        )

        # 2 - verifica se a peça já não está no cache, se sim não add de novo.
        for peca_cache in component_config.cache:
            if peca_cache.get("numero_ordem_peca") == numero_ordem_peca:
                return peca_target

        # 3 - adiciona a peca na lista geral que é cacheada no cosmos
        doc_peca = DocumentoVotePartProcessDTO(**peca_target.model_dump())
        component_config.cache.append(doc_peca.model_dump())

        # 4 - atualizar a configuração do componente no cosmos, no caso a lista das pecas disponíveis que está no cache
        await component_config_service.inserir_ou_atualizar_component_config(
            component_config=component_config, is_cache=True
        )

        return peca_target

    def _validate_and_parse_to_component_config(
        self, component_config_dto: ComponentConfigRequestDTO
    ) -> tuple[str, ComponentConfigRequestDTO]:
        content_data = component_config_dto.content_data

        if content_data and isinstance(content_data, list) and len(content_data) > 0:
            numero_processo = content_data[0].get("numero_processo")
            numero_ordem_peca = content_data[0].get("numero_ordem_peca")

            return numero_processo, numero_ordem_peca

        raise BusinessException(
            message="""Ocorreu um erro ao validar a entrada, certifique-se de que o formato está correto.
            numero_processo e numero_ordem_peca são obrigatórios.""",
            code=BAD_REQUEST,
        )
