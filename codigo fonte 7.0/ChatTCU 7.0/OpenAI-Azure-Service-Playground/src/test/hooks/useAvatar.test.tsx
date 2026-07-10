import { useQuery } from '@tanstack/react-query'
import { renderHook } from '@testing-library/react'
import { useAvatar } from 'src/hooks/useAvatar'
import { buscarAvatar } from 'src/infrastructure/api'

jest.mock('@tanstack/react-query', () => ({
    useQuery: jest.fn()
}))

jest.mock('../../infrastructure/api', () => ({
    buscarAvatar: jest.fn()
}))

describe('useAvatar', () => {
    afterEach(() => {
        jest.clearAllMocks()
    })

    it('deve retornar avatar quando a requisição for bem-sucedida', () => {
        const resultadoConsulta = {
            data: 'imagem-b64',
            isLoading: false,
            isError: false,
            error: null,
            refetch: jest.fn()
        }
        ;(useQuery as jest.Mock).mockReturnValueOnce(resultadoConsulta)

        const { result } = renderHook(() => useAvatar())

        expect(result.current.avatar).toBe('imagem-b64')
        expect(result.current.isLoading).toBe(false)
        expect(result.current.isError).toBe(false)
        expect(result.current.refetch).toBe(resultadoConsulta.refetch)
    })

    it('deve retornar null quando ocorrer erro', () => {
        const resultadoConsulta = {
            data: undefined,
            isLoading: false,
            isError: true,
            error: new Error('Falha ao buscar avatar'),
            refetch: jest.fn()
        }
        ;(useQuery as jest.Mock).mockReturnValueOnce(resultadoConsulta)

        const { result } = renderHook(() => useAvatar())

        expect(result.current.avatar).toBeNull()
        expect(result.current.isError).toBe(true)
        expect(result.current.error).toBe(resultadoConsulta.error)
    })

    it('deve configurar useQuery com os parâmetros corretos', () => {
        const resultadoConsulta = {
            data: null,
            isLoading: false,
            isError: false,
            error: null,
            refetch: jest.fn()
        }
        ;(useQuery as jest.Mock).mockReturnValueOnce(resultadoConsulta)

        renderHook(() => useAvatar())

        expect(useQuery).toHaveBeenCalledWith({
            queryKey: ['avatar-image'],
            queryFn: buscarAvatar,
            staleTime: 24 * 60 * 60 * 1000,
            cacheTime: 24 * 60 * 60 * 1000,
            refetchOnWindowFocus: false,
            retry: 1
        })
    })
})
