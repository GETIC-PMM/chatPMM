/**
 * Essa enum representa os tipos de STATUS possíveis
 * ela é o espelho do enum ChunkStatusTypeEnum do backend do CHATTCU
 *
 * obs: em caso de mudança precisar mudar no back também para respeitar o contrato
 */
export enum EChunkStatusType {
    //steps
    BEGIN = 'BEGIN',
    PROCESSING = 'PROCESSING',
    FOUNDED = 'FOUNDED',
    DONE = 'DONE',

    //message
    ERROR = 'ERROR',
    BUSINESS_ERROR = 'BUSINESS_ERROR',
    INFO = 'INFO',
    WARNING = 'WARNING',
    SUCCESS = 'SUCCESS',

    //chat_content
    STREAMING = 'STREAMING',
    FULL_RESPONSE = 'FULL_RESPONSE',
    RETRY = 'RETRY',
    CANCELLED = 'CANCELLED'
}

/**
 * Essa enum representa os tipos de RESPONSE possíveis
 * ela é o espelho do enum ChunkResponseTypeEnum do backend do CHATTCU
 *
 * obs: em caso de mudança precisar mudar no back também para respeitar o contrato
 */
export enum EChunkResponseType {
    METADATA = 'METADATA',
    CHAT_CONTENT = 'CHAT_CONTENT',
    CHAT_REASONING = 'CHAT_REASONING',
    MESSAGE = 'MESSAGE',
    STEPS = 'STEPS'
}

export enum ETipoDocumentoEquivalente {
    ALEGACAO = 'Alegação',
    INSTRUCAO = 'Instrução',
    PARECER = 'Parecer',
    DESPACHO_ADMISSIBILIDADE = 'Despacho de admissibilidade',
    DECISAO_CONDENATORIA = 'Decisão condenatória',
    EMBARGO_ACORDAO = 'Acórdão',
    EMBARGO_VOTO = 'Voto (Acórdão)',
    EMBARGO_RELATORIO = 'Relatório (Acórdão)',
    EMBARGO_RECURSO = 'Recurso - Inicial',
    OUTRAS_INFORMACOES = 'Outras informações'
}

export const getEntriesTipoDocumentoEqByTipoGeracao = (tipoGeracao: string) => {
    if (tipoGeracao === 'EMBARGO_ACORDAO') {
        return Object.entries(ETipoDocumentoEquivalente).filter(
            ([key]) =>
                key === 'EMBARGO_ACORDAO' ||
                key === 'EMBARGO_VOTO' ||
                key === 'EMBARGO_RELATORIO' ||
                key === 'EMBARGO_RECURSO'
        )
    } else if (tipoGeracao === 'ACORDO') {
        return Object.entries(ETipoDocumentoEquivalente).filter(([key]) => key === 'INSTRUCAO' || key === 'PARECER')
    } else {
        return Object.entries(ETipoDocumentoEquivalente).filter(
            ([key]) =>
                key !== 'EMBARGO_ACORDAO' &&
                key !== 'EMBARGO_VOTO' &&
                key !== 'EMBARGO_RELATORIO' &&
                key !== 'EMBARGO_RECURSO'
        )
    }
}

export const ETipoDocumentoEquivalenteUtils = {
    ...ETipoDocumentoEquivalente,
    getKeyByValue: (value: string): keyof typeof ETipoDocumentoEquivalente | '' => {
        return Object.keys(ETipoDocumentoEquivalente).find(
            key => ETipoDocumentoEquivalente[key as keyof typeof ETipoDocumentoEquivalente] === value
        ) as keyof typeof ETipoDocumentoEquivalente | ''
    },

    isKeyInETipoDocumentoEquivalente: (key: string): boolean => {
        return Object.keys(ETipoDocumentoEquivalente).includes(key as ETipoDocumentoEquivalente)
    }
}
