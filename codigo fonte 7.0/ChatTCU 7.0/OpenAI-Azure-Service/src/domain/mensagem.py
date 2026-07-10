import logging
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from src.domain.peca_etcu import PecaEtcu
from src.domain.schemas import MessageOut

from .feedback import Feedback, elastic_para_feedback, elastic_para_feedback_dict
from .nome_indice_enum import NomeIndiceEnum
from .papel_enum import PapelEnum
from .tipo_busca_enum import TipoBuscaEnum
from .trecho import Trecho, elastic_para_trecho

logger = logging.getLogger(__name__)


async def create_trechos(dado):
    trechos = []
    if "trechos" in dado and len(dado["trechos"]) > 0:
        for trecho in dado["trechos"]:
            trechos.append(elastic_para_trecho(trecho))

    return trechos


def create_pecas_processo(dado):
    pecas_processo = []
    if "pecas_processo" in dado and len(dado["pecas_processo"]) > 0:
        for peca in dado["pecas_processo"]:
            pecas_processo.append(PecaEtcu.elastic_para_peca_etcu(peca))
    return pecas_processo


def get_especialista_utilizado(dado):
    return dado["especialista_utilizado"] if "especialista_utilizado" in dado else None


def get_arquivos_selecionados(dado):
    arqs = (
        [item.strip() for item in str(dado["arquivos_selecionados"]).split(",")]
        if "arquivos_selecionados" in dado
        else []
    )

    # eliminar strings vazias
    arqs = [arq for arq in arqs if arq]

    return arqs


def get_arquivos_selecionados_prontos(dado):
    arqs = (
        [item.strip() for item in str(dado["arquivos_selecionados_prontos"]).split(",")]
        if "arquivos_selecionados_prontos" in dado
        else []
    )

    # eliminar strings vazias
    arqs = [arq for arq in arqs if arq]

    return arqs


def get_web_search(dado):
    if "web_search" in dado and dado["web_search"]:
        web_search_data = dado["web_search"]
        web_search = WebSearchMetadata(
            call=web_search_data.get("busca_na_web", False),
            queries=web_search_data.get("parametros_pesquisa", "").split(", ")
            if web_search_data.get("parametros_pesquisa")
            else [],
            citations=[
                WebSearchCitation(
                    title=ref.get("titulo", ""),
                    url=ref.get("url", ""),
                    start_index=ref.get("posicao_inicial", 0),
                    end_index=ref.get("posicao_final", 0),
                )
                for ref in web_search_data.get("referencias", [])
            ],
            open_pages=web_search_data.get("links_abertos", "").split(", ")
            if web_search_data.get("links_abertos")
            else [],
        )
        return web_search
    return None


def get_imagens(dado):
    imagens = [item["id_imagem"] for item in dado] if dado else []
    return imagens


class WebSearchCitation(BaseModel):
    title: str
    url: str
    start_index: int
    end_index: int


class WebSearchMetadata(BaseModel):
    call: bool
    queries: List[str]
    citations: List[WebSearchCitation]
    open_pages: List[str]


class Mensagem(BaseModel):
    chat_id: Optional[str] = None
    codigo: str
    papel: PapelEnum
    conteudo: str
    data_envio: datetime
    favoritado: bool = False
    editada: Optional[bool] = False
    versao: Optional[int] = 0
    feedback: Optional[Feedback] = None
    parametro_tipo_busca: TipoBuscaEnum | None = None
    parametro_quantidade_trechos_relevantes_busca: int | None = None
    parametro_nome_indice_busca: NomeIndiceEnum | None = None
    parametro_modelo_llm: str | None = None
    parametro_versao_modelo_llm: str | None = None
    arquivos_busca: str | None = None
    arquivos_selecionados: List[str] | None = None
    arquivos_selecionados_prontos: List[str] | None = None
    trechos: list[Trecho] = []
    especialista_utilizado: Optional[str] = None
    imagens: Optional[List[str]] = []
    raciocinio: Optional[str] = None
    pecas_processo: Optional[List[PecaEtcu]] = []
    data_atualizacao_base_conhecimento: str | None = None

    web_search_metadados: Optional[WebSearchMetadata] = None


def elastic_para_mensage(dado) -> Mensagem:
    if dado:
        msg = Mensagem(
            feedback=elastic_para_feedback(dado["feedback"]),
            codigo=dado["codigo"],
            papel=PapelEnum[dado["papel"]],
            data_envio=datetime.strptime(dado["data_envio"], "%Y-%m-%d %H:%M:%S"),
            conteudo=dado["conteudo"],
            favoritado=dado["favoritado"],
            editada=dado.get("editada", False),
            versao=dado.get("versao", 0),
            parametro_tipo_busca=TipoBuscaEnum(dado["parametro_tipo_busca"]),
            parametro_quantidade_trechos_relevantes_busca=dado[
                "parametro_quantidade_trechos_relevantes_busca"
            ],
            parametro_nome_indice_busca=NomeIndiceEnum(
                dado["parametro_nome_indice_busca"]
            ),
            parametro_modelo_llm=dado["parametro_modelo_llm"],
            parametro_versao_modelo_llm=dado["parametro_versao_modelo_llm"],
            arquivos_busca=dado["arquivos_busca"],
            arquivos_selecionados=get_arquivos_selecionados(dado),
            arquivos_selecionados_prontos=get_arquivos_selecionados_prontos(dado),
            trechos=[],
            especialista_utilizado=get_especialista_utilizado(dado),
            imagens=get_imagens(dado["imagens"]) if "imagens" in dado else [],
            raciocinio=dado.get("raciocinio", None),
            pecas_processo=[],
            data_atualizacao_base_conhecimento=dado.get(
                "data_atualizacao_base_conhecimento", None
            ),
            web_search_metadados=get_web_search(dado),
        )
        return msg
    return None


async def elastic_para_mensage_dict(dado) -> MessageOut | None:
    if not dado:
        return None

    async def create_message_out(dado):
        return MessageOut(
            feedback=(
                elastic_para_feedback_dict(dado["feedback"])
                if "feedback" in dado
                else ""
            ),
            codigo=dado["codigo"],
            papel=dado["papel"],
            conteudo=dado["conteudo"],
            favoritado=dado["favoritado"],
            editada=dado.get("editada", False),
            versao=dado.get("versao", 0),
            arquivos_busca=dado["arquivos_busca"] if "arquivos_busca" in dado else "",
            arquivos_selecionados=get_arquivos_selecionados(dado),
            arquivos_selecionados_prontos=get_arquivos_selecionados_prontos(dado),
            trechos=[],
            especialista_utilizado=get_especialista_utilizado(dado),
            parametro_modelo_llm=(
                dado["parametro_modelo_llm"]
                if "parametro_modelo_llm" in dado and dado["parametro_modelo_llm"]
                else None
            ),
            imagens=get_imagens(dado["imagens"]) if "imagens" in dado else [],
            raciocinio=dado.get("raciocinio", None),
            pecas_processo=[],
            data_envio=dado["data_envio"] if "data_envio" in dado else None,
            data_atualizacao_base_conhecimento=(
                dado["data_atualizacao_base_conhecimento"]
                if "data_atualizacao_base_conhecimento" in dado
                else None
            ),
            web_search_metadados=get_web_search(dado).model_dump()
            if "web_search" in dado
            else None,
        )

    msg = await create_message_out(dado)
    msg.trechos = await create_trechos(dado)
    msg.pecas_processo = create_pecas_processo(dado)
    return msg


class MensagemEditadaInput(BaseModel):
    conteudo: str


class MensagemAdapter:
    def __init__(self, msg_out, papel_enum, data_envio_dt, chat_id):
        self.codigo = msg_out.codigo
        self.conteudo = msg_out.conteudo
        self.chat_id = chat_id
        self.papel = papel_enum

        if isinstance(data_envio_dt, str):
            try:
                self.data_envio = datetime.fromisoformat(data_envio_dt)
            except ValueError:
                try:
                    self.data_envio = datetime.strptime(
                        data_envio_dt, "%Y-%m-%d %H:%M:%S"
                    )
                except ValueError:
                    self.data_envio = datetime.now()
        else:
            self.data_envio = data_envio_dt

        self.parametro_tipo_busca = None
        self.parametro_nome_indice_busca = None
        self.parametro_quantidade_trechos_relevantes_busca = None

        self.parametro_modelo_llm = getattr(msg_out, "parametro_modelo_llm", None)
        self.parametro_versao_modelo_llm = getattr(
            msg_out, "parametro_versao_modelo_llm", None
        )
        self.arquivos_busca = getattr(msg_out, "arquivos_busca", "")
        self.arquivos_selecionados = getattr(msg_out, "arquivos_selecionados", []) or []
        self.arquivos_selecionados_prontos = (
            getattr(msg_out, "arquivos_selecionados_prontos", []) or []
        )
        self.trechos = getattr(msg_out, "trechos", []) or []
        self.versao = getattr(msg_out, "versao", 0)
        self.especialista_utilizado = getattr(msg_out, "especialista_utilizado", None)
        self.imagens = getattr(msg_out, "imagens", []) or []
        self.raciocinio = getattr(msg_out, "raciocinio", None)
        self.pecas_processo = getattr(msg_out, "pecas_processo", []) or []
        self.data_atualizacao_base_conhecimento = getattr(
            msg_out, "data_atualizacao_base_conhecimento", None
        )
        self.web_search_metadados = getattr(msg_out, "web_search_metadados", None)
