import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'
import {
    useContadorAvaliacoes,
    useAvaliacoesGraficosMensal,
    useAvaliacoesGraficosBarra,
    useTodosComentarios
} from '../../hooks/useAvaliacoes'
import * as api from '../../infrastructure/api'

jest.mock('../../infrastructure/api', () => ({
    obterContadorAvaliacaoPorReacaoApi: jest.fn(),
    obterGraficoMensalPorAnoApi: jest.fn(),
    listarTodosComentarios: jest.fn(),
    obterGraficoBarraPorAnoApi: jest.fn()
}))

const mockedObterContador = api.obterContadorAvaliacaoPorReacaoApi as jest.MockedFunction<
    typeof api.obterContadorAvaliacaoPorReacaoApi
>
const mockedObterGraficoMensal = api.obterGraficoMensalPorAnoApi as jest.MockedFunction<
    typeof api.obterGraficoMensalPorAnoApi
>
const mockedObterGraficoBarra = api.obterGraficoBarraPorAnoApi as jest.MockedFunction<
    typeof api.obterGraficoBarraPorAnoApi
>
const mockedListarTodosComentarios = api.listarTodosComentarios as jest.MockedFunction<
    typeof api.listarTodosComentarios
>

describe('useAvaliacoes hooks', () => {
    let queryClient: QueryClient

    const createWrapper = () => {
        return ({ children }: { children: React.ReactNode }) => (
            <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
        )
    }

    beforeEach(() => {
        queryClient = new QueryClient({
            defaultOptions: {
                queries: {
                    retry: false
                }
            }
        })
        jest.clearAllMocks()
    })

    afterEach(() => {
        queryClient.clear()
    })

    describe('useContadorAvaliacoes', () => {
        it('deve carregar contador com sucesso e mapear retorno', async () => {
            mockedObterContador.mockResolvedValue({
                total: 2,
                feedbacks: [{ id: 'f1' }, { id: 'f2' }],
                pagina: 3,
                por_pagina: 50,
                total_paginas: 8
            } as any)

            const { result } = renderHook(() => useContadorAvaliacoes(2026, 'LIKED'), {
                wrapper: createWrapper()
            })

            expect(result.current.isLoading).toBe(true)

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedObterContador).toHaveBeenCalledWith(2026, 'LIKED')
            expect(result.current.total).toBe(2)
            expect(result.current.feedbacks).toEqual([{ id: 'f1' }, { id: 'f2' }])
            expect(result.current.pagina).toBe(3)
            expect(result.current.porPagina).toBe(50)
            expect(result.current.totalPaginas).toBe(8)
            expect(result.current.error).toBeNull()
        })

        it('deve retornar valores padrão quando API não retorna dados', async () => {
            mockedObterContador.mockResolvedValue(null as any)

            const { result } = renderHook(() => useContadorAvaliacoes(2026, 'DISLIKED'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.total).toBe(0)
            expect(result.current.feedbacks).toEqual([])
            expect(result.current.pagina).toBe(1)
            expect(result.current.porPagina).toBe(20)
            expect(result.current.totalPaginas).toBe(0)
        })

        it('deve permitir refetch', async () => {
            mockedObterContador.mockResolvedValue({
                total: 1,
                feedbacks: [],
                pagina: 1,
                por_pagina: 20,
                total_paginas: 1
            } as any)

            const { result } = renderHook(() => useContadorAvaliacoes(2024, 'LIKED'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })
            expect(mockedObterContador).toHaveBeenCalledTimes(1)

            await result.current.refetch()

            await waitFor(() => {
                expect(mockedObterContador).toHaveBeenCalledTimes(2)
            })
        })
    })

    describe('useAvaliacoesGraficosMensal', () => {
        it('deve carregar gráfico mensal com sucesso', async () => {
            mockedObterGraficoMensal.mockResolvedValue({
                ano: 2025,
                meses: [{ mes: 'Jan', gostei: 10, nao_gostei: 3 }],
                total_gostei: 10,
                total_nao_gostei: 3
            } as any)

            const { result } = renderHook(() => useAvaliacoesGraficosMensal(2025), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedObterGraficoMensal).toHaveBeenCalledWith(2025)
            expect(result.current.ano).toBe(2025)
            expect(result.current.meses).toHaveLength(1)
            expect(result.current.totalGostei).toBe(10)
            expect(result.current.totalNaoGostei).toBe(3)
        })

        it('deve reagir à troca de ano (queryKey)', async () => {
            mockedObterGraficoMensal
                .mockResolvedValueOnce({ ano: 2024, meses: [], total_gostei: 1, total_nao_gostei: 2 } as any)
                .mockResolvedValueOnce({ ano: 2026, meses: [], total_gostei: 5, total_nao_gostei: 6 } as any)

            const { result, rerender } = renderHook(({ ano }) => useAvaliacoesGraficosMensal(ano), {
                wrapper: createWrapper(),
                initialProps: { ano: 2024 }
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })
            expect(result.current.ano).toBe(2024)

            rerender({ ano: 2026 })

            await waitFor(() => {
                expect(result.current.ano).toBe(2026)
            })

            expect(mockedObterGraficoMensal).toHaveBeenCalledWith(2024)
            expect(mockedObterGraficoMensal).toHaveBeenCalledWith(2026)
        })

        it('deve expor erro quando a API falha', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => undefined)
            mockedObterGraficoMensal.mockRejectedValue(new Error('Falha no gráfico mensal'))

            const { result } = renderHook(() => useAvaliacoesGraficosMensal(2025), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.error).toBeInstanceOf(Error)
            consoleErrorSpy.mockRestore()
        })
    })

    describe('useAvaliacoesGraficosBarra', () => {
        it('deve carregar gráfico de barra e mapear campos', async () => {
            mockedObterGraficoBarra.mockResolvedValue({
                ano: 2026,
                reacao_filtro: 'LIKED',
                motivos_liked: ['Clara', 'Exata'],
                motivos_disliked: ['Ofensivo']
            } as any)

            const { result } = renderHook(() => useAvaliacoesGraficosBarra(2026, 3, 'LIKED'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedObterGraficoBarra).toHaveBeenCalledWith(2026, 3, 'LIKED')
            expect(result.current.ano).toBe(2026)
            expect(result.current.reacao_filtro).toBe('LIKED')
            expect(result.current.motivos_liked).toEqual(['Clara', 'Exata'])
            expect(result.current.motivos_disliked).toEqual(['Ofensivo'])
        })

        it('deve usar defaults quando retorno for vazio', async () => {
            mockedObterGraficoBarra.mockResolvedValue(null as any)

            const { result } = renderHook(() => useAvaliacoesGraficosBarra(2026, 1, 'DISLIKED'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.ano).toBe(0)
            expect(result.current.motivos_liked).toEqual([])
            expect(result.current.motivos_disliked).toEqual([])
        })
    })

    describe('useTodosComentarios', () => {
        it('deve adaptar payload de backend para frontend com fallbacks', async () => {
            mockedListarTodosComentarios.mockResolvedValue({
                total: 1,
                pagina: 2,
                por_pagina: 30,
                total_paginas: 4,
                feedbacks: [
                    {
                        chat_id: 'chat-123',
                        mensagem_id: 'msg-456',
                        usuario: '',
                        data_envio: '2026-01-10T10:00:00Z',
                        feedback: {
                            reacao: 'LIKED',
                            motivo_avaliacao: '',
                            conteudo: '',
                            ponto_critico: true,
                            observacoes_ponto_critico: 'Atenção',
                            resolvido: true,
                            motivo_resolucao: 'Tratado',
                            data_resolucao: '2026-01-11T12:00:00Z',
                            tem_historico: true,
                            ofensivo: true,
                            inveridico: false,
                            nao_ajudou: true,
                            desatualizado: false,
                            ajudou: true,
                            clara: true,
                            exata: false,
                            atualizada: true,
                            outra: false
                        }
                    }
                ]
            } as any)

            const filtros = { pagina: 2, por_pagina: 30, reacao: 'LIKED' } as any

            const { result } = renderHook(() => useTodosComentarios(filtros), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedListarTodosComentarios).toHaveBeenCalledWith(filtros)
            expect(result.current.total).toBe(1)
            expect(result.current.pagina).toBe(2)
            expect(result.current.porPagina).toBe(30)
            expect(result.current.totalPaginas).toBe(4)

            expect(result.current.comentarios).toHaveLength(1)
            const comentario = result.current.comentarios[0]
            expect(comentario.id).toBe('chat-123-msg-456')
            expect(comentario.avaliacao).toBe('Gostei')
            expect(comentario.usuario).toBe('')
            expect(comentario.motivo).toBe('')
            expect(comentario.comentarios).toBe('')
            expect(comentario.pontoCritico).toBe(true)
            expect(comentario.observacoesPontoCritico).toBe('Atenção')
            expect(comentario.resolvido).toBe(true)
            expect(comentario.tem_historico).toBe(true)
            expect((comentario as any)._ofensivo).toBe(true)
            expect((comentario as any)._naoAjudou).toBe(true)
            expect((comentario as any)._ajudou).toBe(true)
            expect((comentario as any)._clara).toBe(true)
            expect((comentario as any)._atualizada).toBe(true)
        })

        it('deve usar filtros vazios por padrão e valores default no retorno', async () => {
            mockedListarTodosComentarios.mockResolvedValue({
                feedbacks: [],
                total: 0,
                pagina: 1,
                por_pagina: 20,
                total_paginas: 0
            } as any)

            const { result } = renderHook(() => useTodosComentarios(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedListarTodosComentarios).toHaveBeenCalledWith({})
            expect(result.current.comentarios).toEqual([])
            expect(result.current.total).toBe(0)
            expect(result.current.pagina).toBe(1)
            expect(result.current.porPagina).toBe(20)
            expect(result.current.totalPaginas).toBe(0)
        })

        it('deve mapear reação diferente de LIKED para "Não gostei"', async () => {
            mockedListarTodosComentarios.mockResolvedValue({
                total: 1,
                pagina: 1,
                por_pagina: 20,
                total_paginas: 1,
                feedbacks: [
                    {
                        chat_id: 'chat-x',
                        mensagem_id: 'msg-y',
                        feedback: {
                            reacao: 'DISLIKED',
                            data_envio: '2026-01-01T00:00:00Z'
                        }
                    }
                ]
            } as any)

            const { result } = renderHook(() => useTodosComentarios(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.comentarios[0].avaliacao).toBe('Não gostei')
        })
    })
})
