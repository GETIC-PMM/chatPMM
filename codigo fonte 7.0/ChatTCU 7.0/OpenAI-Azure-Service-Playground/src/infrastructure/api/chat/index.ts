import { Environments } from '../../environments/Environments'
import { IChat, IChatUpdate, IFeedback, IMessageHistory } from '../../utils/types'
import { createAxiosInstance } from '../http'
import { getUserPreferences } from '../user'

export const sendMsgChat = async (prompt: IMessageHistory) => {
    try {
        const preferences = await getUserPreferences()

        const promptSistema = preferences?.prompt_sistema ?? null
        const temperature = preferences?.temperature ?? 0
        const topDocumentos = preferences?.trechos_contextualizacao ?? 15

        const { data } = await createAxiosInstance().then(instance =>
            instance.post(Environments.urlChat, {
                chat_id: prompt.chat_id,
                prompt_usuario: prompt.conteudo,
                prompt_sistema: promptSistema,
                temperature: temperature,
                top_documentos: topDocumentos,
                arquivos_selecionados: prompt.arquivos_selecionados ?? [],
                arquivos_selecionados_prontos: prompt.arquivos_selecionados_prontos ?? [],
                tool_selecionada: prompt.tool_selecionada ?? null,
                parametro_modelo_llm: prompt.parametro_modelo_llm ?? null,
                correlacao_chamada_id: prompt.correlacao_chamada_id ?? null,
                imagens: prompt.imagens ?? [],
                permitir_truncamento: true
            })
        )

        return data
    } catch (error) {
        console.error('Erro ao enviar mensagem:', error)
        throw error
    }
}

export const sendStopChatProcess = async (correlacao_chamada_id?: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlChatStop}/${correlacao_chamada_id}`)
    )
    return data
}

export const listChats = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlChat}/`))
    return data
}

export const listChatsPaginado = async (params: any) => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlChat}/`, { params }))
    return data
}

export const listArchive = async () => {
    const data = await listChatsPaginado({ per_page: 15, page: 1, fixados: false, arquivados: true })
    return data.chats
}

export const listChatMessages = async (chat_id: string) => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlChat}/${chat_id}`))
    return data
}

export const listChatMessagesByFeedback = async (chat_id: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlAvaliacao}/${chat_id}/mensagens`)
    )
    return data
}

export const listAllModels = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlListarModelsChats}`))
    return data
}

export const renameChat = async (chat: IChatUpdate) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlChat}/${chat.chat_id}`, { titulo: chat.novo_nome })
    )
    return data
}

export const apagarChat = async (chat_id: string) => {
    const { data } = await createAxiosInstance().then(instance => instance.delete(`${Environments.urlChat}/${chat_id}`))
    return data
}

export const apagarTodosChatsRecentes = async () => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.delete(`${Environments.urlChat}/bulk-delete/`, {
            data: { fixados: false, arquivados: false }
        })
    )
    return data
}

export const apagarTodosChatsFixados = async () => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.delete(`${Environments.urlChat}/bulk-delete/`, {
            data: { fixados: true, arquivados: false }
        })
    )
    return data
}

export const desafixarTodosChats = async () => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlChat}/bulk-update/`, {
            fixados: true,
            arquivados: false
        })
    )
    return data
}

export const fixarChat = async (chat: IChat) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlChat}/${chat.id}`, { fixado: chat.fixado })
    )
    return data
}

export const archiveChatNew = async (chat: IChat) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlChat}/${chat.id}`, { arquivado: !chat.arquivado })
    )
    return data
}

export const UnArchiveDeleteAll = async () => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlChat}/bulk-update/`, { arquivados: true })
    )
    return data
}

export const editarMensagemAssistente = async (chatId: string, msgId: string, novoConteudo: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`/api/v2/chats/${chatId}/mensagem/${msgId}`, { conteudo: novoConteudo })
    )
    return data
}

export const enviarFeedback = async (feedback: IFeedback) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlChat}/${feedback.chat_id}/mensagem/${feedback.cod_mensagem}/feedback`, {
            reacao: feedback.reacao,
            conteudo: feedback.conteudo,
            ofensivo: feedback.ofensivo,
            inveridico: feedback.inveridico,
            nao_ajudou: feedback.nao_ajudou,
            desatualizado: feedback.desatualizado,
            ajudou: feedback.ajudou,
            clara: feedback.clara,
            atualizada: feedback.atualizada,
            exata: feedback.exata,
            outra: feedback.outra,
            ponto_critico: feedback.ponto_critico ?? false,
            observacoes_ponto_critico: feedback.observacoes_ponto_critico ?? null,
            autoriza_acesso_interacao: feedback.autoriza_acesso_interacao ?? null
        })
    )
    return data
}

export const getImageByChatMessageImageId = async (chat_id: string, msg_id: string, imagem_id: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlChat}/${chat_id}/mensagem/${msg_id}/imagem/${imagem_id}`)
    )
    return data
}
