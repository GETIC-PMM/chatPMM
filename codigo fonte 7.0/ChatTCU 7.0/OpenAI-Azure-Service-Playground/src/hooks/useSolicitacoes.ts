import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
    criarSolicitacao as criarSolicitacaoApi,
    listarMinhasSolicitacoes as listarMinhasSolicitacoesApi,
    buscarSolicitacao as buscarSolicitacaoApi,
    listarTodasSolicitacoes as listarTodasSolicitacoesApi,
    atualizarSolicitacao as atualizarSolicitacaoApi,
    excluirSolicitacao as excluirSolicitacaoApi
} from 'src/infrastructure/api'

import { ISolicitacao, IFiltrosSolicitacao, ISolicitacaoUpdateData } from 'src/infrastructure/utils/types'

const SOLICITACOES_QUERY_KEY = ['solicitacoes'] as const
const MINHAS_SOLICITACOES_QUERY_KEY = ['minhas-solicitacoes'] as const
const TODAS_SOLICITACOES_QUERY_KEY = ['todas-solicitacoes'] as const

export const useSolicitacoes = () => {
    const queryClient = useQueryClient()

    const criarSolicitacaoMutation = useMutation({
        mutationFn: ({ tipo, descricao, arquivos }: { tipo: string; descricao: string; arquivos?: File[] }) =>
            criarSolicitacaoApi(tipo, descricao, arquivos),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: MINHAS_SOLICITACOES_QUERY_KEY })
            queryClient.invalidateQueries({ queryKey: TODAS_SOLICITACOES_QUERY_KEY })
        }
    })

    const atualizarSolicitacaoMutation = useMutation({
        mutationFn: ({ solicitacaoId, dados }: { solicitacaoId: string; dados: ISolicitacaoUpdateData }) =>
            atualizarSolicitacaoApi(solicitacaoId, dados),
        onSuccess: (data, variables) => {
            queryClient.invalidateQueries({ queryKey: MINHAS_SOLICITACOES_QUERY_KEY })
            queryClient.invalidateQueries({ queryKey: TODAS_SOLICITACOES_QUERY_KEY })
            queryClient.setQueryData([SOLICITACOES_QUERY_KEY, variables.solicitacaoId], data)
        }
    })

    const excluirSolicitacaoMutation = useMutation({
        mutationFn: (solicitacaoId: string) => excluirSolicitacaoApi(solicitacaoId),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: MINHAS_SOLICITACOES_QUERY_KEY })
            queryClient.invalidateQueries({ queryKey: TODAS_SOLICITACOES_QUERY_KEY })
        }
    })

    const criarSolicitacao = async (tipo: string, descricao: string, arquivos?: File[]): Promise<ISolicitacao> => {
        return await criarSolicitacaoMutation.mutateAsync({ tipo, descricao, arquivos })
    }

    const atualizarSolicitacao = async (
        solicitacaoId: string,
        dados: ISolicitacaoUpdateData
    ): Promise<ISolicitacao> => {
        return await atualizarSolicitacaoMutation.mutateAsync({ solicitacaoId, dados })
    }

    const excluirSolicitacao = async (solicitacaoId: string): Promise<void> => {
        await excluirSolicitacaoMutation.mutateAsync(solicitacaoId)
    }

    return {
        // Mutations
        criarSolicitacao,
        atualizarSolicitacao,
        excluirSolicitacao,

        // Loading states
        isCriandoSolicitacao: criarSolicitacaoMutation.isLoading,
        isAtualizandoSolicitacao: atualizarSolicitacaoMutation.isLoading,

        isExcluindoSolicitacao: excluirSolicitacaoMutation.isLoading,

        // Errors
        erroCriarSolicitacao: criarSolicitacaoMutation.error,
        erroAtualizarSolicitacao: atualizarSolicitacaoMutation.error,

        erroExcluirSolicitacao: excluirSolicitacaoMutation.error
    }
}

export const useMinhasSolicitacoes = (pagina = 1, porPagina = 20) => {
    const { data, isLoading, error, refetch } = useQuery({
        queryKey: [...MINHAS_SOLICITACOES_QUERY_KEY, pagina, porPagina],
        queryFn: () => listarMinhasSolicitacoesApi(pagina, porPagina),
        staleTime: 5 * 60 * 1000,
        cacheTime: 10 * 60 * 1000,
        refetchOnWindowFocus: false
    })

    return {
        solicitacoes: data?.solicitacoes ?? [],
        total: data?.total ?? 0,
        pagina: data?.pagina ?? pagina,
        porPagina: data?.por_pagina ?? porPagina,
        totalPaginas: data?.total_paginas ?? 0,
        isLoading,
        error,
        refetch
    }
}

export const useTodasSolicitacoes = (filtros: IFiltrosSolicitacao = {}) => {
    const { data, isLoading, error, refetch } = useQuery({
        queryKey: [...TODAS_SOLICITACOES_QUERY_KEY, filtros],
        queryFn: () => listarTodasSolicitacoesApi(filtros),
        staleTime: 2 * 60 * 1000,
        cacheTime: 5 * 60 * 1000,
        refetchOnWindowFocus: false,
        enabled: true
    })

    return {
        solicitacoes: data?.solicitacoes ?? [],
        total: data?.total ?? 0,
        pagina: data?.pagina ?? 1,
        porPagina: data?.por_pagina ?? 20,
        totalPaginas: data?.total_paginas ?? 0,
        isLoading,
        error,
        refetch
    }
}

export const useSolicitacao = (solicitacaoId: string) => {
    const { data, isLoading, error, refetch } = useQuery({
        queryKey: [SOLICITACOES_QUERY_KEY, solicitacaoId],
        queryFn: () => buscarSolicitacaoApi(solicitacaoId),
        staleTime: 5 * 60 * 1000,
        cacheTime: 10 * 60 * 1000,
        refetchOnWindowFocus: false,
        enabled: !!solicitacaoId
    })

    return {
        solicitacao: data ?? null,
        isLoading,
        error,
        refetch
    }
}
