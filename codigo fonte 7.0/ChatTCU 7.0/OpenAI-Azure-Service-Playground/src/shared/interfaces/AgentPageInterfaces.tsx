import { EChunkStatusType, EChunkResponseType, ETipoDocumentoEquivalente } from '../enums/AgentPageEnums'

/**
 * Essa Interface representa os tipos de status possíveis
 * ela é o espelho do enum ChunkResponseTypeEnum do backend do CHATTCU
 *
 * obs: em caso de mudança precisar mudar no back também para respeitar o contrato
 */
export interface IChunkResponse {
    type_msg: EChunkResponseType
    node_name: string
    status_node: EChunkStatusType
    content: string
}

export interface IDocumentoVotePartProcess {
    codigo: number
    numero_ordem_peca: number
    tipo_documento: string
    assunto: string
    data_hora_juntada: string
    quantidade_paginas: number
    codigo_confidencialidade: number
    confidencialidade: string
    link_documento: string
    checked: boolean | false
    selecionado: boolean | false
    tipo_documento_equivalente: ETipoDocumentoEquivalente | ''
    is_searched_part?: boolean | false
}

/**
 * É submetida no content_object do ICommandRequest
 *
 * @argument content_data (List[dict]): content_data necessita ser um dict,
 *         será validado pela respectiva classe dinâmica de commando
 * @argument autor: str por mais que o cliente envie, sempre é sobreescrito pelo autor do DecodedToken
 */
export interface IComponentConfig {
    chat_id: string
    agent_id: string
    component_name: string
    thread_id?: string
    content_data: any
}

/**
 * É o objeto que vem da requisição ao enpoint command do agente
 *
 * Args:
 *     command (str): Comando que será executado ex.: "part_process_upsert_command"
 *     content_object (dict): Objeto que será manipulado pelo comando
 */
export interface ICommandRequest {
    command: string
    content_object: IComponentConfig
}
