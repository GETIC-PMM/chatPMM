import React, { useState } from 'react'
import { IComentario } from 'src/infrastructure/utils/types'

export type SortField = 'id' | 'data'
export type SortOrder = 'asc' | 'desc'

/**
 * Retorna o label traduzido do tipo de solicitação
 */
export const getTipoLabel = (tipo: string): string => {
    const labels: Record<string, string> = {
        problema: 'Relatar problemas',
        recurso: 'Comentar recurso',
        elogio: 'Fazer elogio'
    }
    return labels[tipo] || tipo
}

// Gera ID sequencial mascarado baseado na data de criação
// O mais novo (data mais recente) recebe o maior número
export const getSequentialId = (comentarios: IComentario[], currentComentario: IComentario): number => {
    const sortedByDate = [...comentarios].sort((a, b) => {
        return new Date(a.data).getTime() - new Date(b.data).getTime()
    })

    const position = sortedByDate.findIndex(s => s.id === currentComentario.id)

    return position + 1
}

// Gera ID sequencial mascarado usando o total global de feedbacks.
// O ID reflete sempre a posição cronológica absoluta do feedback:
//   - desc (mais recente primeiro): index 0 → ID = total (ex: 95), index 1 → 94...
//   - asc  (mais antigo primeiro):  index 0 → ID = 1,              index 1 → 2...
// Isso garante que o ID do feedback é sempre o mesmo número, independente da ordenação.
export const getSequentialIdGlobal = (
    totalGlobal: number,
    comentarios: IComentario[],
    currentComentario: IComentario,
    page = 1,
    itemsPerPage = 100,
    ordem: SortOrder | null = 'desc'
): number => {
    const indexInPage = comentarios.findIndex(s => s.id === currentComentario.id)
    if (indexInPage === -1) return 0

    // globalIndex: posição absoluta na lista atual (0-based)
    const globalIndex = (page - 1) * itemsPerPage + indexInPage

    if (ordem === 'asc') {
        // Mais antigo no topo → index 0 recebe ID 1
        return globalIndex + 1
    }

    // Mais recente no topo (desc) → index 0 recebe ID = total
    return totalGlobal - globalIndex
}

// Ordena um array de comentários com base no campo e ordem especificados.
// Apenas reordena localmente — a ordenação principal vem do backend.
export const sortComentarios = (
    comentarios: IComentario[],
    ordenarPor: SortField | null,
    ordem: SortOrder | null
): IComentario[] => {
    if (!comentarios || comentarios.length === 0) return []
    if (!ordenarPor || !ordem) return comentarios

    const sorted = [...comentarios].sort((a, b) => {
        let compareA: any
        let compareB: any

        switch (ordenarPor) {
            case 'id':
            case 'data':
                // Ambos os campos ordenam por data — o ID sequencial é derivado dela
                compareA = new Date(a.data).getTime()
                compareB = new Date(b.data).getTime()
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

export const useComentariosSort = (setTipoFilter: (tipo: string) => void, setPage: (page: number) => void) => {
    // Inicializa com ordenação padrão: data desc
    const [ordenarPor, setOrdenarPor] = useState<SortField | null>('data')
    const [ordem, setOrdem] = useState<SortOrder | null>('desc')

    const handleSort = (campo: SortField) => {
        if (ordenarPor !== campo) {
            setOrdenarPor(campo)
            setOrdem('desc') // Sempre começa desc ao trocar de coluna
        } else {
            setOrdem(ordem === 'desc' ? 'asc' : 'desc')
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
        setOrdenarPor,
        setOrdem,
        handleSort,
        renderSortIcon
    }
}
