import { Environments } from '../../environments/Environments'
import { createAxiosInstance } from '../http'

export const searchDestinatariosByQuery = async (query: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlShareDestinatarios}`, { params: { parametro: query } })
    )
    return data
}

export const shareChat = async (chatId: string) => {
    try {
        const { data } = await createAxiosInstance().then(instance =>
            instance.post(Environments.urlShareChat, { id_chat: chatId })
        )
        if (data && typeof data === 'object') {
            const compartilhamentoId = data.compartilhamento?.id ?? data.id ?? data.shareId
            if (compartilhamentoId) return compartilhamentoId
        }
        throw new Error('ID do compartilhamento não encontrado na resposta da API')
    } catch (error: any) {
        console.error('Erro:', error?.response?.data?.mensagem)
        throw new Error(error?.response?.data?.mensagem ?? 'Erro ao compartilhar o chat')
    }
}

export const getAllSharedChats = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlSharedBySharing}`))
    return data
}

export const SharedSent = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(Environments.urlSharedBySharing))
    return data
}

export const SharedReceived = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlSharedReceived}`))
    return data
}

export const deleteAllSharingChats = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.delete(`${Environments.urlSharedBySharing}`))
    return data
}

export const deleteSharingChat = async (id_compartilhamento: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.delete(`${Environments.urlSharedBySharing}/${id_compartilhamento}`)
    )
    return data
}

export const getSharedChatBySharingId = async (id_comparilhamento: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlSharedBySharing}/${id_comparilhamento}`)
    )
    return data
}

export const updateShared = async (shareId: string) => {
    await createAxiosInstance().then(instance => instance.patch(`${Environments.urlShareChat}/${shareId}`))
    return shareId
}

export const continueChatBySharingId = async (id_compartilhamento: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlSharedBySharing}/${id_compartilhamento}/continue`)
    )
    return data
}
