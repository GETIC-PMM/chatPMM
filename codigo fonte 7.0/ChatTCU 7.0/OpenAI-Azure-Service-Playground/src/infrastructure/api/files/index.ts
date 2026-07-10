import { Environments } from '../../environments/Environments'
import { createAxiosInstance } from '../http'

export const uploadFileToAnalysis = async (
    folderId: string,
    fileId: string,
    data: FormData,
    onProgress: (fileId: string, progress: { progress: number }) => void
) => {
    return await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlFolder}/${folderId}/files`, data, {
            onUploadProgress: e => {
                const progress = Math.round((e.loaded * 100) / e.total)
                onProgress(fileId, { progress })
            }
        })
    )
}

export const listFolders = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(Environments.urlFolder))
    return data
}

export const listFilesByIds = async (fileIds: string[]) => {
    if (!fileIds || fileIds.length === 0) return undefined
    if (fileIds.length === 1 && fileIds[0] === null) return undefined
    const { data } = await createAxiosInstance().then(instance => instance.post(Environments.urlFile, { ids: fileIds }))
    return data
}

export const deleteFolder = async (folderId: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.delete(`${Environments.urlFolder}/${folderId}`)
    )
    return data
}

export const createFolder = async (data: any) => {
    return await createAxiosInstance().then(instance => instance.post(`${Environments.urlFolder}`, data))
}

export const editFolder = async (folderId: string, data: any) => {
    return await createAxiosInstance().then(instance => instance.put(`${Environments.urlFolder}/${folderId}`, data))
}

export const downloadFile = async (
    fileId: string,
    transcricao?: boolean,
    ata?: boolean,
    chatid?: string,
    agente?: boolean
) => {
    const queryParams =
        (transcricao ? '?transcricao=true' : '') +
        (ata ? '?ata=true' : '') +
        (agente ? '?agente=true' : '') +
        (chatid ? `&chat=${chatid}` : '')

    const url = `${Environments.urlDownload}/${fileId}${queryParams}`
    const { data } = await createAxiosInstance().then(instance => instance.get(url, { responseType: 'blob' }))
    return data
}

export const downloadFolder = async (folderId: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlDownload}/${folderId}`, { responseType: 'blob' })
    )
    return data
}

export const editFile = async (fileId: string, data: any) => {
    return await createAxiosInstance().then(instance => instance.put(`${Environments.urlFile}/${fileId}`, data))
}

export const deleteFile = async (fileIds: string[]) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.delete(Environments.urlFile + '/bulk-delete', { data: { ids: fileIds } })
    )
    return data
}

export const moveFile = async (filesId: string[], destinationFolderId: string) => {
    try {
        const requestData = { acao: 'MOVE', ids_itens: filesId }
        const moveResponse = await createAxiosInstance().then(instance =>
            instance.put(`${Environments.urlFolder}/${destinationFolderId}/files`, requestData)
        )
        if (moveResponse.status === 200 || moveResponse.status === 201) {
            return moveResponse.data
        }
        throw new Error('Erro ao mover o arquivo')
    } catch (error) {
        console.error('Erro ao mover o arquivo:', error)
        return false
    }
}

export const process_link_yt = async (folderId: string, data: any) => {
    return await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlFolder}/${folderId}/links`, data)
    )
}
