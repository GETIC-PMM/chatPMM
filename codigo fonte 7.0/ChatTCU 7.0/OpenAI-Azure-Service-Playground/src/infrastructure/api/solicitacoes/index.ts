import { Environments } from '../../environments/Environments'
import {
    IFiltrosSolicitacao,
    IHistoricoSolicitacao,
    ISolicitacao,
    ISolicitacaoListResponse,
    ISolicitacaoStats,
    ISolicitacaoUpdateData
} from '../../utils/types'
import { createAxiosInstance } from '../http'

export const criarSolicitacao = async (tipo: string, descricao: string, arquivos?: File[]): Promise<ISolicitacao> => {
    const formData = new FormData()
    formData.append('tipo', tipo)
    formData.append('descricao', descricao)
    if (arquivos && arquivos.length > 0) {
        arquivos.forEach(file => formData.append('files', file))
    }
    try {
        const axiosInstance = await createAxiosInstance()
        const { data } = await axiosInstance.post(Environments.urlCentralAjuda, formData)
        return data
    } catch (error) {
        console.error('Erro ao criar solicitação:', error)
        throw error
    }
}

export const listarMinhasSolicitacoes = async (pagina = 1, porPagina = 20): Promise<ISolicitacaoListResponse> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(Environments.urlMinhasSolicitacoes, {
            params: { pagina, por_pagina: porPagina }
        })
    )
    return data
}

export const buscarSolicitacao = async (solicitacaoId: string): Promise<ISolicitacao> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlCentralAjuda}/${solicitacaoId}`)
    )
    return data
}

export const listarTodasSolicitacoes = async (filtros: IFiltrosSolicitacao = {}): Promise<ISolicitacaoListResponse> => {
    const params = Object.fromEntries(
        Object.entries(filtros).filter(([_, v]) => v !== undefined && v !== '' && v !== null)
    )
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(Environments.urlTodasSolicitacoes, { params })
    )
    return data
}

export const exportarTodasSolicitacoes = async (
    filtros: IFiltrosSolicitacao = {}
): Promise<ISolicitacaoListResponse> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(Environments.urlExportarSolicitacoes, { params: filtros })
    )
    return data
}

export const atualizarSolicitacao = async (
    solicitacaoId: string,
    dados: ISolicitacaoUpdateData
): Promise<ISolicitacao> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlCentralAjuda}/${solicitacaoId}`, dados)
    )
    return data
}

export const excluirSolicitacao = async (solicitacaoId: string): Promise<void> => {
    const axiosInstance = await createAxiosInstance()
    await axiosInstance.delete(`${Environments.urlCentralAjuda}/${solicitacaoId}`)
}

export const obterEstatisticasSolicitacoes = async (ano?: number): Promise<ISolicitacaoStats> => {
    const axiosInstance = await createAxiosInstance()
    const params = ano ? { ano } : {}
    const { data } = await axiosInstance.get(Environments.urlEstatisticasSolicitacoes, { params })
    return data
}

export const obterGraficoMensalSolicitacoes = async (ano?: number) => {
    const axiosInstance = await createAxiosInstance()
    const { data } = await axiosInstance.get(Environments.urlGraficoMensalSolicitacoes, {
        params: ano ? { ano } : {}
    })
    return data
}

export const listarSolicitacoesRecentes = async (limite = 5): Promise<ISolicitacao[]> => {
    const axiosInstance = await createAxiosInstance()
    const { data } = await axiosInstance.get(Environments.urlSolicitacoesRecentes, {
        params: { limite }
    })
    return data
}

export const buscarHistoricoSolicitacao = async (solicitacaoId: string): Promise<IHistoricoSolicitacao> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlHistorico}/solicitacao/${solicitacaoId}`)
    )
    return data
}

export const buscarImagensSolicitacao = async (solicitacaoId: string): Promise<string[]> => {
    const axiosInstance = await createAxiosInstance()
    const { data } = await axiosInstance.get(Environments.urlCentralAjudaImagens(solicitacaoId))
    return data.imagens ?? []
}

export const getUrlCentralAjudaDownloadImagem = async (imagemId: string): Promise<{ imagem_base64: string }> => {
    const axiosInstance = await createAxiosInstance()
    const { data } = await axiosInstance.get(Environments.urlCentralAjudaDownloadImagem(imagemId))
    return data
}

export const getUrlCentralAjudaDownloadAnexos = async (solicitacaoId: string): Promise<Blob> => {
    const axiosInstance = await createAxiosInstance()
    const { data } = await axiosInstance.get(Environments.urlCentralAjudaDownloadAnexos(solicitacaoId), {
        responseType: 'blob'
    })
    return data
}
