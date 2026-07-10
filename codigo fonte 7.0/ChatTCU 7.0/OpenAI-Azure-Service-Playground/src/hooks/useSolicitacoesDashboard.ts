import { useQuery } from '@tanstack/react-query'
import {
    obterEstatisticasSolicitacoes,
    obterGraficoMensalSolicitacoes,
    listarSolicitacoesRecentes
} from 'src/infrastructure/api'

export const ESTATISTICAS_QUERY_KEY = ['solicitacoes', 'estatisticas'] as const
export const GRAFICO_MENSAL_QUERY_KEY = ['solicitacoes', 'grafico-mensal'] as const
export const SOLICITACOES_RECENTES_QUERY_KEY = ['solicitacoes', 'recentes'] as const

export const useEstatisticasSolicitacoes = (ano?: number) => {
    const { data, isLoading, error, refetch } = useQuery({
        queryKey: ano ? ([...ESTATISTICAS_QUERY_KEY, ano] as const) : ESTATISTICAS_QUERY_KEY,
        queryFn: () => obterEstatisticasSolicitacoes(ano),
        staleTime: 0,
        refetchOnWindowFocus: false,
        retry: 1
    })

    return {
        stats: data ?? null,
        isLoading,
        error,
        refetch
    }
}

export const useGraficoMensalSolicitacoes = (ano: number = new Date().getFullYear()) => {
    const { data, isLoading, error, refetch } = useQuery({
        queryKey: [...GRAFICO_MENSAL_QUERY_KEY, ano] as const,
        queryFn: () => obterGraficoMensalSolicitacoes(ano),
        staleTime: 0,
        refetchOnWindowFocus: false,
        retry: 1,
        enabled: !!ano
    })

    return {
        graficoData: data ?? null,
        isLoading,
        error,
        refetch
    }
}

export const useSolicitacoesRecentes = (limite = 5) => {
    const { data, isLoading, error, refetch } = useQuery({
        queryKey: [...SOLICITACOES_RECENTES_QUERY_KEY, limite] as const,
        queryFn: () => listarSolicitacoesRecentes(limite),
        staleTime: 0,
        refetchOnWindowFocus: false,
        retry: 1
    })

    return {
        solicitacoes: data ?? [],
        isLoading,
        error,
        refetch
    }
}
