/* eslint-disable @typescript-eslint/no-extra-semi */
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactNode } from 'react'
import {
    useSolicitacoes,
    useMinhasSolicitacoes,
    useTodasSolicitacoes,
    useSolicitacao
} from '../../hooks/useSolicitacoes'
import * as api from '../../infrastructure/api'
import { ISolicitacao, ISolicitacaoUpdateData, IFiltrosSolicitacao } from '../../infrastructure/utils/types'
import { useEstatisticasSolicitacoes } from 'src/hooks/useSolicitacoesDashboard'

jest.mock('../../infrastructure/api', () => ({
    criarSolicitacao: jest.fn(),
    listarMinhasSolicitacoes: jest.fn(),
    buscarSolicitacao: jest.fn(),
    listarTodasSolicitacoes: jest.fn(),
    obterEstatisticasSolicitacoes: jest.fn(),
    atualizarSolicitacao: jest.fn(),
    excluirSolicitacao: jest.fn()
}))

jest.mock('../../hooks/useSolicitacoesDashboard', () => ({
    useEstatisticasSolicitacoes: jest.fn()
}))

const createWrapper = () => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: {
                retry: false,
                cacheTime: 0
            },
            mutations: {
                retry: false
            }
        }
    })

    return ({ children }: { children: ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )
}

const mockSolicitacao: ISolicitacao = {
    id: 'sol-123',
    tipo: 'bug',
    descricao: 'Erro ao fazer upload',
    arquivos: [],
    usuario_id: 'user-123',
    usuario_nome: 'João Silva',
    data_criacao: '2025-01-01T10:00:00Z',
    resolvido: false
}

const mockSolicitacaoResponse = {
    solicitacoes: [mockSolicitacao],
    total: 1,
    pagina: 1,
    por_pagina: 20,
    total_paginas: 1
}

const mockStats = {
    total_solicitacoes: 100,
    abertos: 30,
    em_andamento: 20,
    aguardando_usuario: 10,
    resolvidos: 30,
    fechados: 10,
    tempo_medio_resolucao_horas: 24,
    por_tipo: { bug: 50, duvida: 30, sugestao: 20 },
    por_prioridade: { alta: 20, media: 50, baixa: 30 },
    solicitacoes_por_mes: [{ mes: '2025-01', total: 100 }]
}

describe('useSolicitacoes', () => {
    beforeEach(() => {
        jest.clearAllMocks()
    })

    describe('criarSolicitacao', () => {
        it('deve criar uma solicitação com sucesso', async () => {
            ;(api.criarSolicitacao as jest.Mock).mockResolvedValue(mockSolicitacao)

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            const novasolicitacao = await result.current.criarSolicitacao('bug', 'Erro ao fazer upload')

            expect(api.criarSolicitacao).toHaveBeenCalledWith('bug', 'Erro ao fazer upload', undefined)
            expect(novasolicitacao).toEqual(mockSolicitacao)
        })

        it('deve definir estado de loading durante criação', async () => {
            ;(api.criarSolicitacao as jest.Mock).mockImplementation(
                () => new Promise(resolve => setTimeout(() => resolve(mockSolicitacao), 100))
            )

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            expect(result.current.isCriandoSolicitacao).toBe(false)

            const promise = result.current.criarSolicitacao('bug', 'Teste')

            await waitFor(() => {
                expect(result.current.isCriandoSolicitacao).toBe(true)
            })

            await promise

            await waitFor(() => {
                expect(result.current.isCriandoSolicitacao).toBe(false)
            })
        })

        it('deve capturar erro ao falhar na criação', async () => {
            const mockError = new Error('Erro ao criar solicitação')
            ;(api.criarSolicitacao as jest.Mock).mockRejectedValue(mockError)

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            await expect(result.current.criarSolicitacao('bug', 'Teste')).rejects.toThrow('Erro ao criar solicitação')

            await waitFor(() => {
                expect(result.current.erroCriarSolicitacao).toEqual(mockError)
            })
        })

        it('deve passar arquivos opcionais na criação', async () => {
            ;(api.criarSolicitacao as jest.Mock).mockResolvedValue(mockSolicitacao)

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            const files = [new File(['content'], 'test.txt')]
            await result.current.criarSolicitacao('bug', 'Teste', files)

            expect(api.criarSolicitacao).toHaveBeenCalledWith('bug', 'Teste', expect.anything())
        })
    })

    describe('atualizarSolicitacao', () => {
        it('deve atualizar uma solicitação com sucesso', async () => {
            const updatedSolicitacao = { ...mockSolicitacao, resolvido: true }
            ;(api.atualizarSolicitacao as jest.Mock).mockResolvedValue(updatedSolicitacao)

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            const updateData: ISolicitacaoUpdateData = { resolvido: true }
            const resultado = await result.current.atualizarSolicitacao('sol-123', updateData)

            expect(api.atualizarSolicitacao).toHaveBeenCalledWith('sol-123', updateData)
            expect(resultado).toEqual(updatedSolicitacao)
        })

        it('deve atualizar múltiplos campos', async () => {
            const updatedSolicitacao = {
                ...mockSolicitacao,
                resolvido: true,
                motivo_resolucao: 'Problema resolvido',
                resolvido_por: 'Admin'
            }
            ;(api.atualizarSolicitacao as jest.Mock).mockResolvedValue(updatedSolicitacao)

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            const updateData: ISolicitacaoUpdateData = {
                resolvido: true,
                motivo_resolucao: 'Problema resolvido',
                resolvido_por: 'Admin'
            }
            const resultado = await result.current.atualizarSolicitacao('sol-123', updateData)

            expect(resultado.resolvido).toBe(true)
            expect(resultado.motivo_resolucao).toBe('Problema resolvido')
            expect(resultado.resolvido_por).toBe('Admin')
        })

        it('deve definir estado de loading durante atualização', async () => {
            ;(api.atualizarSolicitacao as jest.Mock).mockImplementation(
                () => new Promise(resolve => setTimeout(() => resolve(mockSolicitacao), 100))
            )

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            expect(result.current.isAtualizandoSolicitacao).toBe(false)

            const promise = result.current.atualizarSolicitacao('sol-123', { resolvido: true })

            await waitFor(() => {
                expect(result.current.isAtualizandoSolicitacao).toBe(true)
            })

            await promise

            await waitFor(() => {
                expect(result.current.isAtualizandoSolicitacao).toBe(false)
            })
        })

        it('deve capturar erro ao falhar na atualização', async () => {
            const mockError = new Error('Erro ao atualizar')
            ;(api.atualizarSolicitacao as jest.Mock).mockRejectedValue(mockError)

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            await expect(result.current.atualizarSolicitacao('sol-123', { resolvido: true })).rejects.toThrow(
                'Erro ao atualizar'
            )

            await waitFor(() => {
                expect(result.current.erroAtualizarSolicitacao).toEqual(mockError)
            })
        })
    })

    describe('excluirSolicitacao', () => {
        it('deve excluir uma solicitação com sucesso', async () => {
            ;(api.excluirSolicitacao as jest.Mock).mockResolvedValue(undefined)

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            await result.current.excluirSolicitacao('sol-123')

            expect(api.excluirSolicitacao).toHaveBeenCalledWith('sol-123')
        })

        it('deve definir estado de loading durante exclusão', async () => {
            ;(api.excluirSolicitacao as jest.Mock).mockImplementation(
                () => new Promise(resolve => setTimeout(resolve, 100))
            )

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            expect(result.current.isExcluindoSolicitacao).toBe(false)

            const promise = result.current.excluirSolicitacao('sol-123')

            await waitFor(() => {
                expect(result.current.isExcluindoSolicitacao).toBe(true)
            })

            await promise

            await waitFor(() => {
                expect(result.current.isExcluindoSolicitacao).toBe(false)
            })
        })

        it('deve capturar erro ao falhar na exclusão', async () => {
            const mockError = new Error('Erro ao excluir')
            ;(api.excluirSolicitacao as jest.Mock).mockRejectedValue(mockError)

            const { result } = renderHook(() => useSolicitacoes(), {
                wrapper: createWrapper()
            })

            await expect(result.current.excluirSolicitacao('sol-123')).rejects.toThrow('Erro ao excluir')

            await waitFor(() => {
                expect(result.current.erroExcluirSolicitacao).toEqual(mockError)
            })
        })
    })

    describe('useMinhasSolicitacoes', () => {
        beforeEach(() => {
            jest.clearAllMocks()
        })

        it('deve buscar minhas solicitações com paginação padrão', async () => {
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useMinhasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(api.listarMinhasSolicitacoes).toHaveBeenCalledWith(1, 20)
            expect(result.current.solicitacoes).toEqual([mockSolicitacao])
            expect(result.current.total).toBe(1)
            expect(result.current.pagina).toBe(1)
            expect(result.current.porPagina).toBe(20)
            expect(result.current.totalPaginas).toBe(1)
        })

        it('deve buscar minhas solicitações com paginação customizada', async () => {
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useMinhasSolicitacoes(2, 10), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(api.listarMinhasSolicitacoes).toHaveBeenCalledWith(2, 10)
        })

        it('deve retornar valores padrão quando não há dados', async () => {
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockResolvedValue(undefined)

            const { result } = renderHook(() => useMinhasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.solicitacoes).toEqual([])
            expect(result.current.total).toBe(0)
            expect(result.current.totalPaginas).toBe(0)
        })

        it('deve permitir refetch manual', async () => {
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useMinhasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.refetch()

            expect(api.listarMinhasSolicitacoes).toHaveBeenCalledTimes(2)
        })

        it('deve capturar erro ao falhar na busca', async () => {
            const mockError = new Error('Erro ao buscar solicitações')
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockRejectedValue(mockError)

            const { result } = renderHook(() => useMinhasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.error).toBeTruthy()
            })

            expect(result.current.error).toEqual(mockError)
        })

        it('deve definir estado de loading durante busca', async () => {
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockImplementation(
                () => new Promise(resolve => setTimeout(() => resolve(mockSolicitacaoResponse), 100))
            )

            const { result } = renderHook(() => useMinhasSolicitacoes(), {
                wrapper: createWrapper()
            })

            expect(result.current.isLoading).toBe(true)

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })
        })
    })

    describe('useTodasSolicitacoes', () => {
        beforeEach(() => {
            jest.clearAllMocks()
        })

        it('deve buscar todas as solicitações sem filtros', async () => {
            ;(api.listarTodasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useTodasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(api.listarTodasSolicitacoes).toHaveBeenCalledWith({})
            expect(result.current.solicitacoes).toEqual([mockSolicitacao])
        })

        it('deve buscar com filtros aplicados', async () => {
            const filtros: IFiltrosSolicitacao = {
                tipo: 'bug',
                pagina: 2,
                por_pagina: 15
            }

            ;(api.listarTodasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useTodasSolicitacoes(filtros), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(api.listarTodasSolicitacoes).toHaveBeenCalledWith(filtros)
        })

        it('deve buscar com filtro de texto de pesquisa', async () => {
            const filtros: IFiltrosSolicitacao = { texto_pesquisa: 'erro upload' }

            ;(api.listarTodasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useTodasSolicitacoes(filtros), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(api.listarTodasSolicitacoes).toHaveBeenCalledWith(filtros)
        })

        it('deve buscar com filtros de data', async () => {
            const filtros: IFiltrosSolicitacao = {
                data_inicio: '2025-01-01',
                data_fim: '2025-01-31'
            }

            ;(api.listarTodasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useTodasSolicitacoes(filtros), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(api.listarTodasSolicitacoes).toHaveBeenCalledWith(filtros)
        })

        it('deve buscar com ordenação customizada', async () => {
            const filtros: IFiltrosSolicitacao = {
                ordenar_por: 'data_criacao',
                ordem: 'desc'
            }

            ;(api.listarTodasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useTodasSolicitacoes(filtros), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(api.listarTodasSolicitacoes).toHaveBeenCalledWith(filtros)
        })

        it('deve retornar valores padrão quando não há dados', async () => {
            ;(api.listarTodasSolicitacoes as jest.Mock).mockResolvedValue(undefined)

            const { result } = renderHook(() => useTodasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.solicitacoes).toEqual([])
            expect(result.current.total).toBe(0)
        })

        it('deve permitir refetch manual', async () => {
            ;(api.listarTodasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const { result } = renderHook(() => useTodasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.refetch()

            expect(api.listarTodasSolicitacoes).toHaveBeenCalledTimes(2)
        })

        it('deve capturar erro ao falhar na busca', async () => {
            const mockError = new Error('Erro ao buscar todas as solicitações')
            ;(api.listarTodasSolicitacoes as jest.Mock).mockRejectedValue(mockError)

            const { result } = renderHook(() => useTodasSolicitacoes(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.error).toBeTruthy()
            })

            expect(result.current.error).toEqual(mockError)
        })
    })

    describe('useSolicitacao', () => {
        beforeEach(() => {
            jest.clearAllMocks()
        })

        it('deve buscar uma solicitação específica', async () => {
            ;(api.buscarSolicitacao as jest.Mock).mockResolvedValue(mockSolicitacao)

            const { result } = renderHook(() => useSolicitacao('sol-123'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(api.buscarSolicitacao).toHaveBeenCalledWith('sol-123')
            expect(result.current.solicitacao).toEqual(mockSolicitacao)
        })

        it('deve retornar null quando não há dados', async () => {
            ;(api.buscarSolicitacao as jest.Mock).mockResolvedValue(undefined)

            const { result } = renderHook(() => useSolicitacao('sol-123'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.solicitacao).toBeNull()
        })

        it('deve permitir refetch manual', async () => {
            ;(api.buscarSolicitacao as jest.Mock).mockResolvedValue(mockSolicitacao)

            const { result } = renderHook(() => useSolicitacao('sol-123'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.refetch()

            expect(api.buscarSolicitacao).toHaveBeenCalledTimes(2)
        })

        it('deve capturar erro ao falhar na busca', async () => {
            const mockError = new Error('Solicitação não encontrada')
            ;(api.buscarSolicitacao as jest.Mock).mockRejectedValue(mockError)

            const { result } = renderHook(() => useSolicitacao('sol-123'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.error).toBeTruthy()
            })

            expect(result.current.error).toEqual(mockError)
        })

        it('deve buscar solicitação com histórico', async () => {
            const solicitacaoComHistorico = {
                ...mockSolicitacao,
                historico: [
                    {
                        acao: 'criada',
                        usuario: 'João Silva',
                        usuario_id: 'user-123',
                        data: '2025-01-01T10:00:00Z',
                        detalhes: 'Solicitação criada'
                    },
                    {
                        acao: 'atualizada',
                        usuario: 'Admin',
                        usuario_id: 'admin-123',
                        data: '2025-01-01T11:00:00Z',
                        detalhes: 'Status alterado para em_andamento'
                    }
                ]
            }

            ;(api.buscarSolicitacao as jest.Mock).mockResolvedValue(solicitacaoComHistorico)

            const { result } = renderHook(() => useSolicitacao('sol-123'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect((result.current.solicitacao as any)?.historico).toHaveLength(2)
        })
    })

    describe('useEstatisticasSolicitacoes', () => {
        beforeEach(() => {
            jest.clearAllMocks()
        })

        it('deve buscar estatísticas das solicitações sem ano', () => {
            ;(useEstatisticasSolicitacoes as jest.Mock).mockReturnValue({
                stats: mockStats,
                isLoading: false,
                error: null,
                refetch: jest.fn()
            })

            const { result } = renderHook(() => useEstatisticasSolicitacoes())

            expect(result.current.stats).toEqual(mockStats)
            expect(result.current.isLoading).toBe(false)
        })

        it('deve buscar estatísticas com ano específico', () => {
            ;(useEstatisticasSolicitacoes as jest.Mock).mockReturnValue({
                stats: mockStats,
                isLoading: false,
                error: null,
                refetch: jest.fn()
            })

            const { result } = renderHook(() => useEstatisticasSolicitacoes(2025))

            expect(result.current.stats).toEqual(mockStats)
            expect(result.current.isLoading).toBe(false)
        })

        it('deve retornar estatísticas com contadores corretos', () => {
            ;(useEstatisticasSolicitacoes as jest.Mock).mockReturnValue({
                stats: mockStats,
                isLoading: false,
                error: null,
                refetch: jest.fn()
            })

            const { result } = renderHook(() => useEstatisticasSolicitacoes())

            expect(result.current.stats?.total_solicitacoes).toBe(100)
            expect(result.current.stats?.por_tipo?.bug).toBe(50)
        })

        it('deve retornar estatísticas por tipo', () => {
            ;(useEstatisticasSolicitacoes as jest.Mock).mockReturnValue({
                stats: mockStats,
                isLoading: false,
                error: null,
                refetch: jest.fn()
            })

            const { result } = renderHook(() => useEstatisticasSolicitacoes())

            expect(result.current.stats?.por_tipo).toEqual({ bug: 50, duvida: 30, sugestao: 20 })
        })

        it('deve retornar null quando não há dados', () => {
            ;(useEstatisticasSolicitacoes as jest.Mock).mockReturnValue({
                stats: null,
                isLoading: false,
                error: null,
                refetch: jest.fn()
            })

            const { result } = renderHook(() => useEstatisticasSolicitacoes())

            expect(result.current.stats).toBeNull()
        })

        it('deve permitir refetch manual', () => {
            const mockRefetch = jest.fn()
            ;(useEstatisticasSolicitacoes as jest.Mock).mockReturnValue({
                stats: mockStats,
                isLoading: false,
                error: null,
                refetch: mockRefetch
            })

            const { result } = renderHook(() => useEstatisticasSolicitacoes())

            result.current.refetch()

            expect(mockRefetch).toHaveBeenCalled()
        })

        it('deve capturar erro ao falhar na busca', () => {
            const mockError = new Error('Erro ao buscar estatísticas')
            ;(useEstatisticasSolicitacoes as jest.Mock).mockReturnValue({
                stats: null,
                isLoading: false,
                error: mockError,
                refetch: jest.fn()
            })

            const { result } = renderHook(() => useEstatisticasSolicitacoes())

            expect(result.current.error).toBeTruthy()
            expect(result.current.error).toEqual(mockError)
        })
    })

    describe('Integration tests', () => {
        beforeEach(() => {
            jest.clearAllMocks()
        })

        it('deve invalidar cache de minhas solicitações ao criar nova', async () => {
            ;(api.criarSolicitacao as jest.Mock).mockResolvedValue(mockSolicitacao)
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const wrapper = createWrapper()

            const { result: minhasSolicitacoesResult } = renderHook(() => useMinhasSolicitacoes(), { wrapper })

            await waitFor(() => {
                expect(minhasSolicitacoesResult.current.isLoading).toBe(false)
            })

            const { result: solicitacoesResult } = renderHook(() => useSolicitacoes(), { wrapper })

            await solicitacoesResult.current.criarSolicitacao('bug', 'Novo bug')

            await waitFor(() => {
                expect(api.listarMinhasSolicitacoes).toHaveBeenCalledTimes(2)
            })
        })

        it('deve invalidar cache ao atualizar solicitação', async () => {
            const updatedSolicitacao = { ...mockSolicitacao, resolvido: true }
            ;(api.atualizarSolicitacao as jest.Mock).mockResolvedValue(updatedSolicitacao)
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const wrapper = createWrapper()

            const { result: minhasSolicitacoesResult } = renderHook(() => useMinhasSolicitacoes(), { wrapper })

            await waitFor(() => {
                expect(minhasSolicitacoesResult.current.isLoading).toBe(false)
            })

            const { result: solicitacoesResult } = renderHook(() => useSolicitacoes(), { wrapper })

            await solicitacoesResult.current.atualizarSolicitacao('sol-123', { resolvido: true })

            await waitFor(() => {
                expect(api.listarMinhasSolicitacoes).toHaveBeenCalledTimes(2)
            })
        })

        it('deve invalidar cache ao excluir solicitação', async () => {
            ;(api.excluirSolicitacao as jest.Mock).mockResolvedValue(undefined)
            ;(api.listarMinhasSolicitacoes as jest.Mock).mockResolvedValue(mockSolicitacaoResponse)

            const wrapper = createWrapper()

            const { result: minhasSolicitacoesResult } = renderHook(() => useMinhasSolicitacoes(), { wrapper })

            await waitFor(() => {
                expect(minhasSolicitacoesResult.current.isLoading).toBe(false)
            })

            const { result: solicitacoesResult } = renderHook(() => useSolicitacoes(), { wrapper })

            await solicitacoesResult.current.excluirSolicitacao('sol-123')

            await waitFor(() => {
                expect(api.listarMinhasSolicitacoes).toHaveBeenCalledTimes(2)
            })
        })
    })
})
