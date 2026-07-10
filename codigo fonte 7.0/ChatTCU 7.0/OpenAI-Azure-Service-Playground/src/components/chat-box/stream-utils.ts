import {
    IChat,
    IStreamResponse,
    IStreamResponseError,
    IChunkResponseV2,
    IStreamStateV2,
    IStreamResponseErrorV2
} from '../../infrastructure/utils/types'

// ─────────────────────────────────────────────────────────────────────────────
// V1 – estado singleton mantido para retrocompatibilidade com ChatBox (V1)
// ─────────────────────────────────────────────────────────────────────────────

let partialData = ''
let response: (IStreamResponse | IStreamResponseError)[] = []
let currentChat: IChat | null = null

export const parseStreamData = (data: string, updatedChat: IChat): (IStreamResponse | IStreamResponseError)[] => {
    response = []

    // Se o chat atual não existir ou tiver um ID diferente do chat atualizado, reinicie o partialData
    if (!currentChat || updatedChat.id !== currentChat.id) {
        clearPartialData()
    }

    //acumulador
    partialData += data

    // chunks usam '\n\n' como delimitador, que não colide com os \\n dos atributos
    const lista = partialData.split('\n\n')
    lista.forEach(chunk => {
        if (chunk && chunk !== '') {
            try {
                const parsedObject: IStreamResponse | IStreamResponseError = JSON.parse(chunk)
                response.push(parsedObject)
            } catch (error) {
                if (error instanceof SyntaxError) {
                    //console.log('chunk ainda não chegou ao fim, continua no buffer.')
                } else {
                    console.error('Erro diverso:', error)
                }
            }
        }
    })

    // atualiza o partialData para remover o que já foi processado
    // mantém apenas a última parte não processada (incompleta), se existir
    partialData = lista[lista.length - 1]?.trim()
    currentChat = updatedChat
    return response
}

export const clearPartialData = () => {
    partialData = ''
}

// ─────────────────────────────────────────────────────────────────────────────
// Funções puras (sem estado) – reutilizadas internamente pelo factory V2
// ─────────────────────────────────────────────────────────────────────────────

const processSseFormat = (chunk: string): string => {
    let jsonContent = chunk.trim()
    if (jsonContent.startsWith('data: ')) {
        jsonContent = jsonContent.substring(6) // Remove "data: "
    }
    return jsonContent
}

const isValidChunk = (chunk: string): boolean => {
    return !!(chunk && chunk.trim() !== '')
}

const isEmptyJsonContent = (jsonContent: string): boolean => {
    return !jsonContent || jsonContent === ''
}

const createStreamError = (parsedChunk: IChunkResponseV2): IStreamResponseErrorV2 => {
    return {
        status: 0,
        message: parsedChunk.content
    } as IStreamResponseErrorV2
}

const isErrorChunk = (parsedChunk: IChunkResponseV2): boolean => {
    return parsedChunk.type_msg === 'MESSAGE' && parsedChunk.status_node === 'ERROR'
}

// ─────────────────────────────────────────────────────────────────────────────
// V2 – factory com estado isolado por sessão de stream
//
// Cada chamada a createStreamParserV2() retorna uma instância independente com
// seu próprio buffer (partialData) e metadados acumulados. Isso elimina:
//   • Estado singleton compartilhado entre streams concorrentes
//   • Corrupção de buffer em hot-reload ou StrictMode double-invoke
//   • Bug do forEach: chunks incompletos no meio do array eram descartados
//     porque a atribuição a partialData dentro do callback era sobrescrita
//     pela linha após o forEach. Corrigido com for-loop e return antecipado.
// ─────────────────────────────────────────────────────────────────────────────

export interface IStreamParserV2 {
    parseStreamDataV2: (data: string, updatedChat: IChat) => (IStreamStateV2 | IStreamResponseErrorV2)[]
    clearPartialData: () => void
    isStreamDone: () => boolean
}

export const createStreamParserV2 = (): IStreamParserV2 => {
    let partialDataV2 = ''
    let currentChatId: string | null = null
    let streamDoneFlag = false
    let metadata: {
        chat_id?: string
        chat_titulo?: string
        codigo_prompt?: string
        codigo_response?: string
        arquivos_busca?: string
        trechos?: any[]
        stream_finalizado?: boolean
        data_atualizacao_base_conhecimento?: string
        web_search_metadados?: any
    } = {}

    const clearState = (): void => {
        partialDataV2 = ''
        metadata = {}
        currentChatId = null
        streamDoneFlag = false
    }

    const getBaseState = (): Omit<IStreamStateV2, 'response' | 'raciocinio' | 'hasContent'> => ({
        temp_chat_id: '',
        chat_id: metadata.chat_id ?? '',
        chat_titulo: metadata.chat_titulo ?? '',
        codigo_prompt: metadata.codigo_prompt ?? '',
        codigo_response: metadata.codigo_response ?? '',
        arquivos_busca: metadata.arquivos_busca ?? '',
        trechos: metadata.trechos ?? [],
        hasMetadata: Object.keys(metadata).length > 0,
        web_search_metadados: metadata.web_search_metadados
    })

    const updateMetadata = (raw: any): void => {
        if (raw.chat_id) metadata.chat_id = raw.chat_id
        if (raw.chat_titulo) metadata.chat_titulo = raw.chat_titulo
        if (raw.codigo_prompt) metadata.codigo_prompt = raw.codigo_prompt
        if (raw.codigo_response) metadata.codigo_response = raw.codigo_response
        if (raw.arquivos_busca) metadata.arquivos_busca = raw.arquivos_busca
        if (raw.trechos_utilizados) metadata.trechos = raw.trechos_utilizados
        if (raw.stream_finalizado) metadata.stream_finalizado = raw.stream_finalizado
        if (raw.data_atualizacao_base_conhecimento)
            metadata.data_atualizacao_base_conhecimento = raw.data_atualizacao_base_conhecimento
        if (raw.web_search_metadados) metadata.web_search_metadados = raw.web_search_metadados
    }

    const processMetadata = (content: string): IStreamStateV2 | null => {
        try {
            const raw = JSON.parse(content)
            updateMetadata(raw)
            return {
                ...getBaseState(),
                response: '',
                raciocinio: '',
                hasContent: false,
                hasMetadata: true,
                stream_finalizado: metadata.stream_finalizado,
                data_atualizacao_base_conhecimento: metadata.data_atualizacao_base_conhecimento
            }
        } catch (error) {
            console.error('Erro ao processar metadata:', error)
            return null
        }
    }

    const processChunk = (parsedChunk: IChunkResponseV2): IStreamStateV2 | null => {
        switch (parsedChunk.type_msg) {
            case 'CHAT_CONTENT':
                return { ...getBaseState(), response: parsedChunk.content, raciocinio: '', hasContent: true }

            case 'CHAT_REASONING':
                return { ...getBaseState(), response: '', raciocinio: parsedChunk.content, hasContent: false }

            case 'METADATA':
                return processMetadata(parsedChunk.content)

            case 'STEPS':
                return {
                    ...getBaseState(),
                    response: '',
                    raciocinio: '',
                    hasContent: false,
                    hasMetadata: false,
                    steps: [parsedChunk],
                    hasSteps: true
                }

            default:
                return null
        }
    }

    const parseStreamDataV2 = (data: string, updatedChat: IChat): (IStreamStateV2 | IStreamResponseErrorV2)[] => {
        const results: (IStreamStateV2 | IStreamResponseErrorV2)[] = []

        // Reinicia o estado se o chat mudou
        if (updatedChat.id !== currentChatId) {
            clearState()
            currentChatId = updatedChat.id
        }

        partialDataV2 += data
        const chunks = partialDataV2.split('\n\n')

        // for-loop com return antecipado em vez de forEach:
        // quando um chunk incompleto (SyntaxError) é encontrado no meio do array,
        // o partialDataV2 é preservado corretamente e os chunks restantes não são perdidos.
        for (let i = 0; i < chunks.length; i++) {
            const chunk = chunks[i]
            if (!isValidChunk(chunk)) continue

            try {
                const jsonContent = processSseFormat(chunk)
                if (isEmptyJsonContent(jsonContent)) continue

                const parsedChunk: IChunkResponseV2 = JSON.parse(jsonContent)

                // Detecta o evento DONE enviado pelo backend (type_msg='MESSAGE', status_node='DONE').
                // O backend pode não fechar imediatamente a conexão HTTP ao enviar esse evento —
                // especialmente em chats existentes (com chat_id). Sem essa detecção, o reader.read()
                // bloquearia indefinidamente, mantendo isStreamActive=true na UI.
                if (parsedChunk.type_msg === 'MESSAGE' && parsedChunk.status_node === 'DONE') {
                    streamDoneFlag = true
                    // Preserva qualquer dado parcial remanescente para possível debug
                    partialDataV2 = chunks.slice(i + 1).join('\n\n')
                    return results
                }

                if (isErrorChunk(parsedChunk)) {
                    results.push(createStreamError(parsedChunk))
                    continue
                }

                const chunkResponse = processChunk(parsedChunk)
                if (chunkResponse) {
                    results.push(chunkResponse)
                }
            } catch (error) {
                if (error instanceof SyntaxError) {
                    // Chunk incompleto: salva os dados restantes no buffer e retorna
                    // o que foi processado até agora, sem sobrescrever ao continuar o loop.
                    partialDataV2 = chunks.slice(i).join('\n\n')
                    return results
                }
                console.error('Erro ao processar chunk V2:', error)
            }
        }

        // Todos os chunks foram processados com sucesso.
        // Mantém apenas o último item (geralmente string vazia ou fragmento parcial).
        partialDataV2 = chunks[chunks.length - 1]?.trim() ?? ''

        return results
    }

    return {
        parseStreamDataV2,
        clearPartialData: clearState,
        isStreamDone: () => streamDoneFlag
    }
}
