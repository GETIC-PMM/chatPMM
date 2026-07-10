import { Environments } from '../../environments/Environments'
import { IPromptData, IPromptFilters, IUpdatePromptData } from '../../utils/types'
import { createAxiosInstance } from '../http'

export const criarPrompt = async (promptData: IPromptData) => {
    const dados = {
        titulo: promptData.title,
        descricao: promptData.description,
        conteudo: promptData.content,
        publico: promptData.isPublic,
        categoria: promptData.category ?? 'Geral',
        tags: promptData.tags ?? []
    }
    const { data } = await createAxiosInstance().then(instance => instance.post(Environments.urlPrompts, dados))
    return data
}

export const listarPrompts = async (params?: any) => {
    const backendParams = { ...params }
    if (backendParams.query) {
        backendParams.texto_pesquisa = backendParams.query
        delete backendParams.query
    }
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlPrompts}`, { params: backendParams })
    )
    return data
}

export const buscarPromptPorId = async (promptId: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlPrompts}/${promptId}`)
    )
    return data
}

export const atualizarPrompt = async (promptData: IUpdatePromptData) => {
    const { id, ...updates } = promptData
    const dados = {
        titulo: updates.title,
        descricao: updates.description,
        conteudo: updates.content,
        publico: updates.isPublic,
        categoria: updates.category,
        tags: updates.tags
    }
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlPrompts}${id}`, dados)
    )
    return data
}

export const excluirPrompt = async (promptId: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.delete(`${Environments.urlPrompts}${promptId}`)
    )
    return data
}

export const excluirPrompts = async (promptIds: string[]) => {
    const axiosInstance = await createAxiosInstance()
    const { data } = await axiosInstance.delete(`${Environments.urlPrompts}/bulk-delete`, {
        data: { ids: promptIds }
    })
    return data
}

export const usarPrompt = async (promptId: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlPrompts}/${promptId}/usar`)
    )
    return data
}

export const listarMeusPrompts = async (filtros?: IPromptFilters & { pagina?: number; por_pagina?: number }) => {
    return await listarPrompts({ ...filtros, meus_prompts: true })
}

export const listarPromptsPublicos = async (filtros?: IPromptFilters & { pagina?: number; por_pagina?: number }) => {
    return await listarPrompts({ ...filtros, publico: true, meus_prompts: false })
}

export const clonarPrompt = async (promptId: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlPrompts}${promptId}/clonar`)
    )
    return data
}

export const favoritarDesfavoritarPrompt = async (promptId: string, isFavoritar: boolean) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlPrompts}${promptId}/favoritar`, { isFavoritar })
    )
    return data
}
