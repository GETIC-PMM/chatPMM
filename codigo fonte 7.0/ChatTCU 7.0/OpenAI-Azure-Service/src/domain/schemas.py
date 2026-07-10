import base64
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, RootModel, field_validator
from starlette.responses import StreamingResponse

from src.domain.enum.situacao_enums import SituacaoEnum
from src.domain.peca_etcu import PecaEtcu
from src.domain.store import Agente
from src.domain.trecho import Trecho

TYPE_MAP = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "array": List[str],
}


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


# Representa cada propriedade individual dentro do esquema
class PropertyDefinition(StrictBaseModel):
    type: str = Field(
        ...,
        description="Tipo do campo (string, integer, number, boolean, object, array)",
    )
    description: Optional[str] = Field(
        None, description="Descrição para o modelo entender o campo"
    )
    items: Optional[Dict[str, Any]] = Field(
        None, description="Schema dos itens caso type seja 'array'"
    )


# Representa o esquema JSON completo
class OutputSchemaDefinition(StrictBaseModel):
    type: str = Field(
        ..., description="Tipo raiz do esquema (geralmente 'object' ou 'array')"
    )
    properties: Optional[Dict[str, PropertyDefinition]] = Field(
        None, description="Dicionário de campos se type for 'object'"
    )
    items: Optional[Dict[str, Any]] = Field(
        None, description="Definição dos itens caso type seja 'array'"
    )
    required: Optional[List[str]] = Field(
        None, description="Lista de campos obrigatórios"
    )


class ChatGptInput(BaseModel):
    stream: Optional[bool] = Field(
        False, description="Indica se a resposta deve ser transmitida em tempo real"
    )
    prompt_usuario: str = Field(
        ..., description="Texto do prompt fornecido pelo usuário"
    )
    prompt_sistema: Optional[str] = Field(
        None,
        description="Instruções fornecidas ao modelo para orientar seu comportamento e suas respostas",
    )
    arquivos_selecionados: Optional[List[str]] = Field(
        [], description="Lista dos ids de arquivos selecionados"
    )
    arquivos_selecionados_prontos: Optional[List[str]] = Field(
        [], description="Lista dos ids de arquivos já processados"
    )
    tool_selecionada: Optional[str] = Field(
        None,
        description="Identificador da base de conhecimento ou ferramenta selecionada",
    )
    temperature: Optional[float] = Field(
        0,
        description="Controla determinismo: mais próximo de zero = mais determinístico e repetitivo",
    )
    top_p: Optional[float] = Field(
        0.95,
        description="Controla a diversidade da resposta gerada",
    )
    top_documentos: Optional[int] = Field(
        15,
        description="Quantidade de trechos passados para contextualizar o modelo",
    )
    parametro_modelo_llm: Optional[str] = Field(
        None,
        description="Identificador do modelo LLM. Se não informado utiliza o padrão.",
    )
    correlacao_chamada_id: Optional[str] = Field(
        None,
        description="ID de correlação para rastrear a geração de resposta e permitir interrupções.",
    )
    imagens: Optional[List[str]] = Field([], description="Lista de imagens em base64")
    permitir_truncamento: Optional[bool] = Field(
        True, description="Indica se o prompt pode ser truncado"
    )
    thread_id_checkpoint: Optional[str] = Field(
        None,
        description="ID de correlação para rastrear o ponto exato no workflow do agente.",
    )
    metadados: Optional[Dict[str, Any]] = Field(
        None, description="Metadados adicionais para o chat"
    )
    busca_web: Optional[bool] = Field(
        False,
        description="Indica se a funcionalidade de web search deve ser habilitada ou não",
    )
    raciocinio: Optional[bool] = Field(
        True,
        description="Indica se a funcionalidade de raciocínio deve ser habilitada ou não",
    )
    output_schema: Optional[OutputSchemaDefinition] = Field(
        None,
        description="Esquema JSON opcional para forçar a estrutura da resposta do modelo",
    )


class ChatInput(BaseModel):
    stream: Optional[bool] = Field(
        False, description="Indica se a resposta deve ser transmitida em tempo real"
    )
    prompt_usuario: str = Field(
        ..., description="Texto do prompt fornecido pelo usuário"
    )
    prompt_sistema: Optional[str] = Field(
        None,
        description="Instruções fornecidas ao modelo para orientar seu comportamento e suas respostas",
    )
    arquivos_selecionados: Optional[List[str]] = Field(
        [], description="Lista dos ids de arquivos selecionados"
    )
    arquivos_selecionados_prontos: Optional[List[str]] = Field(
        [], description="Lista dos ids de arquivos já processados"
    )
    base_conhecimento_selecionada: Optional[str] = Field(
        None,
        description="Identificador da base de conhecimento ou ferramenta selecionada",
    )
    temperatura: Optional[float] = Field(
        0,
        description="Controla determinismo: mais próximo de zero = mais determinístico e repetitivo",
    )
    top_p: Optional[float] = Field(
        0.95,
        description="Controla a diversidade da resposta gerada",
    )
    quantidade_trechos_contexto: Optional[int] = Field(
        15,
        description="Quantidade de trechos passados para contextualizar o modelo",
    )
    llm: str = Field(
        ...,
        description="Identificador do modelo LLM. Se não informado utiliza o padrão.",
    )
    correlacao_chamada_id: Optional[str] = Field(
        None,
        description="ID de correlação para rastrear a geração de resposta e permitir interrupções.",
    )
    imagens: Optional[List[str]] = Field([], description="Lista de imagens em base64")
    permitir_truncamento: Optional[bool] = Field(
        True, description="Indica se o prompt pode ser truncado"
    )
    metadados: Optional[Dict[str, Any]] = Field(
        None, description="Metadados adicionais para o chat"
    )
    busca_web: Optional[bool] = Field(
        False,
        description="Indica se a funcionalidade de web search deve ser habilitada ou não",
    )
    raciocinio: Optional[bool] = Field(
        True,
        description="Indica se a funcionalidade de raciocínio deve ser habilitada ou não",
    )
    incluir_steps: Optional[bool] = Field(
        False,
        description="Indica se as mensagens de status do workflow do agente devem ser incluídas na resposta",
    )
    estrutura_resposta: Optional[OutputSchemaDefinition] = Field(
        None,
        description="Esquema JSON opcional para forçar a estrutura da resposta do modelo",
    )

    def to_chat_gpt_input(self) -> ChatGptInput:
        return ChatGptInput(
            stream=self.stream,
            prompt_usuario=self.prompt_usuario,
            prompt_sistema=self.prompt_sistema,
            arquivos_selecionados=self.arquivos_selecionados,
            arquivos_selecionados_prontos=self.arquivos_selecionados_prontos,
            tool_selecionada=self.base_conhecimento_selecionada,
            temperature=self.temperatura,
            top_p=self.top_p,
            top_documentos=self.quantidade_trechos_contexto,
            parametro_modelo_llm=self.llm,
            correlacao_chamada_id=self.correlacao_chamada_id,
            imagens=self.imagens,
            permitir_truncamento=self.permitir_truncamento,
            metadados=self.metadados,
            busca_web=self.busca_web,
            raciocinio=self.raciocinio,
            output_schema=self.estrutura_resposta,
        )


class ListaIdsIn(BaseModel):
    ids: List[str]


class AtualizarChatInput(BaseModel):
    titulo: Optional[str] = None
    fixado: Optional[bool] = None
    arquivado: Optional[bool] = None


class AutenticacaoSigaIn(BaseModel):
    login: str
    senha: str


class AutenticacaoSigaOut(BaseModel):
    tokenJwt: str
    refreshToken: str
    userFingerPrint: str


class AutenticacaoOut(BaseModel):
    userFingerPrint: str


class ResponsePadrao(BaseModel):
    status: int
    mensagem: str


class ResponseErroPadrao(BaseModel):
    status: int
    mensagemErro: str


class ResponseException(BaseModel):
    detail: str


class ChatTokenResponse(BaseModel):
    completion_tokens: int = 0
    prompt_tokens: int = 0
    total_tokens: int = 0
    reasoning_tokens: int = 0


class ChatLLMResponse(BaseModel):
    chat_id: str
    chat_titulo: str
    codigo_prompt: str
    response: Optional[str] = None
    codigo_response: str
    tokens: Optional[ChatTokenResponse] = None  # opcional
    trechos: Optional[List[Trecho]] = None  # opcional
    arquivos_busca: Optional[str] = None  # opcional
    raciocinio: Optional[str] = None  # opcional
    web_search_metadados: Optional[Dict[str, Any]] = None  # opcional


class ChatResponse(BaseModel):
    chat_id: str
    chat_titulo: str
    codigo_prompt: str
    resposta: Optional[str] = None
    codigo_resposta: str
    tokens: Optional[ChatTokenResponse] = None
    trechos: Optional[List[Trecho]] = []
    arquivos_busca: Optional[str] = None
    raciocinio: Optional[str] = None
    web_search_metadados: Optional[Dict[str, Any]] = None

    def to_chat_llm_response(self) -> ChatLLMResponse:
        return ChatLLMResponse(
            chat_id=self.chat_id,
            chat_titulo=self.chat_titulo,
            codigo_prompt=self.codigo_prompt,
            response=self.resposta,
            codigo_response=self.codigo_resposta,
            tokens=self.tokens,
            trechos=self.trechos,
            arquivos_busca=self.arquivos_busca,
            raciocinio=self.raciocinio,
            web_search_metadados=self.web_search_metadados,
        )


class ReagirInput(BaseModel):
    reacao: str
    conteudo: str
    ofensivo: Optional[bool] = False
    inveridico: Optional[bool] = False
    nao_ajudou: Optional[bool] = False
    outra: Optional[bool] = False
    desatualizado: Optional[bool] = False
    ajudou: Optional[bool] = False
    clara: Optional[bool] = False
    atualizada: Optional[bool] = False
    exata: Optional[bool] = False
    ponto_critico: Optional[bool] = False
    observacoes_ponto_critico: Optional[str] = None
    autoriza_acesso_interacao: Optional[bool] = None


class FeedbackOut(ReagirInput):
    data_envio: Optional[str] = None
    motivo_avaliacao: Optional[str] = None
    autoriza_acesso_interacao: Optional[bool] = None
    resolvido: Optional[bool] = Field(
        default=False, description="Se foi marcado como resolvido"
    )
    motivo_resolucao: Optional[str] = Field(
        default=None, description="Motivo da resolução"
    )
    data_resolucao: Optional[str] = Field(
        default=None, description="Data/hora da resolução"
    )
    melhoria: Optional[bool] = Field(default=False)


class FeedbackUpdateIn(BaseModel):
    """Schema para atualização de feedback (apenas campos editáveis)"""

    situacao: Optional[str] = Field(
        None,
        description="Situação: pendente, verificado, bug, melhoria, arquivado",
    )

    ponto_critico: Optional[bool] = Field(
        None, description="Marcar/desmarcar como ponto crítico"
    )
    observacoes_ponto_critico: Optional[str] = Field(
        None, description="Observações sobre o ponto crítico"
    )
    resolvido: Optional[bool] = Field(
        None, description="Marcar/desmarcar como resolvido"
    )
    motivo_resolucao: Optional[str] = Field(
        None, description="Motivo/descrição da resolução"
    )


class MessageOut(BaseModel):
    feedback: FeedbackOut | str
    codigo: str
    papel: str
    conteudo: str
    favoritado: bool
    editada: Optional[bool] = False
    versao: Optional[int] = 0
    arquivos_busca: str
    arquivos_selecionados: List[str]
    arquivos_selecionados_prontos: List[str]
    trechos: List[Trecho]
    especialista_utilizado: Optional[str] = None
    parametro_modelo_llm: Optional[str] = None
    imagens: Optional[List[str]] = []
    raciocinio: Optional[str] = None
    pecas_processo: Optional[List[PecaEtcu]] = []
    data_envio: Optional[str] = None
    data_atualizacao_base_conhecimento: Optional[str] = None
    web_search_metadados: Optional[Dict[str, Any]] = None


class MessageOutV2(BaseModel):
    avaliacao: FeedbackOut | str
    codigo: str
    papel: str
    conteudo: str
    favoritado: bool
    editada: Optional[bool] = False
    versao: Optional[int] = 0
    arquivos_busca: str
    arquivos_selecionados: List[str]
    arquivos_selecionados_prontos: List[str]
    trechos: List[Trecho]
    especialista_utilizado: Optional[str] = None
    llm: Optional[str] = None
    imagens: Optional[List[str]] = []
    raciocinio: Optional[str] = None
    pecas_processo: Optional[List[PecaEtcu]] = []
    data_envio: Optional[str] = None
    data_atualizacao_base_conhecimento: Optional[str] = None
    web_search_metadados: Optional[Dict[str, Any]] = None

    def to_message_out(self) -> MessageOut:
        return MessageOut(
            feedback=self.avaliacao,
            codigo=self.codigo,
            papel=self.papel,
            conteudo=self.conteudo,
            favoritado=self.favoritado,
            versao=self.versao,
            editada=self.editada,
            arquivos_busca=self.arquivos_busca,
            arquivos_selecionados=self.arquivos_selecionados,
            arquivos_selecionados_prontos=self.arquivos_selecionados_prontos,
            trechos=self.trechos,
            especialista_utilizado=self.especialista_utilizado,
            parametro_modelo_llm=self.llm,
            imagens=self.imagens,
            raciocinio=self.raciocinio,
            pecas_processo=self.pecas_processo,
            data_envio=self.data_envio,
            data_atualizacao_base_conhecimento=self.data_atualizacao_base_conhecimento,
            web_search_metadados=self.web_search_metadados,
        )


class ChatOut(BaseModel):
    id: str
    usuario: str
    titulo: str
    data_ultima_iteracao: Optional[str] = None
    fixado: bool
    arquivado: bool
    mensagens: Optional[List[MessageOut]] = None
    editing: bool = False
    deleting: bool = False
    id_agente: Optional[str] = None
    data_atualizacao_conteudo: Optional[str] = None
    thread_id_checkpoint: Optional[str] = None


class ChatOutV2(BaseModel):
    id: str
    usuario: str
    titulo: str
    data_ultima_iteracao: Optional[str] = None
    fixado: bool
    arquivado: bool
    mensagens: Optional[List[MessageOutV2]] = None
    editado: Optional[bool] = False
    deletado: Optional[bool] = False
    id_agente: Optional[str] = None
    data_atualizacao_conteudo: Optional[str] = None
    thread_id_checkpoint: Optional[str] = None

    def __get_messages_as_messages_out(self) -> List[MessageOut]:
        mensagens_convertidas = []

        if self.mensagens is not None:
            for msg in self.mensagens:
                mensagens_convertidas.append(msg.to_message_out())

            return mensagens_convertidas if len(mensagens_convertidas) > 0 else None

        return None

    def to_chat_out(self) -> ChatOut:
        mensagens_convertidas = self.__get_messages_as_messages_out()

        return ChatOut(
            id=self.id,
            usuario=self.usuario,
            titulo=self.titulo,
            data_ultima_iteracao=self.data_ultima_iteracao,
            fixado=self.fixado,
            arquivado=self.arquivado,
            mensagens=mensagens_convertidas,
            editing=self.editado,
            deleting=self.deletado,
            id_agente=self.id_agente,
            data_atualizacao_conteudo=self.data_atualizacao_conteudo,
            thread_id_checkpoint=self.thread_id_checkpoint,
        )


class ItemSistema(BaseModel):
    id: int | str = None
    nome: str
    usuario: str
    st_removido: bool = False
    id_pasta_pai: int | str = -1
    data_criacao: Optional[str] = None
    st_arquivo: bool = False
    tamanho: Optional[str] = None
    tipo_midia: Optional[str] = None
    yt_link: Optional[str] = None
    nome_blob: Optional[str] = None
    status: Optional[str] = None
    arquivos: Optional[List["ItemSistema"]] = None
    selected: Optional[bool] = False
    show: Optional[bool] = True
    uploaded: Optional[bool] = True
    open: Optional[bool] = False
    total_tokens: Optional[int] = None


class ItemSistemaV2(BaseModel):
    id: Optional[int | str] = None
    nome: str
    usuario: str
    st_removido: bool = False
    id_pasta_pai: int | str = -1
    data_criacao: Optional[str] = None
    st_arquivo: bool = False
    tamanho: Optional[str] = None
    tipo_midia: Optional[str] = None
    yt_link: Optional[str] = None
    nome_blob: Optional[str] = None
    status: Optional[str] = None
    arquivos: Optional[List["ItemSistemaV2"]] = None
    selecionado: Optional[bool] = False
    mostrar: Optional[bool] = True
    carregado: Optional[bool] = True
    aberto: Optional[bool] = False
    total_tokens: Optional[int] = None

    @staticmethod
    def from_item_sistema(item: ItemSistema) -> "ItemSistemaV2":
        arquivos_convertidos = []

        if item.arquivos is not None:
            for itm in item.arquivos:
                arquivos_convertidos.append(ItemSistemaV2.from_item_sistema(itm))

        return ItemSistemaV2(
            id=item.id,
            nome=item.nome,
            usuario=item.usuario,
            st_removido=item.st_removido,
            id_pasta_pai=item.id_pasta_pai,
            data_criacao=item.data_criacao,
            st_arquivo=item.st_arquivo,
            tamanho=item.tamanho,
            tipo_midia=item.tipo_midia,
            yt_link=item.yt_link,
            nome_blob=item.nome_blob,
            status=item.status,
            arquivos=arquivos_convertidos if len(arquivos_convertidos) > 0 else None,
            selecionado=item.selected,
            mostrar=item.show,
            carregado=item.uploaded,
            aberto=item.open,
            total_tokens=item.total_tokens,
        )

    def to_item_sistema(self) -> ItemSistema:
        arquivos_convertidos = []

        if self.arquivos is not None:
            for item in self.arquivos:
                arquivos_convertidos.append(item.to_item_sistema())

        return ItemSistema(
            id=self.id,
            nome=self.nome,
            usuario=self.usuario,
            st_removido=self.st_removido,
            id_pasta_pai=self.id_pasta_pai,
            data_criacao=self.data_criacao,
            st_arquivo=self.st_arquivo,
            tamanho=self.tamanho,
            tipo_midia=self.tipo_midia,
            yt_link=self.yt_link,
            nome_blob=self.nome_blob,
            status=self.status,
            arquivos=arquivos_convertidos if len(arquivos_convertidos) > 0 else None,
            selected=self.selecionado,
            show=self.mostrar,
            uploaded=self.carregado,
            open=self.aberto,
            total_tokens=self.total_tokens,
        )


class ItemSistemaComErro(BaseModel):
    item: "ItemSistema"
    erro: str


class ItemFolderIn(BaseModel):
    nome: str


class AcaoItemFolderEnum(Enum):
    COPIAR = "COPY"
    MOVER = "MOVE"


class ItemFolderInForCopy(BaseModel):
    ids_itens: List[str]
    acao: "AcaoItemFolderEnum"


class DestinatarioOut(BaseModel):
    codigo: str
    nome: str
    denominacao: Optional[str] = None


class CompartilhamentoIn(BaseModel):
    id_chat: str


class CompartilhamentoOut(BaseModel):
    id: str
    chat: ChatOut
    usuario: str
    st_removido: bool
    data_compartilhamento: Optional[str]
    arquivos: Optional[List[str]] = None


class ServicoSegedam(BaseModel):
    cod: int
    descr_nome: str
    texto_publico_alvo: str
    texto_requisitos: str
    texto_como_solicitar: Optional[str]
    texto_palavras_chave: Optional[str]
    texto_etapas: str
    texto_o_que_e: str
    descr_categoria: str
    descr_subcategoria: str
    descr_unidade_responsavel: Optional[str]
    link_sistema: Optional[str]
    nome_sistema: Optional[str]


class ServicoSegedamList(RootModel):
    root: list["ServicoSegedam"] = Field(min_length=1)


class PaginatedChatsResponse(BaseModel):
    chats: List[ChatOut]
    total: int


class PaginatedAgenteResponse(BaseModel):
    agentes: List[Agente]
    total: int


class FiltrosChat(BaseModel):
    fixados: Optional[bool] = None
    arquivados: Optional[bool] = None
    page: Optional[int] = None
    per_page: Optional[int] = None
    searchText: Optional[str] = None


class FiltrosChatV2(BaseModel):
    fixados: Optional[bool] = None
    arquivados: Optional[bool] = None
    pagina: Optional[int] = None
    por_pagina: Optional[int] = None
    texto_pesquisa: Optional[str] = None

    def to_filtros_chat(self) -> FiltrosChat:
        return FiltrosChat(
            fixados=self.fixados,
            arquivados=self.arquivados,
            page=self.pagina,
            per_page=self.por_pagina,
            searchText=self.texto_pesquisa,
        )


class FiltrosAgentes(BaseModel):
    categoria: Optional[str] = None
    page: Optional[int] = None
    per_page: Optional[int] = None
    usuario_logado: Optional[str] = None
    search_text: Optional[str] = None


class FiltrosAgentesV2(BaseModel):
    categoria: Optional[str] = None
    pagina: Optional[int] = None
    por_pagina: Optional[int] = None
    usuario_logado: Optional[str] = None
    texto_pesquisa: Optional[str] = None

    def to_filtros_agentes(self) -> FiltrosAgentes:
        return FiltrosAgentes(
            categoria=self.categoria,
            page=self.pagina,
            per_page=self.por_pagina,
            usuario_logado=self.usuario_logado,
            search_text=self.texto_pesquisa,
        )


class InOutputModelOut(BaseModel):
    text: Optional[bool] = None
    image: Optional[bool] = None
    audio: Optional[bool] = None
    video: Optional[bool] = None


class InOutputModelOutV2(BaseModel):
    texto: Optional[bool] = None
    imagem: Optional[bool] = None
    audio: Optional[bool] = None
    video: Optional[bool] = None

    def to_in_output_model_out(self) -> InOutputModelOut:
        return InOutputModelOut(
            text=self.texto,
            image=self.imagem,
            audio=self.audio,
            video=self.video,
        )


class ModelOut(BaseModel):
    name: Optional[str] = None
    display_name: Optional[str] = None
    deployment_name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    fornecedora: Optional[str] = None
    is_beta: bool
    legado: Optional[bool] = False
    max_words: int
    max_input_tokens: int
    max_output_tokens: int
    stream_support: Optional[bool] = None
    reasoning_support: Optional[bool] = None
    output_reasoning: Optional[bool] = None
    inputs: Optional[InOutputModelOut] = None
    outputs: Optional[InOutputModelOut] = None
    web_search_support: Optional[bool] = None
    posicao: Optional[int] = 0


class ModelOutV2(BaseModel):
    nome: str
    nome_exibicao: Optional[str] = None
    descricao: Optional[str] = None
    icone: Optional[str] = None
    fornecedora: Optional[str] = None
    em_teste: bool
    legado: Optional[bool] = False
    quantidade_maxima_palavras: int
    quantidade_maxima_tokens_entrada: int
    quantidade_maxima_tokens_saida: int
    suporte_stream: Optional[bool] = None
    suporte_raciocinio: Optional[bool] = None
    saida_raciocinio: Optional[bool] = None
    entrada: Optional[InOutputModelOutV2] = None
    saida: Optional[InOutputModelOutV2] = None
    suporte_busca_web: Optional[bool] = None
    posicao: Optional[int] = 0

    def to_model_out(self) -> ModelOut:
        return ModelOut(
            name=self.nome,
            display_name=self.nome_exibicao,
            description=self.descricao,
            icon=self.icone,
            fornecedora=self.fornecedora,
            is_beta=self.em_teste,
            legado=self.legado,
            max_words=self.quantidade_maxima_palavras,
            max_input_tokens=self.quantidade_maxima_tokens_entrada,
            max_output_tokens=self.quantidade_maxima_tokens_saida,
            stream_support=self.suporte_stream,
            reasoning_support=self.suporte_raciocinio,
            output_reasoning=self.saida_raciocinio,
            web_search_support=self.suporte_busca_web,
            inputs=(
                self.entrada.to_in_output_model_out()
                if self.entrada is not None
                else InOutputModelOut()
            ),
            outputs=(
                self.saida.to_in_output_model_out()
                if self.saida is not None
                else InOutputModelOut()
            ),
            posicao=self.posicao,
        )


class GabiResponse(BaseModel):
    transcript: Optional[str] = None
    summary: Optional[str] = None
    itens_filenames: Optional[List[str]] = None


class GabiResponseV2(BaseModel):
    transcricao: Optional[str] = None
    sumario: Optional[str] = None
    nomes_arquivos: Optional[List[str]] = None

    @staticmethod
    def from_gabi_response(gabi_response: GabiResponse) -> "GabiResponseV2":
        return GabiResponseV2(
            transcricao=gabi_response.transcript,
            sumario=gabi_response.summary,
            nomes_arquivos=gabi_response.itens_filenames,
        )

    def to_gabi_response(self) -> GabiResponse:
        return GabiResponse(
            transcript=self.transcricao,
            summary=self.sumario,
            itens_filenames=self.nomes_arquivos,
        )


class UploadLinkIn(BaseModel):
    link: str


class ImageBase64Out(BaseModel):
    imagem_base64: str | None


# ==================== SCHEMAS DE TEMA ====================
class UserThemeIn(BaseModel):
    theme: str = Field(..., pattern="^(dark|light)$", description="Tema do usuário")


class UserThemeOut(BaseModel):
    theme: str
    user_id: str


# ==================== SCHEMAS DE PREFERÊNCIAS ====================
class UserPreferencesIn(BaseModel):
    theme: Optional[str] = Field(
        None, pattern="^(dark|light)$", description="Tema da aplicação"
    )
    language: Optional[str] = Field(None, description="Idioma da aplicação")
    notifications: Optional[bool] = Field(None, description="Notificações ativadas")

    prompt_sistema: Optional[str] = Field(
        None,
        description="Instruções fornecidas para o modelo para orientar seu comportamento e suas respostas",
    )
    temperature: Optional[float] = Field(
        None,
        ge=0.0,
        le=2.0,
        description="Controla determinismo: mais próximo de zero = mais determinístico e repetitivo",
    )
    trechos_contextualizacao: Optional[int] = Field(
        None,
        ge=15,
        le=30,
        description="Quantidade de trechos passados para contextualizar o modelo",
    )
    llm_padrao: Optional[str] = Field(
        None,
        description="Modelo LLM preferido do usuário.",
    )
    viu_onboarding: Optional[bool] = Field(
        None,
        description="Indica se o usuário já visualizou o onboarding",
    )


class UserPreferencesOut(BaseModel):
    user_id: str
    theme: str = "light"
    language: str = "pt-BR"
    notifications: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    llm_padrao: str = "GPT-4o"

    prompt_sistema: Optional[str] = None
    temperature: float = 0.0
    trechos_contextualizacao: int = 15
    viu_onboarding: bool = False


# ==================== SCHEMAS DE PROMPTS ====================


class PromptCreateIn(BaseModel):
    """Schema para criação de prompt"""

    titulo: str = Field(
        ..., min_length=1, max_length=200, description="Título do prompt"
    )
    descricao: str = Field(
        ..., min_length=1, max_length=500, description="Descrição do prompt"
    )
    conteudo: str = Field(..., min_length=1, description="Conteúdo do prompt")
    publico: bool = Field(default=True, description="Se o prompt é público ou privado")
    categoria: Optional[str] = Field(
        default="Geral", max_length=100, description="Categoria do prompt"
    )
    tags: Optional[List[str]] = Field(
        default_factory=list, description="Tags do prompt"
    )


class PromptUpdateIn(BaseModel):
    """Schema para atualização de prompt"""

    titulo: Optional[str] = Field(None, min_length=1, max_length=200)
    descricao: Optional[str] = Field(None, min_length=1, max_length=500)
    conteudo: Optional[str] = Field(None, min_length=1)
    publico: Optional[bool] = None
    categoria: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = None


class PromptOut(BaseModel):
    """Schema de resposta para prompt"""

    id: str
    titulo: str
    descricao: str
    conteudo: str
    publico: bool
    categoria: str
    tags: List[str]
    autor_id: str
    autor_nome: Optional[str] = None
    data_criacao: str
    data_atualizacao: str
    contador_uso: int = Field(default=0)
    ultima_utilizacao: Optional[str] = None
    isFavorito: bool = Field(
        default=False,
        description="Indica se o prompt está favoritado pelo usuário atual",
    )


class PromptListOut(BaseModel):
    """Schema para listagem paginada de prompts"""

    prompts: List[PromptOut]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int


class FiltrosPrompt(BaseModel):
    """Filtros para busca de prompts"""

    texto_pesquisa: Optional[str] = Field(
        None, description="Busca por título, descrição ou conteúdo"
    )
    categoria: Optional[str] = Field(None, description="Filtrar por categoria")
    tags: Optional[List[str]] = Field(None, description="Filtrar por tags")
    publico: Optional[bool] = Field(None, description="Filtrar por visibilidade")
    meus_prompts: Optional[bool] = Field(
        False, description="Apenas prompts do usuário logado"
    )
    pagina: Optional[int] = Field(1, ge=1, description="Número da página")
    por_pagina: Optional[int] = Field(20, ge=1, le=100, description="Itens por página")
    ordenar_por: str = Field(default="data_criacao", description="Campo para ordenação")
    ordem: str = Field(default="desc", description="Ordem (asc/desc)")


class PromptUsoIn(BaseModel):
    """Schema para registrar uso de prompt"""

    prompt_id: str = Field(..., description="ID do prompt utilizado")


class PromptFavoritarInput(BaseModel):
    """Schema para favoritar/desfavoritar prompt"""

    isFavoritar: bool = Field(
        ..., description="True para favoritar, False para desfavoritar"
    )


class TipoSolicitacaoEnum(Enum):
    PROBLEMA = "problema"
    RECURSO = "recurso"
    ELOGIO = "elogio"


class StatusSolicitacaoEnum(Enum):
    ABERTO = "aberto"
    EM_ANDAMENTO = "em_andamento"
    AGUARDANDO_USUARIO = "aguardando_usuario"
    RESOLVIDO = "resolvido"
    FECHADO = "fechado"


class PrioridadeSolicitacaoEnum(Enum):
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"
    URGENTE = "urgente"


class SolicitacaoCreateIn(BaseModel):
    """Schema para criação de solicitação (Compatível com JSON)"""

    tipo: str = Field(
        ..., description="Tipo da solicitação: problema, recurso ou elogio"
    )
    descricao: str = Field(
        ...,
        min_length=10,
        max_length=5000,
        description="Descrição detalhada da solicitação",
    )
    arquivos: Optional[List[str]] = Field(
        default_factory=list,
        description="Lista de IDs de arquivos anexados (blobs)",
    )


class SolicitacaoUpdateIn(BaseModel):
    """Schema para atualização de solicitação (usado pela equipe)"""

    is_critical: Optional[bool] = Field(
        None, description="Marcar/desmarcar ponto crítico"
    )
    observacoes_equipe: Optional[str] = Field(
        None, description="Observação interna (Visível apenas à equipe)"
    )
    resolvido: Optional[bool] = Field(
        None, description="Marcar/desmarcar como resolvido"
    )
    melhoria: Optional[bool] = Field(
        None, description="Indica se a solicitação é uma melhoria"
    )
    motivo_resolucao: Optional[str] = Field(
        None, description="Motivo/descrição da resolução"
    )
    resolvido_por: Optional[str] = Field(
        None, description="Nome do usuário que resolveu"
    )
    data_resolucao: Optional[str] = Field(
        None, description="Data e hora da resolução (ISO format)"
    )


class SolicitacaoOut(BaseModel):
    """Schema de resposta para solicitação"""

    id: str
    tipo: str
    descricao: str
    arquivos: List[Union[str, Dict[str, str]]] = Field(default_factory=list)
    usuario_id: str
    usuario_nome: str
    data_criacao: str
    data_atualizacao: Optional[str] = None
    is_critical: bool = Field(
        default=False, description="Indica se a solicitação é um ponto crítico"
    )
    observacoes_equipe: Optional[str] = None
    data_observacao: Optional[str] = None
    resolvido: bool = Field(
        default=False, description="Indica se a solicitação foi resolvida"
    )
    melhoria: bool = Field(
        default=False, description="Indica se a solicitação é uma melhoria"
    )
    motivo_resolucao: Optional[str] = None
    resolvido_por: Optional[str] = None
    data_resolucao: Optional[str] = None
    tem_historico: bool = Field(
        default=False, description="Indica se existem registros no histórico"
    )

    @field_validator("arquivos", mode="before")
    @classmethod
    def normalizar_arquivos(cls, v):
        """Normaliza arquivos de dict para string — compatibilidade com dados antigos no MongoDB."""
        if not v:
            return []
        return [
            a.get("blob_name") or a.get("nome_original") or str(a)
            if isinstance(a, dict)
            else a
            for a in v
        ]


class SolicitacaoListOut(BaseModel):
    """Schema para listagem de solicitações"""

    solicitacoes: List[SolicitacaoOut]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int


class FiltrosSolicitacao(BaseModel):
    """Filtros para busca de solicitações"""

    tipo: Optional[str] = None
    situacao: Optional[SituacaoEnum] = None
    data_inicio: Optional[str] = None
    data_fim: Optional[str] = None
    texto_pesquisa: Optional[str] = None
    pagina: int = Field(default=1, ge=1)
    por_pagina: int = Field(default=20, ge=1, le=100)
    ordenar_por: str = Field(default="data_criacao")
    ordem: str = Field(default="desc")


class EstatisticasSolicitacoesOut(BaseModel):
    """Estatísticas do dashboard"""

    total_solicitacoes: int
    por_tipo: Dict[str, int]


class BlobDownloadEstruturado(BaseModel):
    nome_arquivo: str
    data: bytes


class EstatisticasFeedback(BaseModel):
    total_gostei: int
    total_nao_gostei: int
    motivos_nao_gostei: Dict[str, int]
    motivos_gostei: Dict[str, int]
    outras: int
    pontos_criticos: int


class ItemGraficoMensalFeedback(BaseModel):
    mes: str
    gostei: int
    nao_gostei: int


class DadosGraficoMensalFeedback(BaseModel):
    ano: int
    meses: List[ItemGraficoMensalFeedback]
    total_gostei: int
    total_nao_gostei: int


class ItemListagemFeedback(BaseModel):
    chat_id: str
    usuario: str
    mensagem_id: str
    data_envio: str
    modelo: Optional[str] = None
    feedback: FeedbackOut


class ListagemFeedback(BaseModel):
    feedbacks: List[ItemListagemFeedback]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int


class RespostaImagem(BaseModel):
    imagem_base64: str

    @classmethod
    def preparar_resposta(
        cls, imagem_bytes: bytes, tipo_conteudo: str, nome_arquivo: str = "imagem"
    ) -> StreamingResponse | ImageBase64Out:
        if (
            tipo_conteudo.startswith("image/")
            or tipo_conteudo == "application/octet-stream"
        ):
            extensao = cls.obter_extensao_por_mime_type(tipo_conteudo)
            nome_com_extensao = f"{nome_arquivo}{extensao}"

            return StreamingResponse(
                iter([imagem_bytes]),
                media_type=tipo_conteudo,
                headers={
                    "Content-Disposition": f"inline; filename={nome_com_extensao}"
                },
            )

        elif tipo_conteudo == "application/json":
            imagem_base64 = base64.b64encode(imagem_bytes).decode("utf-8")
            return ImageBase64Out(imagem_base64=imagem_base64)

        else:
            imagem_base64 = base64.b64encode(imagem_bytes).decode("utf-8")
            return ImageBase64Out(imagem_base64=imagem_base64)

    @staticmethod
    def base64_para_bytes(imagem_base64: str) -> bytes:
        if imagem_base64.startswith("data:"):
            imagem_base64 = imagem_base64.split(",", 1)[1]

        return base64.b64decode(imagem_base64)

    @staticmethod
    def obter_extensao_por_mime_type(mime_type: str) -> str:
        mapa_extensoes = {
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/png": ".png",
            "image/gif": ".gif",
            "image/webp": ".webp",
            "image/svg+xml": ".svg",
            "image/bmp": ".bmp",
            "image/tiff": ".tiff",
            "application/octet-stream": ".bin",
        }
        return mapa_extensoes.get(mime_type.lower(), ".bin")


class HistoricoAcaoOut(BaseModel):
    """Schema genérico para item de histórico"""

    id: str
    entidade_tipo: str
    entidade_id: str
    acao: str
    descricao: str
    usuario_nome: str
    data_acao: str
    observacoes_equipe: Optional[str] = None
    motivo_resolucao: Optional[str] = None


class HistoricoOut(BaseModel):
    """Lista de histórico de uma entidade"""

    entidade_tipo: str
    entidade_id: str
    historico: List[HistoricoAcaoOut]


class MetadadosAgenteIn(BaseModel):
    model_config = ConfigDict(extra="allow")

    operacao: Optional[str] = Field(
        default=None,
        description="Operação solicitada ao agente (ex.: indexar, analisar, consultar)",
    )
    origem: Optional[str] = Field(
        default=None,
        description="Origem funcional da chamada",
    )
    correlacao_id: Optional[str] = Field(
        default=None,
        description="ID de correlação da requisição",
    )
    parametros: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Parâmetros livres para o agente",
    )


class EncaminharAgentResponse(BaseModel):
    status: int = Field(..., description="Status global: 1=sucesso, 0=erro")
    mensagem: Optional[str] = Field(
        default=None,
        description="Mensagem resumida da operação",
    )
    resultado: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Payload livre retornado pelo agente",
    )


class SwaggerUIConfig(BaseModel):
    """Configuração de URLs para recursos do Swagger UI."""

    url_js: str = Field(
        default="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
        description="URL do JavaScript do Swagger UI",
    )
    url_css: str = Field(
        default="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
        description="URL do CSS do Swagger UI",
    )
    url_icone: str = Field(
        default="https://fastapi.tiangolo.com/img/favicon.png",
        description="URL do ícone da página (*favicon*)",
    )
    url_preset_autonomo: str = Field(
        default="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-standalone-preset.js",
        description="URL do *preset* autônomo do Swagger UI",
    )
