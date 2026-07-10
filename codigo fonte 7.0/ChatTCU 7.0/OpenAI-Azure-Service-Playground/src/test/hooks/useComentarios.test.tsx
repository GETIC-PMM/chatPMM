import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'
import { useComentarios } from 'src/hooks/useComentarios'
import * as api from 'src/infrastructure/api'

jest.mock('src/infrastructure/api', () => ({
    atualizarComentarioApi: jest.fn()
}))

const mockAtualizarComentarioApi = api.atualizarComentarioApi as jest.MockedFunction<typeof api.atualizarComentarioApi>

describe('useComentarios', () => {
    let queryClient: QueryClient

    const createWrapper = () => {
        return ({ children }: { children: React.ReactNode }) => (
            <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
        )
    }

    beforeEach(() => {
        queryClient = new QueryClient({
            defaultOptions: {
                queries: { retry: false },
                mutations: { retry: false }
            }
        })
        jest.clearAllMocks()
    })

    afterEach(() => {
        queryClient.clear()
    })

    it('deve atualizar comentário com sucesso e invalidar/cachear queries', async () => {
        const invalidateSpy = jest.spyOn(queryClient, 'invalidateQueries')
        const setQueryDataSpy = jest.spyOn(queryClient, 'setQueryData')

        const retorno = { status: 200, mensagem: 'Comentário atualizado' }
        mockAtualizarComentarioApi.mockResolvedValue(retorno as any)

        const { result } = renderHook(() => useComentarios(), {
            wrapper: createWrapper()
        })

        const resposta = await result.current.atualizarComentario('chat-1', 'msg-1', {
            ponto_critico: true
        } as any)

        expect(mockAtualizarComentarioApi).toHaveBeenCalledWith('chat-1', 'msg-1', { ponto_critico: true })
        expect(resposta).toEqual(retorno)

        expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['meus-comentarios'] })
        expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['todas-comentarios'] })
        expect(setQueryDataSpy).toHaveBeenCalledWith([['comentarios'], 'chat-1'], retorno)
    })

    it('deve propagar erro ao atualizar comentário e preencher erroAtualizarComentario', async () => {
        const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => undefined)
        const erro = new Error('Falha ao atualizar comentário')
        mockAtualizarComentarioApi.mockRejectedValue(erro)

        const { result } = renderHook(() => useComentarios(), {
            wrapper: createWrapper()
        })

        await expect(
            result.current.atualizarComentario('chat-1', 'msg-1', {
                resolvido: true
            } as any)
        ).rejects.toThrow('Falha ao atualizar comentário')

        await waitFor(() => {
            expect(result.current.erroAtualizarComentario).toEqual(erro)
        })

        consoleErrorSpy.mockRestore()
    })

    it('deve controlar loading durante atualização de comentário', async () => {
        let resolver: ((value: any) => void) | undefined
        const promise = new Promise(resolve => {
            resolver = resolve
        })
        mockAtualizarComentarioApi.mockImplementation(() => promise as any)

        const { result } = renderHook(() => useComentarios(), {
            wrapper: createWrapper()
        })

        const execucao = result.current.atualizarComentario('chat-1', 'msg-1', {} as any)

        await waitFor(() => {
            expect(result.current.isAtualizandoComentario).toBe(true)
        })

        resolver?.({ status: 200, mensagem: 'ok' })
        await execucao

        await waitFor(() => {
            expect(result.current.isAtualizandoComentario).toBe(false)
        })
    })
})
