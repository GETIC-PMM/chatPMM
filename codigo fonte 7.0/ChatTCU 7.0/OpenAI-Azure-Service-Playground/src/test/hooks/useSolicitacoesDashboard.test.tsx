import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'
import {
    useEstatisticasSolicitacoes,
    useGraficoMensalSolicitacoes,
    useSolicitacoesRecentes
} from '../../hooks/useSolicitacoesDashboard'
import * as api from '../../infrastructure/api'

// Mock atualizado para usar as funções consolidadas
jest.mock('../../infrastructure/api', () => ({
    obterEstatisticasSolicitacoes: jest.fn(),
    obterGraficoMensalSolicitacoes: jest.fn(),
    listarSolicitacoesRecentes: jest.fn()
}))

const mockedObterEstatisticas = api.obterEstatisticasSolicitacoes as jest.MockedFunction<
    typeof api.obterEstatisticasSolicitacoes
>
const mockedObterGrafico = api.obterGraficoMensalSolicitacoes as jest.MockedFunction<
    typeof api.obterGraficoMensalSolicitacoes
>
const mockedObterRecentes = api.listarSolicitacoesRecentes as jest.MockedFunction<typeof api.listarSolicitacoesRecentes>

describe('useSolicitacoesDashboard Hooks', () => {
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

    describe('useEstatisticasSolicitacoes', () => {
        it('deve carregar estatísticas com sucesso', async () => {
            const mockStats = {
                total: 100,
                abertas: 30,
                em_andamento: 20,
                resolvidas: 40,
                fechadas: 10
            }

            mockedObterEstatisticas.mockResolvedValue(mockStats as any)

            const { result } = renderHook(() => useEstatisticasSolicitacoes(), {
                wrapper: createWrapper()
            })

            expect(result.current.isLoading).toBe(true)
            expect(result.current.stats).toBeNull()

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.stats).toEqual(mockStats)
            expect(result.current.error).toBeNull()
            expect(mockedObterEstatisticas).toHaveBeenCalledTimes(1)
        })

        it('deve retornar null quando não há dados', async () => {
            mockedObterEstatisticas.mockResolvedValue(null as any)

            const { result } = renderHook(() => useEstatisticasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.stats).toBeNull()
        })

        it('deve permitir refetch das estatísticas', async () => {
            const mockStats = {
                total: 100,
                abertas: 30,
                em_andamento: 20,
                resolvidas: 40,
                fechadas: 10
            }

            mockedObterEstatisticas.mockResolvedValue(mockStats as any)

            const { result } = renderHook(() => useEstatisticasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedObterEstatisticas).toHaveBeenCalledTimes(1)

            await result.current.refetch()

            await waitFor(() => {
                expect(mockedObterEstatisticas).toHaveBeenCalledTimes(2)
            })
        })
    })

    describe('useGraficoMensalSolicitacoes', () => {
        it('deve carregar gráfico mensal com sucesso usando ano atual por padrão', async () => {
            const anoAtual = new Date().getFullYear()
            const mockGrafico = {
                labels: ['Jan', 'Fev', 'Mar'],
                data: [10, 20, 30]
            }

            mockedObterGrafico.mockResolvedValue(mockGrafico as any)

            const { result } = renderHook(() => useGraficoMensalSolicitacoes(), {
                wrapper: createWrapper()
            })

            expect(result.current.isLoading).toBe(true)

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.graficoData).toEqual(mockGrafico)
            expect(result.current.error).toBeNull()
            expect(mockedObterGrafico).toHaveBeenCalledWith(anoAtual)
        })

        it('deve carregar gráfico mensal com ano específico', async () => {
            const anoEspecifico = 2023
            const mockGrafico = {
                labels: ['Jan', 'Fev', 'Mar'],
                data: [15, 25, 35]
            }

            mockedObterGrafico.mockResolvedValue(mockGrafico as any)

            const { result } = renderHook(() => useGraficoMensalSolicitacoes(anoEspecifico), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.graficoData).toEqual(mockGrafico)
            expect(mockedObterGrafico).toHaveBeenCalledWith(anoEspecifico)
        })

        it('deve retornar null quando não há dados', async () => {
            mockedObterGrafico.mockResolvedValue(null as any)

            const { result } = renderHook(() => useGraficoMensalSolicitacoes(2024), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.graficoData).toBeNull()
        })

        it('deve permitir refetch do gráfico', async () => {
            const mockGrafico = {
                labels: ['Jan', 'Fev'],
                data: [10, 20]
            }

            mockedObterGrafico.mockResolvedValue(mockGrafico as any)

            const { result } = renderHook(() => useGraficoMensalSolicitacoes(2024), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedObterGrafico).toHaveBeenCalledTimes(1)

            await result.current.refetch()

            await waitFor(() => {
                expect(mockedObterGrafico).toHaveBeenCalledTimes(2)
            })
        })

        it('deve atualizar query quando ano muda', async () => {
            const mockGrafico2023 = { labels: ['Jan'], data: [10] }
            const mockGrafico2024 = { labels: ['Fev'], data: [20] }

            mockedObterGrafico
                .mockResolvedValueOnce(mockGrafico2023 as any)
                .mockResolvedValueOnce(mockGrafico2024 as any)

            const { result, rerender } = renderHook(({ ano }) => useGraficoMensalSolicitacoes(ano), {
                wrapper: createWrapper(),
                initialProps: { ano: 2023 }
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.graficoData).toEqual(mockGrafico2023)
            expect(mockedObterGrafico).toHaveBeenCalledWith(2023)

            rerender({ ano: 2024 })

            await waitFor(() => {
                expect(result.current.graficoData).toEqual(mockGrafico2024)
            })

            expect(mockedObterGrafico).toHaveBeenCalledWith(2024)
        })
    })

    describe('useSolicitacoesRecentes', () => {
        it('deve carregar solicitações recentes com limite padrão (5)', async () => {
            const mockSolicitacoes = [
                { id: '1', titulo: 'Solicitação 1' },
                { id: '2', titulo: 'Solicitação 2' },
                { id: '3', titulo: 'Solicitação 3' }
            ]

            mockedObterRecentes.mockResolvedValue(mockSolicitacoes as any)

            const { result } = renderHook(() => useSolicitacoesRecentes(), {
                wrapper: createWrapper()
            })

            expect(result.current.isLoading).toBe(true)

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.solicitacoes).toEqual(mockSolicitacoes)
            expect(result.current.error).toBeNull()
            expect(mockedObterRecentes).toHaveBeenCalledWith(5)
        })

        it('deve carregar solicitações recentes com limite customizado', async () => {
            const mockSolicitacoes = Array.from({ length: 10 }, (_, i) => ({
                id: String(i + 1),
                titulo: `Solicitação ${i + 1}`
            }))

            mockedObterRecentes.mockResolvedValue(mockSolicitacoes as any)

            const { result } = renderHook(() => useSolicitacoesRecentes(10), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.solicitacoes).toEqual(mockSolicitacoes)
            expect(mockedObterRecentes).toHaveBeenCalledWith(10)
        })

        it('deve retornar array vazio quando não há dados', async () => {
            mockedObterRecentes.mockResolvedValue(null as any)

            const { result } = renderHook(() => useSolicitacoesRecentes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.solicitacoes).toEqual([])
        })

        it('deve retornar array vazio quando API retorna undefined', async () => {
            mockedObterRecentes.mockResolvedValue(undefined as any)

            const { result } = renderHook(() => useSolicitacoesRecentes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.solicitacoes).toEqual([])
        })

        it('deve permitir refetch das solicitações', async () => {
            const mockSolicitacoes = [{ id: '1', titulo: 'Solicitação 1' }]

            mockedObterRecentes.mockResolvedValue(mockSolicitacoes as any)

            const { result } = renderHook(() => useSolicitacoesRecentes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedObterRecentes).toHaveBeenCalledTimes(1)

            await result.current.refetch()

            await waitFor(() => {
                expect(mockedObterRecentes).toHaveBeenCalledTimes(2)
            })
        })

        it('deve atualizar query quando limite muda', async () => {
            const mockSolicitacoes5 = Array.from({ length: 5 }, (_, i) => ({ id: String(i + 1) }))
            const mockSolicitacoes10 = Array.from({ length: 10 }, (_, i) => ({ id: String(i + 1) }))

            mockedObterRecentes
                .mockResolvedValueOnce(mockSolicitacoes5 as any)
                .mockResolvedValueOnce(mockSolicitacoes10 as any)

            const { result, rerender } = renderHook(({ limite }) => useSolicitacoesRecentes(limite), {
                wrapper: createWrapper(),
                initialProps: { limite: 5 }
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.solicitacoes).toEqual(mockSolicitacoes5)
            expect(mockedObterRecentes).toHaveBeenCalledWith(5)

            rerender({ limite: 10 })

            await waitFor(() => {
                expect(result.current.solicitacoes).toEqual(mockSolicitacoes10)
            })

            expect(mockedObterRecentes).toHaveBeenCalledWith(10)
        })

        it('deve lidar com limite 0', async () => {
            mockedObterRecentes.mockResolvedValue([] as any)

            const { result } = renderHook(() => useSolicitacoesRecentes(0), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedObterRecentes).toHaveBeenCalledWith(0)
        })

        it('deve lidar com limite negativo', async () => {
            mockedObterRecentes.mockResolvedValue([] as any)

            const { result } = renderHook(() => useSolicitacoesRecentes(-1), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(mockedObterRecentes).toHaveBeenCalledWith(-1)
        })
    })
})
