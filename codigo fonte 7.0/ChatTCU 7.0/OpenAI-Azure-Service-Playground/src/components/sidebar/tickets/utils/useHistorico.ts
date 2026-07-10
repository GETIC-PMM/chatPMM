import { useQuery } from '@tanstack/react-query'
import { buscarHistoricoComentario, buscarHistoricoSolicitacao, createAxiosInstance } from 'src/infrastructure/api'

export const HISTORICO_QUERY_KEY = ['historico'] as const

export const useHistoricoSolicitacao = (solicitacaoId: string, enabled = true) => {
    const { data, isLoading, error, refetch } = useQuery({
        queryKey: [...HISTORICO_QUERY_KEY, 'solicitacao', solicitacaoId],
        queryFn: () => buscarHistoricoSolicitacao(solicitacaoId),
        staleTime: 5 * 60 * 1000,
        enabled: enabled && !!solicitacaoId
    })

    return { historico: data?.historico ?? [], isLoading, error, refetch }
}

export const useHistoricoComentario = (historicoId: string, enabled = true) => {
    const [chatId, mensagemId] = historicoId ? historicoId.split('|||') : ['', '']

    const { data, isLoading, error, refetch } = useQuery({
        queryKey: ['historico-comentario', chatId, mensagemId],
        queryFn: async () => {
            if (!chatId || !mensagemId) {
                return { historico: [] }
            }

            const data = await buscarHistoricoComentario(chatId, mensagemId)

            return data
        },
        enabled: enabled && !!chatId && !!mensagemId,
        retry: 1,
        staleTime: 0
    })

    return {
        historico: data?.historico ?? [],
        isLoading,
        error,
        refetch
    }
}
