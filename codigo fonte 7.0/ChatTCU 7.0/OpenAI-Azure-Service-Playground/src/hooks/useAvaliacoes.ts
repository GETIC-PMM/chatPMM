import { useQuery } from '@tanstack/react-query'
import {
    IAvaliacaoListResponse,
    IAvaliacaoMensalPorAno,
    IComentario,
    IFiltrosComentarios,
    IGraficoBarraFeedback
} from 'src/infrastructure/utils/types'
import {
    obterContadorAvaliacaoPorReacaoApi,
    obterGraficoMensalPorAnoApi,
    listarTodosComentarios,
    obterGraficoBarraPorAnoApi
} from 'src/infrastructure/api'

const CONTADOR_AVALIACOES_QUERY_KEY = ['contador-avaliacoes'] as const
const GRAFICOS_MENSAL_QUERY_KEY = ['avaliacoes-graficos-mensal'] as const
const TODOS_COMENTARIOS_QUERY_KEY = ['todos-comentarios'] as const

export const useContadorAvaliacoes = (ano: number, reacao: string) => {
    const query = useQuery<IAvaliacaoListResponse, unknown, IAvaliacaoListResponse, any>({
        queryKey: [...CONTADOR_AVALIACOES_QUERY_KEY, ano, reacao],
        queryFn: () => obterContadorAvaliacaoPorReacaoApi(ano, reacao),
        staleTime: 5 * 60 * 1000,
        cacheTime: 10 * 60 * 1000,
        refetchOnWindowFocus: false
    })
    const data = query.data
    return {
        total: data?.total ?? 0,
        feedbacks: data?.feedbacks ?? [],
        pagina: data?.pagina ?? 1,
        porPagina: data?.por_pagina ?? 20,
        totalPaginas: data?.total_paginas ?? 0,
        isLoading: query.isLoading,
        error: query.error,
        refetch: query.refetch
    }
}

export const useAvaliacoesGraficosMensal = (ano: number) => {
    const query = useQuery<IAvaliacaoMensalPorAno, unknown, IAvaliacaoMensalPorAno, any>({
        queryKey: [...GRAFICOS_MENSAL_QUERY_KEY, ano],
        queryFn: () => obterGraficoMensalPorAnoApi(ano),
        staleTime: 5 * 60 * 1000,
        cacheTime: 10 * 60 * 1000,
        refetchOnWindowFocus: false
    })
    const data = query.data
    return {
        ano: data?.ano ?? 0,
        meses: data?.meses ?? [],
        totalGostei: data?.total_gostei ?? 0,
        totalNaoGostei: data?.total_nao_gostei ?? 0,
        isLoading: query.isLoading,
        error: query.error,
        refetch: query.refetch
    }
}

export const useAvaliacoesGraficosBarra = (ano: number, mes: number, reacao: string) => {
    const query = useQuery<IGraficoBarraFeedback, unknown, IGraficoBarraFeedback, any>({
        queryKey: [...GRAFICOS_MENSAL_QUERY_KEY, ano, mes, reacao],
        queryFn: () => obterGraficoBarraPorAnoApi(ano, mes, reacao),
        staleTime: 5 * 60 * 1000,
        cacheTime: 10 * 60 * 1000,
        refetchOnWindowFocus: false
    })
    const data = query.data
    return {
        ano: data?.ano ?? 0,
        reacao_filtro: data?.reacao_filtro,
        motivos_liked: data?.motivos_liked ?? [],
        motivos_disliked: data?.motivos_disliked ?? [],
        isLoading: query.isLoading,
        error: query.error,
        refetch: query.refetch
    }
}

const adaptBackendToFrontend = (backendData: any) => {
    const comentarios: IComentario[] = backendData.feedbacks.map((item: any) => {
        const uniqueId = `${item.chat_id}-${item.mensagem_id}`

        return {
            id: uniqueId,
            avaliacao: item.feedback.reacao === 'LIKED' ? 'Gostei' : 'Não gostei',
            usuario: item.usuario ?? 'Usuário desconhecido',
            data: item.feedback.data_envio ?? item.data_envio,
            motivo: item.feedback.motivo_avaliacao ?? 'Sem motivo selecionado',
            comentarios: item.feedback.conteudo ?? 'Sem comentários',
            acao: '',
            chatId: item.chat_id,
            mensagemId: item.mensagem_id,
            pontoCritico: item.feedback.ponto_critico ?? false,
            observacoesPontoCritico: item.feedback.observacoes_ponto_critico ?? null,
            resolvido: item.feedback.resolvido ?? false,
            motivo_resolucao: item.feedback.motivo_resolucao ?? null,
            melhoria: item.feedback.melhoria ?? false,
            data_resolucao: item.feedback.data_resolucao ?? null,
            tem_historico: item.feedback.tem_historico ?? false,
            modelo: item.modelo ?? null,
            autoriza_acesso_interacao: item.feedback.autoriza_acesso_interacao ?? null,

            _reacao: item.feedback.reacao,
            _ofensivo: item.feedback.ofensivo ?? false,
            _inveridico: item.feedback.inveridico ?? false,
            _naoAjudou: item.feedback.nao_ajudou ?? false,
            _desatualizado: item.feedback.desatualizado ?? false,
            _ajudou: item.feedback.ajudou ?? false,
            _clara: item.feedback.clara ?? false,
            _exata: item.feedback.exata ?? false,
            _atualizada: item.feedback.atualizada ?? false,
            _outra: item.feedback.outra ?? false
        }
    })

    return {
        comentarios,
        total: backendData.total,
        pagina: backendData.pagina,
        por_pagina: backendData.por_pagina,
        total_paginas: backendData.total_paginas
    }
}

export const useTodosComentarios = (filtros: IFiltrosComentarios = {}) => {
    const query = useQuery({
        queryKey: [...TODOS_COMENTARIOS_QUERY_KEY, filtros],
        queryFn: async () => {
            const backendData = await listarTodosComentarios(filtros)
            return adaptBackendToFrontend(backendData)
        },
        staleTime: 0,
        cacheTime: 0,
        refetchOnWindowFocus: false,
        enabled: true
    })

    return {
        comentarios: query.data?.comentarios ?? [],
        total: query.data?.total ?? 0,
        pagina: query.data?.pagina ?? 1,
        porPagina: query.data?.por_pagina ?? 20,
        totalPaginas: query.data?.total_paginas ?? 0,
        isLoading: query.isLoading,
        error: query.error,
        refetch: query.refetch
    }
}
