import { IFile } from '../../shared/interfaces/Folder'
import { AgentModel } from '../../shared/interfaces/AgentModel'
import { IDocumentoVotePartProcess } from '../../shared/interfaces/AgentPageInterfaces'
import { SituacaoType } from 'src/components/sidebar/tickets/situacao-select/SituacaoSelect'

export interface IChat {
    id: string
    titulo?: string
    usuario?: string
    mensagens: IMessageHistory[]
    apagado?: boolean
    fixado?: boolean
    arquivado?: boolean
    deleting?: boolean
    editing?: boolean
    data_criacao?: Date
    data_ultima_iteracao?: Date
    temp_chat_id?: string
    isLoading: boolean
    isStreamActive?: boolean
    numWords?: number
    trechos?: any[]
    arquivos_busca?: string
    especialista_utilizado?: any
    modelo_selecionado?: any
    shared?: boolean
    correlacaoChamadaId?: string
    config?: AgentModel
    id_agente?: string
    pecas_etcu?: IDocumentoVotePartProcess
    data_atualizacao_conteudo?: Date
    thread_id_checkpoint?: string
}

export interface IDestinatario {
    codigo: string
    nome: string
}

export interface ISharedChat {
    id: string
    usuario: string
    st_removido: boolean
    arquivos: IFile[]
    chat: IChat
    data_compartilhamento: Date
    destinatarios: IDestinatario[]
    messages?: IMessageHistory[]
    timestamp?: Date
}

export interface IMessageHistory {
    chat_id?: string
    codigo?: string
    conteudo: string
    imagens?: string[]
    favoritado?: boolean
    feedback?: IFeedback
    papel: 'USER' | 'ASSISTANT' | 'SYSTEM'
    data_envio?: Date
    prompt?: string
    response?: string
    temp_chat_id?: string
    codigo_prompt?: string
    trechos?: any[]
    arquivos_busca?: string
    isStreamActive?: boolean
    arquivos_selecionados?: string[]
    arquivos_selecionados_prontos?: string[]
    tool_selecionada?: string
    modelo_selecionado?: string
    pausedText?: string
    isTyping?: boolean
    especialista_utilizado?: any
    parametro_modelo_llm?: string
    correlacao_chamada_id?: string
    config?: AgentModel
    prompt_sistema?: string
    temperature?: number
    top_documento?: number
    raciocinio?: string
    stream_finalizado?: boolean
    data_atualizacao_base_conhecimento?: string
    is_stream_raciocionio_ativa?: boolean
    steps?: IChunkResponseV2[]
    editada?: boolean
    editado_usuario?: boolean
    data_edicao_usuario?: string
    versao?: number
    web_search_metadados?: any
    usar_raciocinio?: boolean
    usar_busca_web?: boolean
}

export interface IFeedback {
    chat_id: string
    cod_mensagem: string
    reacao: 'LIKED' | 'DISLIKED' | undefined
    conteudo: string
    ofensivo: boolean
    inveridico: boolean
    nao_ajudou: boolean
    desatualizado: boolean
    ajudou: boolean
    clara: boolean
    atualizada: boolean
    exata: boolean
    outra: boolean
    ponto_critico?: boolean
    observacoes_ponto_critico?: string | null
    autoriza_acesso_interacao?: boolean | null
}

export interface IChatUpdate {
    chat_id: string
    novo_nome?: string
}

export interface IStreamResponse {
    temp_chat_id: string
    chat_id: string
    chat_titulo: string
    codigo_prompt: string
    response: string
    codigo_response: string
    arquivos_busca?: string
    trechos?: any[]
    raciocinio?: string
    data_atualizacao_base_conhecimento?: string
}

export interface IStreamResponseError {
    status: number
    message: string
}

export interface Filterchats {
    per_page: number
    page: number
    fixados?: boolean
    searchText?: string
    arquivados?: boolean
}

export interface FilterAgentes {
    per_page: number
    page: number
    categoria?: string
    search_text?: string
}

export interface ITemperature {
    prompt_system: string
    temperature: number
    top_documento: number
}

export interface UserPreferences {
    user_id: string
    theme: 'light' | 'dark'
    language: string
    notifications: boolean
    created_at?: string
    updated_at?: string
    prompt_sistema?: string | null
    temperature: number
    trechos_contextualizacao: number
    llm_padrao: string
    viu_onboarding: boolean
}

export interface PreferencesUpdate {
    theme?: 'light' | 'dark'
    language?: string
    notifications?: boolean
    prompt_sistema?: string | null
    temperature?: number
    trechos_contextualizacao?: number
    llm_padrao?: string
    viu_onboarding?: boolean
}

export interface ChatSettings {
    prompt_sistema: string | null
    temperature: number
    trechos_contextualizacao: number
}

export interface DefaultChatSettings {
    prompt_sistema: null
    temperature: 0
    trechos_contextualizacao: 15
}

export interface IChunkResponseV2 {
    type_msg: 'CHAT_CONTENT' | 'METADATA' | 'CHAT_REASONING' | 'MESSAGE' | 'STEPS'
    node_name: string
    status_node: 'STREAMING' | 'PROCESSING' | 'DONE' | 'ERROR' | 'FULL_RESPONSE'
    content: string
}

export interface IStreamStateV2 {
    temp_chat_id: string
    chat_id: string
    chat_titulo: string
    codigo_prompt: string
    response: string
    codigo_response: string
    arquivos_busca: string
    trechos: any[]
    raciocinio: string
    hasContent: boolean
    hasMetadata: boolean
    steps?: IChunkResponseV2[]
    hasSteps?: boolean
    stream_finalizado?: boolean
    data_atualizacao_base_conhecimento?: string
    web_search_metadados?: any
}

export interface IStreamResponseErrorV2 {
    status: number
    message: string
}

export interface IUploadedFile {
    id: string
    file: Blob
    nome: string
    key?: string
    url?: string
    size: number
    progress?: number
    uploaded: boolean
    error: boolean
    msgError?: string
    selected: boolean
    temp_id?: string
}

export interface IPrompt {
    id: string
    title: string
    description: string
    content: string
    category: string
    isPublic: boolean
    author: string
    authorId?: string
    createdAt: string
    updatedAt?: string
    timesUsed: number
    isFavorito: boolean
    rating?: number
    tags?: string[]
    variables?: string[]
}

export interface IPromptData {
    title: string
    description: string
    content: string
    isPublic: boolean
    category?: string
    tags?: string[]
}

export interface IUpdatePromptData extends Partial<IPromptData> {
    id: string
}

export interface IPromptFilters {
    query: string
    category?: string
    isPublic?: boolean
    isFavorite?: boolean
    authorId?: string
}

export interface IPromptStats {
    total: number
    public: number
    private: number
    favorites: number
    categories: Record<string, number>
}

// ==================== SOLICITAÇÕES ====================

export interface ISolicitacaoArquivo {
    blob_name?: string
    nome_original?: string
    [key: string]: any
}

export interface ISolicitacao {
    id: string
    tipo: string
    descricao: string
    arquivos: (string | ISolicitacaoArquivo)[]
    usuario_id: string
    usuario_nome: string
    data_criacao: string
    data_atualizacao?: string
    is_critical?: boolean
    observacoes_equipe?: string
    data_observacao?: string
    resolvido?: boolean
    melhoria?: boolean
    motivo_resolucao?: string
    resolvido_por?: string
    data_resolucao?: string
    tem_historico?: boolean
}

export interface ISolicitacaoListResponse {
    solicitacoes: ISolicitacao[]
    total: number
    pagina: number
    por_pagina: number
    total_paginas: number
}

export interface ISolicitacaoStats {
    total_solicitacoes: number
    por_tipo: Record<string, number>
}

export interface IFiltrosSolicitacao {
    tipo?: string
    situacao?: SituacaoType
    data_inicio?: string
    data_fim?: string
    texto_pesquisa?: string
    pagina?: number
    por_pagina?: number
    ordenar_por?: string
    ordem?: string
}

export interface ISolicitacaoUpdateData {
    is_critical?: boolean
    observacoes_equipe?: string | null
    resolvido?: boolean
    melhoria?: boolean
    motivo_resolucao?: string
    resolvido_por?: string
    data_resolucao?: string
}

export interface IHistoricoAcao {
    id: string
    entidade_tipo: string
    entidade_id: string
    acao: string
    descricao: string
    usuario_nome: string
    data_acao: string
    motivo_resolucao?: string | null
    observacoes_equipe?: string | null
}

export interface IHistoricoSolicitacao {
    entidade_tipo: string
    entidade_id: string
    historico: IHistoricoAcao[]
}

// ==================== COMENTÁRIOS/AVALIAÇÕES ====================

export interface IComentario {
    id: string
    avaliacao: string
    chatId?: string
    mensagemId?: string
    pontoCritico?: boolean
    observacoesPontoCritico?: string | null
    usuario: string
    data: string
    motivo: string
    comentarios?: string
    is_critical?: boolean
    observacoes_internas?: string
    observacoes_equipe?: string
    acao: string
    tem_historico?: boolean
    resolvido?: boolean
    melhoria?: boolean
    motivo_resolucao?: string
    data_resolucao?: string
    modelo?: string
    autoriza_acesso_interacao?: boolean | null
}

export interface IComentariosListResponse {
    comentarios: IComentario[]
    total: number
    pagina: number
    por_pagina: number
    total_paginas: number
}

export interface IAvaliacaoListResponse {
    feedbacks: IAvaliacao[]
    total: number
    pagina: number
    por_pagina: number
    total_paginas: number
}

export interface IAvaliacaoUpdateData {
    situacao?: 'pendente' | 'verificado' | 'bug' | 'melhoria' | 'arquivado'
    ponto_critico?: boolean
    observacoes_ponto_critico?: string | null
    resolvido?: boolean
    melhoria?: boolean
    motivo_resolucao?: string
}

export interface IFiltrosComentariosBackend {
    reacao?: 'LIKED' | 'DISLIKED'
    motivo?: string
    situacao?: SituacaoType
    texto_pesquisa?: string
    data_inicio?: string
    data_fim?: string
    pagina?: number
    por_pagina?: number
    ordenar_por?: string
    ordem?: 'asc' | 'desc'
    autoriza_acesso_interacao?: boolean | null
}

export interface IGraficoBarraFeedback {
    ano: number
    reacao_filtro: 'LIKED' | 'DISLIKED'
    motivos_liked: Record<string, ItemGraficoBarraFeedback>
    motivos_disliked: Record<string, ItemGraficoBarraFeedback>
}

export interface ItemGraficoBarraFeedback {
    count: number
    descricao: string
}

export interface IAvaliacao {
    chat_id: string
    usuario: string
    mensagem_id: string
    data_envio: string
    modelo: string
    feedback: Feedback
}

export interface Feedback {
    reacao: string
    conteudo: string
    ofensivo: boolean
    invertido: boolean
    nao_ajudou: boolean
    outra: boolean
    desatualizado: boolean
    ajudou: boolean
    clara: boolean
    atualizada: boolean
    exata: boolean
    ponto_critico: boolean
    observacoes_ponto_critico: string | null
    data_envio: string
    motivo_avaliacao: string
}

export interface IAvaliacaoMensalPorMes {
    mes: string
    gostei: number
    nao_gostei: number
}

export interface IAvaliacaoMensalPorAno {
    ano: number
    meses: IAvaliacaoMensalPorMes[]
    total_gostei: number
    total_nao_gostei: number
}

export interface IFiltrosComentarios {
    tipo?: string
    situacao?: SituacaoType
    tipoMotivoAvaliacao?: string
    texto_pesquisa?: string
    data_inicio?: string
    data_fim?: string
    pagina?: number
    por_pagina?: number
    ordenar_por?: string
    ordem?: 'asc' | 'desc'
    autoriza_acesso_interacao?: boolean | null
}

export interface IComentarioUpdateData {
    status?: string
    prioridade?: string
    responsavel_id?: string
    responsavel_nome?: string
    resposta_equipe?: string
    observacoes_internas?: string
    is_critical?: boolean
    observacoes_equipe?: string | null
}

export interface Citation {
    title: string
    url: string
    start_index: number
    end_index: number
}

export interface WebSearchMetadados {
    call: boolean
    queries: string[]
    citations: Citation[]
}
