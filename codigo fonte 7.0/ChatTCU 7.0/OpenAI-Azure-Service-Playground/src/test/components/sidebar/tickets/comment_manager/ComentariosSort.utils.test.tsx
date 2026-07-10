import { renderHook, act } from '@testing-library/react'
import {
    getSequentialId,
    getSequentialIdGlobal,
    sortComentarios,
    useComentariosSort
} from 'src/components/sidebar/tickets/comment_manager/list_comment_manager/comentariosSort.utils'
import { getTipoLabel } from 'src/components/sidebar/tickets/help-center/gestao-solicitacoes/solicitacoesSort.utils'

import { IComentario } from 'src/infrastructure/utils/types'

const makeComentario = (overrides: Partial<IComentario> = {}): IComentario =>
    ({
        id: 'id-1',
        data: '2024-01-15T10:00:00Z',
        tipo: 'problema',
        ...overrides
    } as IComentario)

describe('getTipoLabel', () => {
    it('retorna label correto para "problema"', () => {
        expect(getTipoLabel('problema')).toBe('Relatar problemas')
    })

    it('retorna label correto para "recurso"', () => {
        expect(getTipoLabel('recurso')).toBe('Solicitar recurso')
    })

    it('retorna label correto para "elogio"', () => {
        expect(getTipoLabel('elogio')).toBe('Fazer elogio')
    })

    it('retorna o próprio valor para tipo desconhecido', () => {
        expect(getTipoLabel('outro')).toBe('outro')
    })
})

describe('getSequentialId', () => {
    it('retorna 1 para o comentário mais antigo', () => {
        const comentarios = [
            makeComentario({ id: 'a', data: '2024-01-01T00:00:00Z' }),
            makeComentario({ id: 'b', data: '2024-01-02T00:00:00Z' }),
            makeComentario({ id: 'c', data: '2024-01-03T00:00:00Z' })
        ]
        expect(getSequentialId(comentarios, comentarios[0])).toBe(1)
    })

    it('retorna o maior número para o comentário mais recente', () => {
        const comentarios = [
            makeComentario({ id: 'a', data: '2024-01-01T00:00:00Z' }),
            makeComentario({ id: 'b', data: '2024-01-02T00:00:00Z' }),
            makeComentario({ id: 'c', data: '2024-01-03T00:00:00Z' })
        ]
        expect(getSequentialId(comentarios, comentarios[2])).toBe(3)
    })

    it('retorna posição correta para comentário do meio', () => {
        const comentarios = [
            makeComentario({ id: 'a', data: '2024-01-01T00:00:00Z' }),
            makeComentario({ id: 'b', data: '2024-01-02T00:00:00Z' }),
            makeComentario({ id: 'c', data: '2024-01-03T00:00:00Z' })
        ]
        expect(getSequentialId(comentarios, comentarios[1])).toBe(2)
    })
})

describe('getSequentialIdGlobal', () => {
    const comentarios = [
        makeComentario({ id: 'a', data: '2024-01-01T00:00:00Z' }),
        makeComentario({ id: 'b', data: '2024-01-02T00:00:00Z' }),
        makeComentario({ id: 'c', data: '2024-01-03T00:00:00Z' })
    ]

    it('retorna 0 quando comentário não está na lista', () => {
        const ausente = makeComentario({ id: 'z' })
        expect(getSequentialIdGlobal(10, comentarios, ausente)).toBe(0)
    })

    it('em ordem desc, índice 0 recebe ID = total', () => {
        expect(getSequentialIdGlobal(10, comentarios, comentarios[0], 1, 100, 'desc')).toBe(10)
    })

    it('em ordem desc, índice 1 recebe ID = total - 1', () => {
        expect(getSequentialIdGlobal(10, comentarios, comentarios[1], 1, 100, 'desc')).toBe(9)
    })

    it('em ordem asc, índice 0 recebe ID = 1', () => {
        expect(getSequentialIdGlobal(10, comentarios, comentarios[0], 1, 100, 'asc')).toBe(1)
    })

    it('em ordem asc, índice 2 recebe ID = 3', () => {
        expect(getSequentialIdGlobal(10, comentarios, comentarios[2], 1, 100, 'asc')).toBe(3)
    })

    it('calcula globalIndex corretamente com paginação (page=2, 5 por página)', () => {
        // page 2, index 0 → globalIndex = 5 → asc = 6
        expect(getSequentialIdGlobal(20, comentarios, comentarios[0], 2, 5, 'asc')).toBe(6)
    })

    it('ordem null retorna desc por padrão', () => {
        expect(getSequentialIdGlobal(10, comentarios, comentarios[0], 1, 100, null)).toBe(10)
    })
})

describe('sortComentarios', () => {
    const comentarios = [
        makeComentario({ id: 'b', data: '2024-01-02T00:00:00Z' }),
        makeComentario({ id: 'a', data: '2024-01-01T00:00:00Z' }),
        makeComentario({ id: 'c', data: '2024-01-03T00:00:00Z' })
    ]

    it('retorna array vazio quando lista é vazia', () => {
        expect(sortComentarios([], 'data', 'asc')).toEqual([])
    })

    it('retorna a lista sem ordenar quando ordenarPor é null', () => {
        expect(sortComentarios(comentarios, null, 'asc')).toBe(comentarios)
    })

    it('retorna a lista sem ordenar quando ordem é null', () => {
        expect(sortComentarios(comentarios, 'data', null)).toBe(comentarios)
    })

    it('ordena por data asc corretamente', () => {
        const result = sortComentarios(comentarios, 'data', 'asc')
        expect(result[0].id).toBe('a')
        expect(result[1].id).toBe('b')
        expect(result[2].id).toBe('c')
    })

    it('ordena por data desc corretamente', () => {
        const result = sortComentarios(comentarios, 'data', 'desc')
        expect(result[0].id).toBe('c')
        expect(result[1].id).toBe('b')
        expect(result[2].id).toBe('a')
    })

    it('campo "id" também ordena por data', () => {
        const result = sortComentarios(comentarios, 'id', 'asc')
        expect(result[0].id).toBe('a')
        expect(result[2].id).toBe('c')
    })

    it('não muta o array original', () => {
        const original = [...comentarios]
        sortComentarios(comentarios, 'data', 'asc')
        expect(comentarios[0].id).toBe(original[0].id)
    })
})

describe('useComentariosSort', () => {
    const setup = () => {
        const setTipoFilter = jest.fn()
        const setPage = jest.fn()
        return { setTipoFilter, setPage, ...renderHook(() => useComentariosSort(setTipoFilter, setPage)) }
    }

    it('inicia com ordenação padrão: data desc', () => {
        const { result } = setup()
        expect(result.current.ordenarPor).toBe('data')
        expect(result.current.ordem).toBe('desc')
    })

    it('ao clicar no mesmo campo, alterna entre desc e asc', () => {
        const { result, setPage } = setup()

        act(() => {
            result.current.handleSort('data')
        })

        expect(result.current.ordem).toBe('asc')
        expect(setPage).toHaveBeenCalledWith(1)
    })

    it('ao trocar de campo, reseta para desc', () => {
        const { result } = setup()

        // muda para asc primeiro
        act(() => {
            result.current.handleSort('data')
        })
        expect(result.current.ordem).toBe('asc')

        // troca para campo 'id' → volta para desc
        act(() => {
            result.current.handleSort('id')
        })
        expect(result.current.ordenarPor).toBe('id')
        expect(result.current.ordem).toBe('desc')
    })

    it('renderSortIcon retorna ícone de reorder-down para campo inativo', () => {
        const { result } = setup()
        const icon = result.current.renderSortIcon('id')
        expect(icon.props.className).toContain('icon-reorder-down')
        expect(icon.props.style.opacity).toBe(0.4)
    })

    it('renderSortIcon retorna ícone de reorder-down para campo ativo em desc', () => {
        const { result } = setup()
        // campo ativo = 'data', ordem = 'desc'
        const icon = result.current.renderSortIcon('data')
        expect(icon.props.className).toContain('icon-reorder-down')
    })

    it('renderSortIcon retorna ícone de reorder-up para campo ativo em asc', () => {
        const { result } = setup()

        act(() => {
            result.current.handleSort('data')
        })

        const icon = result.current.renderSortIcon('data')
        expect(icon.props.className).toContain('icon-reorder-up')
    })
})
