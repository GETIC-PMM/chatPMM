import React, { useState } from 'react'
import { ISolicitacao } from 'src/infrastructure/utils/types'

export type SortField = 'id' | 'data_criacao'
export type SortOrder = 'asc' | 'desc'

/**
 * Retorna o label traduzido do tipo de solicitação
 */
export const getTipoLabel = (tipo: string): string => {
    const labels: Record<string, string> = {
        problema: 'Relatar problemas',
        recurso: 'Solicitar recurso',
        elogio: 'Fazer elogio'
    }
    return labels[tipo] || tipo
}

// Gera ID sequencial mascarado baseado na data de criação
// O mais novo (data mais recente) recebe o maior número
export const getSequentialId = (solicitacoes: ISolicitacao[], currentSolicitacao: ISolicitacao): number => {
    const sortedByDate = [...solicitacoes].sort((a, b) => {
        return new Date(a.data_criacao).getTime() - new Date(b.data_criacao).getTime()
    })

    const position = sortedByDate.findIndex(s => s.id === currentSolicitacao.id)

    return position + 1
}

// Gera ID sequencial mascarado usando o total global de solicitações
// Usado para listas parciais (como "recentes") onde precisamos do ID global correto
export const getSequentialIdGlobal = (
    totalGlobal: number,
    solicitacoes: ISolicitacao[],
    currentSolicitacao: ISolicitacao
): number => {
    const sortedByDate = [...solicitacoes].sort((a, b) => {
        return new Date(a.data_criacao).getTime() - new Date(b.data_criacao).getTime()
    })

    const positionInList = sortedByDate.findIndex(s => s.id === currentSolicitacao.id)

    return totalGlobal - (solicitacoes.length - positionInList - 1)
}

// Ordena um array de solicitações com base no campo e ordem especificados
export const sortSolicitacoes = (
    solicitacoes: ISolicitacao[],
    ordenarPor: SortField | null,
    ordem: SortOrder | null
): ISolicitacao[] => {
    if (!solicitacoes || solicitacoes.length === 0) return []
    if (!ordenarPor || !ordem) return solicitacoes

    const sorted = [...solicitacoes].sort((a, b) => {
        let compareA: any
        let compareB: any

        switch (ordenarPor) {
            case 'id':
            case 'data_criacao':
                compareA = new Date(a.data_criacao).getTime()
                compareB = new Date(b.data_criacao).getTime()
                break

            default:
                return 0
        }

        if (compareA < compareB) return ordem === 'asc' ? -1 : 1
        if (compareA > compareB) return ordem === 'asc' ? 1 : -1
        return 0
    })

    return sorted
}

export const useSolicitacoesSort = (setTipoFilter: (tipo: string) => void, setPage: (page: number) => void) => {
    const [ordenarPor, setOrdenarPor] = useState<SortField | null>(null)
    const [ordem, setOrdem] = useState<SortOrder | null>(null)

    const handleSort = (campo: SortField) => {
        if (ordenarPor !== campo) {
            setOrdenarPor(campo)
            setOrdem('asc')
        } else {
            setOrdem(ordem === 'asc' ? 'desc' : 'asc')
        }

        setPage(1)
    }

    const renderSortIcon = (campo: SortField): JSX.Element => {
        if (ordenarPor !== campo) {
            return (
                <span
                    className='icon-reorder-down'
                    style={{ fontSize: '16px', opacity: 0.4 }}
                />
            )
        }

        return ordem === 'asc' ? (
            <span
                className='icon-reorder-up'
                style={{ fontSize: '16px', opacity: 0.4 }}
            />
        ) : (
            <span
                className='icon-reorder-down'
                style={{ fontSize: '16px', opacity: 0.4 }}
            />
        )
    }

    return {
        ordenarPor,
        ordem,
        handleSort,
        renderSortIcon
    }
}
