import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AxiosError } from 'axios'
import { useStoreMutations, MutationHandlers } from 'src/hooks/useStoreMutations'
import { deleteAgente, findAgenteById, inserirAgente, updateAgente } from 'src/infrastructure/api'

jest.mock('src/infrastructure/api', () => ({
    inserirAgente: jest.fn(),
    deleteAgente: jest.fn(),
    findAgenteById: jest.fn(),
    updateAgente: jest.fn()
}))

const mockedInserirAgente = inserirAgente as jest.MockedFunction<typeof inserirAgente>
const mockedDeleteAgente = deleteAgente as jest.MockedFunction<typeof deleteAgente>
const mockedFindAgenteById = findAgenteById as jest.MockedFunction<typeof findAgenteById>
const mockedUpdateAgente = updateAgente as jest.MockedFunction<typeof updateAgente>

describe('useStoreMutations', () => {
    let queryClient: QueryClient
    let handlers: MutationHandlers

    const wrapper = ({ children }: { children: React.ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )

    beforeEach(() => {
        queryClient = new QueryClient({
            defaultOptions: {
                queries: { retry: false },
                mutations: { retry: false }
            }
        })
        handlers = {
            onSuccess: jest.fn(),
            onError: jest.fn()
        }
        jest.clearAllMocks()
    })

    afterEach(() => {
        queryClient.clear()
    })

    describe('mutateSaveAgent', () => {
        it('should call inserirAgente and invoke onSuccess handler on successful save', async () => {
            const mockData = { nome: 'Test Agent' }
            mockedInserirAgente.mockResolvedValueOnce({ data: mockData })

            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            result.current.mutateSaveAgent.mutate(mockData)

            await waitFor(() => {
                expect(result.current.mutateSaveAgent.isSuccess).toBe(true)
            })

            expect(mockedInserirAgente).toHaveBeenCalledWith(mockData)
            expect(handlers.onSuccess).toHaveBeenCalledWith('Agente criado com sucesso!')
            expect(handlers.onError).not.toHaveBeenCalled()
        })

        it('should invoke onError handler when inserirAgente fails', async () => {
            const errorMessage = 'Erro ao criar agente'
            const axiosError: Partial<AxiosError> = {
                response: {
                    status: 400,
                    data: { mensagem: errorMessage },
                    statusText: 'Bad Request',
                    headers: {},
                    config: {} as any
                }
            }
            mockedInserirAgente.mockRejectedValueOnce(axiosError)

            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            result.current.mutateSaveAgent.mutate({ nome: 'Test' })

            await waitFor(() => {
                expect(result.current.mutateSaveAgent.isError).toBe(true)
            })

            expect(handlers.onError).toHaveBeenCalledWith(errorMessage)
            expect(handlers.onSuccess).not.toHaveBeenCalled()
        })
    })

    describe('mutateDeleteAgent', () => {
        it('should call deleteAgente and invoke onSuccess handler on successful delete', async () => {
            const mockAgente = { id: '123' }
            mockedDeleteAgente.mockResolvedValueOnce({ data: {} })

            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            result.current.mutateDeleteAgent.mutate(mockAgente)

            await waitFor(() => {
                expect(result.current.mutateDeleteAgent.isSuccess).toBe(true)
            })

            expect(mockedDeleteAgente).toHaveBeenCalledWith(mockAgente)
            expect(handlers.onSuccess).toHaveBeenCalledWith('Agente excluido com sucesso!')
            expect(handlers.onError).not.toHaveBeenCalled()
        })

        it('should invoke onError handler when deleteAgente fails', async () => {
            const errorMessage = 'Erro ao excluir agente'
            const axiosError: Partial<AxiosError> = {
                response: {
                    status: 404,
                    data: { mensagem: errorMessage },
                    statusText: 'Not Found',
                    headers: {},
                    config: {} as any
                }
            }
            mockedDeleteAgente.mockRejectedValueOnce(axiosError)

            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            result.current.mutateDeleteAgent.mutate({ id: '123' })

            await waitFor(() => {
                expect(result.current.mutateDeleteAgent.isError).toBe(true)
            })

            expect(handlers.onError).toHaveBeenCalledWith(errorMessage)
            expect(handlers.onSuccess).not.toHaveBeenCalled()
        })
    })

    describe('mutateFindAgentById', () => {
        it('should call findAgenteById and return data on success', async () => {
            const mockAgente = { id: '123', nome: 'Test Agent' }
            mockedFindAgenteById.mockResolvedValueOnce({ data: mockAgente })

            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            result.current.mutateFindAgentById.mutate('123')

            await waitFor(() => {
                expect(result.current.mutateFindAgentById.isSuccess).toBe(true)
            })

            expect(mockedFindAgenteById).toHaveBeenCalledWith('123')
            expect(result.current.mutateFindAgentById.data).toEqual({ data: mockAgente })
            expect(handlers.onError).not.toHaveBeenCalled()
        })

        it('should invoke onError handler when findAgenteById fails', async () => {
            const errorMessage = 'Agente não encontrado'
            const axiosError: Partial<AxiosError> = {
                response: {
                    status: 404,
                    data: { mensagem: errorMessage },
                    statusText: 'Not Found',
                    headers: {},
                    config: {} as any
                }
            }
            mockedFindAgenteById.mockRejectedValueOnce(axiosError)

            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            result.current.mutateFindAgentById.mutate('123')

            await waitFor(() => {
                expect(result.current.mutateFindAgentById.isError).toBe(true)
            })

            expect(handlers.onError).toHaveBeenCalledWith(errorMessage)
        })
    })

    describe('mutateUpdateAgent', () => {
        it('should call updateAgente and invoke onSuccess handler on successful update', async () => {
            const mockAgente = { id: '123', nome: 'Updated Agent' }
            mockedUpdateAgente.mockResolvedValueOnce({ data: mockAgente })

            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            result.current.mutateUpdateAgent.mutate(mockAgente)

            await waitFor(() => {
                expect(result.current.mutateUpdateAgent.isSuccess).toBe(true)
            })

            expect(mockedUpdateAgente).toHaveBeenCalledWith(mockAgente)
            expect(handlers.onSuccess).toHaveBeenCalledWith('Agente alterado com sucesso!')
            expect(handlers.onError).not.toHaveBeenCalled()
        })

        it('should invoke onError handler when updateAgente fails', async () => {
            const errorMessage = 'Erro ao atualizar agente'
            const axiosError: Partial<AxiosError> = {
                response: {
                    status: 500,
                    data: { mensagem: errorMessage },
                    statusText: 'Internal Server Error',
                    headers: {},
                    config: {} as any
                }
            }
            mockedUpdateAgente.mockRejectedValueOnce(axiosError)

            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            result.current.mutateUpdateAgent.mutate({ id: '123' })

            await waitFor(() => {
                expect(result.current.mutateUpdateAgent.isError).toBe(true)
            })

            expect(handlers.onError).toHaveBeenCalledWith(errorMessage)
            expect(handlers.onSuccess).not.toHaveBeenCalled()
        })
    })

    describe('all mutations', () => {
        it('should return all four mutation objects', () => {
            const { result } = renderHook(() => useStoreMutations(handlers), { wrapper })

            expect(result.current).toHaveProperty('mutateSaveAgent')
            expect(result.current).toHaveProperty('mutateDeleteAgent')
            expect(result.current).toHaveProperty('mutateFindAgentById')
            expect(result.current).toHaveProperty('mutateUpdateAgent')
        })
    })
})
