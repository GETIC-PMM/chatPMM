import json
import logging
import re
import traceback
from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.mensagem import Mensagem
from src.domain.peca_etcu import PecaEtcu
from src.domain.schemas import ReagirInput
from src.domain.trecho import trecho_para_dict
from src.exceptions import ElasticException
from src.infrastructure.env import FUSO_HORARIO

logger = logging.getLogger(__name__)


class MensagemElasticSearch(ABC):
    @abstractmethod
    async def elasticsearch_query(self, tipo_query, query, req_tipo="get"):
        pass

    @abstractmethod
    async def insert_ou_update_campo(self, id, objeto_dict):
        pass

    async def adicionar_mensagem(self, cod_chat: str, mensagem: Mensagem):
        # trata o conteudo da mensagem removendo tags <sourceschattcu> e </sourceschattcu> e tudo que estiver entre elas
        conteudo = mensagem.conteudo

        # Bcolors.print_bold_orange(mensagem.model_dump_json(indent=4))

        if conteudo and (
            "<sourceschattcu>" in conteudo or "</sourceschattcu>" in conteudo
        ):
            # utilizar o regex para remover tudo que estiver entre as tags <sourceschattcu> e </sourceschattcu> inclusive as tags
            conteudo = re.sub(
                r"<sourceschattcu>.*?</sourceschattcu>", "", conteudo, flags=re.DOTALL
            )
            mensagem.conteudo = conteudo.strip()

        web_search = {
            "busca_na_web": False,
            "links_abertos": "",
            "parametros_pesquisa": "",
            "referencias": [],
        }

        if hasattr(mensagem, "web_search_metadados") and mensagem.web_search_metadados:
            web_search["busca_na_web"] = mensagem.web_search_metadados.call
            web_search["links_abertos"] = ", ".join(
                mensagem.web_search_metadados.open_pages
            )
            web_search["parametros_pesquisa"] = ", ".join(
                mensagem.web_search_metadados.queries
            )
            web_search["referencias"] = [
                {
                    "titulo": ref.title,
                    "url": ref.url,
                    "posicao_inicial": ref.start_index,
                    "posicao_final": ref.end_index,
                }
                for ref in mensagem.web_search_metadados.citations
            ]

        nova_mensagem = {
            "codigo": mensagem.codigo,
            "papel": mensagem.papel.name,
            "conteudo": mensagem.conteudo,
            "data_envio": mensagem.data_envio.strftime("%Y-%m-%d %H:%M:%S"),
            "favoritado": False,
            "editada": False,
            "parametro_tipo_busca": (
                mensagem.parametro_tipo_busca.value
                if mensagem.parametro_tipo_busca
                else None
            ),
            "parametro_nome_indice_busca": (
                (mensagem.parametro_nome_indice_busca.value)
                if mensagem.parametro_nome_indice_busca
                else None
            ),
            "parametro_quantidade_trechos_relevantes_busca": (
                (mensagem.parametro_quantidade_trechos_relevantes_busca)
                if mensagem.parametro_quantidade_trechos_relevantes_busca
                else None
            ),
            "parametro_modelo_llm": mensagem.parametro_modelo_llm,
            "parametro_versao_modelo_llm": mensagem.parametro_versao_modelo_llm,
            "arquivos_busca": (
                mensagem.arquivos_busca if mensagem.arquivos_busca else ""
            ),
            "arquivos_selecionados": (
                ", ".join(mensagem.arquivos_selecionados)
                if mensagem.arquivos_selecionados
                else ""
            ),
            "arquivos_selecionados_prontos": (
                ", ".join(mensagem.arquivos_selecionados_prontos)
                if mensagem.arquivos_selecionados_prontos
                else ""
            ),
            "trechos": (
                [trecho_para_dict(trecho) for trecho in mensagem.trechos]
                if mensagem.trechos and len(mensagem.trechos) > 0
                else []
            ),
            "versao": mensagem.versao if mensagem.versao else 0,
            "feedback": {
                "reacao": "",
                "data_envio": None,
                "conteudo": "",
                "ofensivo": False,
                "inveridico": False,
                "nao_ajudou": False,
                "outra": False,
                "desatualizado": False,
                "ajudou": False,
                "clara": False,
                "atualizada": False,
                "exata": False,
                "ponto_critico": False,
                "observacoes_ponto_critico": None,
            },
            "especialista_utilizado": mensagem.especialista_utilizado,
            "imagens": [{"id_imagem": img} for img in mensagem.imagens],
            "raciocinio": mensagem.raciocinio,
            "pecas_processo": (
                [PecaEtcu.peca_etcu_para_dict(peca) for peca in mensagem.pecas_processo]
                if mensagem.pecas_processo and len(mensagem.pecas_processo) > 0
                else []
            ),
            "data_atualizacao_base_conhecimento": mensagem.data_atualizacao_base_conhecimento,
            "web_search": web_search,
        }

        # Bcolors.print_bold_orange(
        #     f"nova_mensagem: {json.dumps(nova_mensagem, indent=4)}"
        # )

        query = {
            "script": {
                "source": """if (ctx._source.containsKey('mensagens')) {
                    ctx._source.mensagens.add(params.mensagem)
                } else {
                    ctx._source.mensagens = [params.mensagem]
                }""",
                "lang": "painless",
                "params": {"mensagem": nova_mensagem},
            }
        }

        response = await self.elasticsearch_query(
            f"_doc/{cod_chat}/_update", json.dumps(query), req_tipo="post"
        )

        if "result" in response and response["result"] == "updated":
            logger.info(f"Mensagem inserida com sucesso no chat: {cod_chat}")

            await self.insert_ou_update_campo(
                mensagem.chat_id,
                {
                    "chat": {
                        "data_ultima_iteracao": mensagem.data_envio.strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                        "data_atualizacao_conteudo": mensagem.data_envio.strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                    }
                },
            )

            logger.info(f"Data de última iteração atualizada: {cod_chat}")
        else:
            logger.error(f"Falha ao inserir mensagem no chat: {cod_chat}")

            if "error" in response:
                error_message = response["error"]["reason"]

                logger.error(f"Mensagem de erro: {error_message}")

            raise ElasticException("Falha ao inserir mensagem no chat")

    async def adicionar_mensagem_editada(self, cod_chat: str, mensagem: Mensagem):
        conteudo = mensagem.conteudo
        if "<sourceschattcu>" in conteudo or "</sourceschattcu>" in conteudo:
            conteudo = re.sub(
                r"<sourceschattcu>.*?</sourceschattcu>", "", conteudo, flags=re.DOTALL
            )
            mensagem.conteudo = conteudo.strip()

        web_search = {
            "busca_na_web": False,
            "links_abertos": "",
            "parametros_pesquisa": "",
            "referencias": [],
        }
        if isinstance(mensagem.web_search_metadados, dict):
            web_search["busca_na_web"] = mensagem.web_search_metadados.get(
                "call", False
            )
            web_search["links_abertos"] = (
                ", ".join(mensagem.web_search_metadados.get("open_pages", []))
                if mensagem.web_search_metadados.get("open_pages")
                else ""
            )
            web_search["parametros_pesquisa"] = (
                ", ".join(mensagem.web_search_metadados.get("queries", []))
                if mensagem.web_search_metadados.get("queries")
                else ""
            )

            web_search["referencias"] = [
                {
                    "titulo": ref.get("title", ""),
                    "url": ref.get("url", ""),
                    "posicao_inicial": ref.get("start_index", 0),
                    "posicao_final": ref.get("end_index", 0),
                }
                for ref in mensagem.web_search_metadados.get("citations", [])
            ]

        nova_mensagem = {
            "codigo": mensagem.codigo,
            "papel": mensagem.papel.name,
            "conteudo": mensagem.conteudo,
            "data_envio": mensagem.data_envio.strftime("%Y-%m-%d %H:%M:%S"),
            "favoritado": False,
            "editada": False,
            "parametro_tipo_busca": (
                mensagem.parametro_tipo_busca.value
                if mensagem.parametro_tipo_busca
                else None
            ),
            "parametro_nome_indice_busca": (
                (mensagem.parametro_nome_indice_busca.value)
                if mensagem.parametro_nome_indice_busca
                else None
            ),
            "parametro_quantidade_trechos_relevantes_busca": (
                (mensagem.parametro_quantidade_trechos_relevantes_busca)
                if mensagem.parametro_quantidade_trechos_relevantes_busca
                else None
            ),
            "parametro_modelo_llm": mensagem.parametro_modelo_llm,
            "parametro_versao_modelo_llm": mensagem.parametro_versao_modelo_llm,
            "arquivos_busca": (
                mensagem.arquivos_busca if mensagem.arquivos_busca else ""
            ),
            "arquivos_selecionados": (
                ", ".join(mensagem.arquivos_selecionados)
                if mensagem.arquivos_selecionados
                else ""
            ),
            "arquivos_selecionados_prontos": (
                ", ".join(mensagem.arquivos_selecionados_prontos)
                if mensagem.arquivos_selecionados_prontos
                else ""
            ),
            "trechos": (
                [trecho_para_dict(trecho) for trecho in mensagem.trechos]
                if mensagem.trechos and len(mensagem.trechos) > 0
                else []
            ),
            "versao": mensagem.versao if mensagem.versao else 0,
            "feedback": {
                "reacao": "",
                "data_envio": None,
                "conteudo": "",
                "ofensivo": False,
                "inveridico": False,
                "nao_ajudou": False,
                "outra": False,
                "desatualizado": False,
                "ajudou": False,
                "clara": False,
                "atualizada": False,
                "exata": False,
                "ponto_critico": False,
                "observacoes_ponto_critico": None,
            },
            "especialista_utilizado": mensagem.especialista_utilizado,
            "imagens": [{"id_imagem": img} for img in mensagem.imagens],
            "raciocinio": mensagem.raciocinio,
            "pecas_processo": (
                [PecaEtcu.peca_etcu_para_dict(peca) for peca in mensagem.pecas_processo]
                if mensagem.pecas_processo and len(mensagem.pecas_processo) > 0
                else []
            ),
            "data_atualizacao_base_conhecimento": mensagem.data_atualizacao_base_conhecimento,
            "web_search": web_search,
        }

        # Inserção no ponto exato -> logo após a mensagem original no array de mensagens do chat
        query = {
            "script": {
                "source": """
                           if (ctx._source.containsKey('mensagens')) {
                               int indexParaInserir = ctx._source.mensagens.size();
                               String codigoNovo = params.mensagem.codigo;
                               String prefixoNovo = codigoNovo;

                               int vIndex = codigoNovo.lastIndexOf('_v');
                               if (vIndex > 0) {
                                   prefixoNovo = codigoNovo.substring(0, vIndex);
                               }

                               for (int i = 0; i < ctx._source.mensagens.size(); i++) {
                                   String codigoExistente = ctx._source.mensagens[i].codigo;

                                   if (codigoExistente.equals(prefixoNovo) || codigoExistente.startsWith(prefixoNovo + "_v")) {
                                       indexParaInserir = i + 1;
                                   }
                               }
                               ctx._source.mensagens.add(indexParaInserir, params.mensagem);
                           } else {
                               ctx._source.mensagens = [params.mensagem];
                           }
                       """,
                "lang": "painless",
                "params": {"mensagem": nova_mensagem},
            }
        }

        response = await self.elasticsearch_query(
            f"_doc/{cod_chat}/_update", json.dumps(query), req_tipo="post"
        )

        if "result" in response and response["result"] == "updated":
            logger.info(f"Mensagem editada inserida com sucesso no chat: {cod_chat}")

            await self.insert_ou_update_campo(
                mensagem.chat_id,
                {
                    "chat": {
                        "data_ultima_iteracao": mensagem.data_envio.strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                        "data_atualizacao_conteudo": mensagem.data_envio.strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                    }
                },
            )

            logger.info(f"Data de última iteração atualizada: {cod_chat}")

        else:
            logger.error(f"Falha ao inserir mensagem editada no chat: {cod_chat}")

            if "error" in response:
                error_message = response["error"]["reason"]

                logger.error(f"Mensagem de erro: {error_message}")

            raise ElasticException("Falha ao inserir mensagem editada no chat")

    async def adicionar_feedback(
        self, entrada: ReagirInput, chat_id: str, cod_mensagem: str
    ):
        """
        Adiciona feedback a uma mensagem no Elasticsearch.

        IMPORTANTE: Usa booleans nativos do Python (True/False).
        O json.dumps() automaticamente converte para boolean JSON (true/false).
        Não use str().lower() pois converte para STRING "true"/"false".
        """
        novo_feedback = {
            "reacao": entrada.reacao,
            "data_envio": datetime.now(FUSO_HORARIO).strftime("%Y-%m-%d %H:%M:%S"),
            "conteudo": entrada.conteudo,
            "ofensivo": entrada.ofensivo,
            "inveridico": entrada.inveridico,
            "nao_ajudou": entrada.nao_ajudou,
            "desatualizado": entrada.desatualizado,
            "ajudou": entrada.ajudou,
            "clara": entrada.clara,
            "atualizada": entrada.atualizada,
            "exata": entrada.exata,
            "outra": entrada.outra,
            "ponto_critico": entrada.ponto_critico,
            "observacoes_ponto_critico": entrada.observacoes_ponto_critico,
        }

        script = {
            "source": """
                for (int i = 0; i < ctx._source.mensagens.length; i++) {
                    if (ctx._source.mensagens[i].codigo == params.codigo) {
                        ctx._source.mensagens[i].feedback = params.feedback;
                        break;
                    }
                }
            """,
            "lang": "painless",
            "params": {"codigo": cod_mensagem, "feedback": novo_feedback},
        }

        query = {"script": script}

        resultado = await self.elasticsearch_query(
            f"_update/{chat_id}", json.dumps(query), req_tipo="post"
        )

        if "result" in resultado and resultado["result"] == "updated":
            logger.info("Feedback inserido com sucesso.")
        else:
            logger.error(f"Erro ao adicionar feedback à mensagem {cod_mensagem}")

            raise ElasticException(
                f"Erro ao adicionar feedback à mensagem {cod_mensagem}"
            )

    async def marcar_mensagem_como_editada(self, chat_id: str, mensagem_id: str):
        script = {
            "source": """
                for (int i = 0; i < ctx._source.mensagens.length; i++) {
                    if (ctx._source.mensagens[i].codigo == params.codigo) {
                        ctx._source.mensagens[i].editada = params.editada;
                        break;
                    }
                }
            """,
            "lang": "painless",
            "params": {"codigo": mensagem_id, "editada": True},
        }

        query = {"script": script}

        resultado = await self.elasticsearch_query(
            f"_update/{chat_id}", json.dumps(query), req_tipo="post"
        )

        if "result" in resultado and resultado["result"] == "updated":
            logger.info("Mensagem marcada como editada com sucesso.")
        else:
            logger.error(f"Erro ao marcar mensagem {mensagem_id} como editada!")

            raise ElasticException(
                f"Erro ao marcar mensagem {mensagem_id} como editada!"
            )

    async def atualizar_pecas_processo(
        self, chat_id: str, mensagem_id: str, pecas_processo: list
    ):
        try:
            script = {
                "source": """
                       for (int i = 0; i < ctx._source.mensagens.length; i++) {
                           if (ctx._source.mensagens[i].codigo == params.mensagem_id) {
                               ctx._source.mensagens[i].pecas_processo = params.pecas_processo;
                               break;
                           }
                       }
                   """,
                "lang": "painless",
                "params": {
                    "mensagem_id": mensagem_id,
                    "pecas_processo": pecas_processo,
                },
            }

            query = {"script": script}

            # Bcolors.print_bold_red(f"query: {query}")
            # Bcolors.print_bold_blue(f"chat_id: {chat_id}")
            # Bcolors.print_bold_green(f"mensagem_id: {mensagem_id}")
            # Bcolors.print_bold_blue(f"pecas_processo: {pecas_processo}")

            resultado = await self.elasticsearch_query(
                f"_update/{chat_id}?retry_on_conflict=5",
                json.dumps(query),
                req_tipo="post",
            )
            status_sucesso = ["updated", "noop"]
            if "result" in resultado and resultado["result"] in status_sucesso:
                logger.info(
                    f"Pecas processo atualizadas com sucesso para a mensagem {mensagem_id}."
                )
            else:
                logger.error(
                    f"Erro ao atualizar pecas processo para a mensagem {mensagem_id}. Detalhes: {resultado}"
                )
                raise ElasticException(
                    f"Erro ao atualizar pecas processo para a mensagem {mensagem_id}."
                )
        except Exception as e:
            traceback.print_exc()
            logger.error(f"Erro ao atualizar pecas processo para a mensagem {e}.")
            raise e


class MensagemElasticSearchImpl(MensagemElasticSearch):
    async def elasticsearch_query(self, tipo_query, query, req_tipo="get"):
        pass

    async def insert_ou_update_campo(self, id, objeto_dict):
        pass
