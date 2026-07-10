import { Environments } from '../../environments/Environments'
import {
    IAvaliacaoListResponse,
    IAvaliacaoMensalPorAno,
    IAvaliacaoUpdateData,
    IComentariosListResponse,
    IFiltrosComentariosBackend,
    IFiltrosComentarios,
    ItemGraficoBarraFeedback
} from '../../utils/types'
import { createAxiosInstance } from '../http'

export const listarTodosComentarios = async (filtros: IFiltrosComentarios = {}): Promise<IComentariosListResponse> => {
    const backendParams: Partial<IFiltrosComentariosBackend> = {
        reacao: filtros.tipo === 'LIKED' || filtros.tipo === 'DISLIKED' ? filtros.tipo : undefined,
        motivo: filtros.tipoMotivoAvaliacao ?? undefined,
        situacao: filtros.situacao ?? undefined,
        texto_pesquisa: filtros.texto_pesquisa ?? undefined,
        data_inicio: filtros.data_inicio ?? undefined,
        data_fim: filtros.data_fim ?? undefined,
        pagina: filtros.pagina,
        por_pagina: filtros.por_pagina,
        autoriza_acesso_interacao: filtros.autoriza_acesso_interacao ?? undefined,
        ordenar_por:
            filtros.ordenar_por === 'data' || filtros.ordenar_por === 'id' ? 'data_envio' : filtros.ordenar_por,
        ordem: filtros.ordem
    }

    const { data } = await createAxiosInstance().then(instance =>
        instance.get(Environments.urlTodosComentarios, { params: backendParams })
    )
    return data
}

export const exportarTodosComentarios = async (
    filtros: IFiltrosComentarios = {}
): Promise<IComentariosListResponse> => {
    const backendParams: Partial<IFiltrosComentariosBackend> = {
        reacao: filtros.tipo === 'LIKED' || filtros.tipo === 'DISLIKED' ? filtros.tipo : undefined,
        motivo: filtros.tipoMotivoAvaliacao,
        situacao: filtros.situacao ?? undefined,
        texto_pesquisa: filtros.texto_pesquisa,
        data_inicio: filtros.data_inicio ?? undefined,
        data_fim: filtros.data_fim ?? undefined,
        ordenar_por:
            filtros.ordenar_por === 'data' || filtros.ordenar_por === 'id' ? 'data_envio' : filtros.ordenar_por,
        ordem: filtros.ordem
    }

    const { data } = await createAxiosInstance().then(instance =>
        instance.get(Environments.urlExportarComentarios, { params: backendParams })
    )

    const items = data.feedbacks ?? data.comentarios ?? []
    return {
        ...data,
        comentarios: items.map((item: any) => ({
            id: item.mensagem_id,
            chatId: item.chat_id,
            mensagemId: item.mensagem_id,
            avaliacao: item.feedback?.reacao,
            usuario: item.usuario,
            data: item.data_envio ?? item.feedback?.data_envio,
            motivo: item.feedback?.motivo_avaliacao,
            comentarios: item.feedback?.conteudo,
            pontoCritico: item.feedback?.ponto_critico,
            observacoesPontoCritico: item.feedback?.observacoes_ponto_critico,
            resolvido: item.feedback?.resolvido,
            motivo_resolucao: item.feedback?.motivo_resolucao,
            data_resolucao: item.feedback?.data_resolucao
        }))
    }
}

export const atualizarComentarioApi = async (
    chat_id: string,
    msg_id: string,
    dados: IAvaliacaoUpdateData
): Promise<{ status: number; mensagem: string }> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlAvaliacao}/${chat_id}/mensagem/${msg_id}/atualizar`, dados)
    )
    return data
}

export const buscarHistoricoComentario = async (chatId: string, mensagemId: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlAvaliacao}/${chatId}/mensagem/${mensagemId}/historico`)
    )
    return data
}

export const obterContadorAvaliacaoPorReacaoApi = async (
    ano: number,
    reacao?: string
): Promise<IAvaliacaoMensalPorAno> => {
    const axiosInstance = await createAxiosInstance()
    const params: any = {}
    if (ano !== undefined) params.ano = ano
    if (reacao !== undefined) params.reacao = reacao
    const { data } = await axiosInstance.get(Environments.urlAvaliacoesTodos, { params })
    return data
}

export const obterGraficoMensalPorAnoApi = async (ano?: number): Promise<IAvaliacaoListResponse> => {
    const axiosInstance = await createAxiosInstance()
    const params: any = {}
    if (ano !== undefined) params.ano = ano
    const { data } = await axiosInstance.get(Environments.urlAvaliacoesGraficosMensal, { params })
    return data
}

export const obterGraficoBarraPorAnoApi = async (
    ano: number,
    mes: number,
    reacao?: string
): Promise<ItemGraficoBarraFeedback> => {
    const axiosInstance = await createAxiosInstance()
    const params: any = {}
    if (ano !== undefined) params.ano = ano
    if (mes !== undefined) params.mes = mes
    if (reacao !== undefined) params.reacao_filtro = reacao
    const { data } = await axiosInstance.get(Environments.urlAvaliacoesGraficosBarra, { params })
    return data
}
