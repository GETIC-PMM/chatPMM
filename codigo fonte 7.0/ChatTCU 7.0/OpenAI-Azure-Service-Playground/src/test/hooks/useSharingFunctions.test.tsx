import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { deleteAllSharingChats, deleteSharingChat, getAllSharedChats } from '../../infrastructure/api'
import { useSharingFunctions } from '../../hooks/useSharingFunctions'
import { useAlert } from '../../context/AlertContext'

// Mocks
jest.mock('../../infrastructure/api')
jest.mock('../../context/AlertContext')

const mockGetAllSharedChats = getAllSharedChats as jest.MockedFunction<typeof getAllSharedChats>
const mockDeleteSharingChat = deleteSharingChat as jest.MockedFunction<typeof deleteSharingChat>
const mockDeleteAllSharingChats = deleteAllSharingChats as jest.MockedFunction<typeof deleteAllSharingChats>

const mockChats = [
    {
        id: '1',
        chat: { id: 'chat1', titulo: 'Chat 1', mensagens: [], isLoading: false },
        data_compartilhamento: new Date('2023-01-01T12:00:00'),
        usuario: 'User1',
        st_removido: false,
        arquivos: [],
        destinatarios: []
    },
    {
        id: '2',
        chat: { id: 'chat2', titulo: 'Chat 2', mensagens: [], isLoading: false },
        data_compartilhamento: new Date('2023-01-02T13:00:00'),
        usuario: 'User2',
        st_removido: false,
        arquivos: [],
        destinatarios: []
    }
]

const mockHandleAlert = jest.fn()

// Wrapper para React Query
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

    return ({ children }: { children: React.ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )
}

describe('useSharingFunctions', () => {
    beforeEach(() => {
        jest.clearAllMocks()

        // Mock do useAlert
        ;(useAlert as jest.Mock).mockReturnValue({
            handleAlert: mockHandleAlert
        })

        // Mock das APIs com sucesso por padrão
        mockGetAllSharedChats.mockResolvedValue(mockChats)
        mockDeleteSharingChat.mockResolvedValue({ mensagem: 'Chat deletado com sucesso' })
        mockDeleteAllSharingChats.mockResolvedValue({ mensagem: 'Todos os chats foram deletados' })
    })

    describe('Query de chats compartilhados', () => {
        it('carrega chats compartilhados com sucesso', async () => {
            mockGetAllSharedChats.mockResolvedValue(mockChats)

            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await waitFor(() => {
                expect(result.current.sharedChats.length).toBeGreaterThanOrEqual(0)
            })

            expect(result.current.isError).toBe(false)
            expect(mockGetAllSharedChats).toHaveBeenCalledTimes(1)
        })

        it('trata erro ao carregar chats', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})
            mockGetAllSharedChats.mockRejectedValue(new Error('Erro de rede'))

            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao carregar chats compartilhados')
            consoleErrorSpy.mockRestore()
        })
    })

    describe('Deletar chat único', () => {
        it('deleta um chat com sucesso', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.handleDeleteSingleChat('1')

            expect(mockDeleteSharingChat).toHaveBeenCalledWith('1')
            expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Chat deletado com sucesso', 1500)
        })

        it('trata erro ao deletar um chat', async () => {
            mockDeleteSharingChat.mockRejectedValue(new Error('Erro ao deletar'))

            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await expect(result.current.handleDeleteSingleChat('1')).rejects.toThrow()
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao revogar link', 1500)
        })

        it('chama handleNewChat quando o chat deletado é o share_id atual', async () => {
            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useSharingFunctions('1', mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.handleDeleteSingleChat('1')

            expect(mockDeleteSharingChat).toHaveBeenCalledWith('1')
            expect(mockHandleNewChat).toHaveBeenCalledWith()
        })

        it('não chama handleNewChat quando o chat deletado não é o share_id atual', async () => {
            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useSharingFunctions('2', mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.handleDeleteSingleChat('1')

            expect(mockDeleteSharingChat).toHaveBeenCalledWith('1')
            expect(mockHandleNewChat).not.toHaveBeenCalled()
        })
    })

    describe('Deletar todos os chats', () => {
        it('deleta todos os chats com sucesso', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.handleDeleteAllChats()

            expect(mockDeleteAllSharingChats).toHaveBeenCalledTimes(1)
            expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Todos os chats foram deletados', 1500)
        })

        it('trata erro ao deletar todos os chats', async () => {
            mockDeleteAllSharingChats.mockRejectedValue(new Error('Erro ao deletar todos'))

            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await expect(result.current.handleDeleteAllChats()).rejects.toThrow()
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao revogar todos os links', 1500)
        })

        it('chama handleNewChat com true quando deleta todos os chats', async () => {
            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useSharingFunctions('1', mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.handleDeleteAllChats()

            expect(mockDeleteAllSharingChats).toHaveBeenCalledTimes(1)
            expect(mockHandleNewChat).toHaveBeenCalledWith(true)
        })

        it('não chama handleNewChat quando não fornecido', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            // Não deve lançar erro mesmo sem handleNewChat
            await expect(result.current.handleDeleteAllChats()).resolves.not.toThrow()
        })
    })

    describe('Deletar múltiplos chats', () => {
        it('deleta múltiplos chats com sucesso', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.deleteMultipleChats(['1', '2'])

            expect(mockDeleteSharingChat).toHaveBeenCalledWith('1')
            expect(mockDeleteSharingChat).toHaveBeenCalledWith('2')
            expect(mockHandleAlert).toHaveBeenCalledWith('success', '2 Links revogados', 1500)
        })

        it('deleta um chat único via múltiplos', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.deleteMultipleChats(['1'])

            expect(mockDeleteSharingChat).toHaveBeenCalledWith('1')
            expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Este link foi revogado', 1500)
        })

        it('trata erros parciais ao deletar múltiplos chats', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            // Mock: primeiro sucesso, segundo erro
            mockDeleteSharingChat
                .mockResolvedValueOnce({ mensagem: 'Chat deletado com sucesso' })
                .mockRejectedValueOnce(new Error('Erro ao deletar'))

            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.deleteMultipleChats(['1', '2'])

            expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Este link foi revogado', 1500)
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao revogar 1 link', 1500)

            consoleErrorSpy.mockRestore()
        })

        it('trata quando todos os chats falham ao deletar', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})
            mockDeleteSharingChat.mockRejectedValue(new Error('Erro ao deletar'))

            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.deleteMultipleChats(['1', '2'])

            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao revogar 2 links', 1500)

            consoleErrorSpy.mockRestore()
        })

        it('chama handleNewChat quando um dos chats deletados é o share_id atual', async () => {
            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useSharingFunctions('1', mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.deleteMultipleChats(['1', '2'])

            expect(mockDeleteSharingChat).toHaveBeenCalledWith('1')
            expect(mockDeleteSharingChat).toHaveBeenCalledWith('2')
            expect(mockHandleNewChat).toHaveBeenCalledWith()
        })

        it('não chama handleNewChat quando nenhum chat deletado é o share_id atual', async () => {
            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useSharingFunctions('3', mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.deleteMultipleChats(['1', '2'])

            expect(mockDeleteSharingChat).toHaveBeenCalledWith('1')
            expect(mockDeleteSharingChat).toHaveBeenCalledWith('2')
            expect(mockHandleNewChat).not.toHaveBeenCalled()
        })
    })

    describe('Refetch de dados', () => {
        it('permite refazer a query manualmente', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            // Chama refetch
            result.current.refetch()

            // Verifica que a API foi chamada novamente
            await waitFor(() => {
                expect(mockGetAllSharedChats).toHaveBeenCalledTimes(2)
            })
        })
    })

    describe('Loading states', () => {
        it('mostra loading state inicial', () => {
            // Mock que nunca resolve para simular loading
            mockGetAllSharedChats.mockImplementation(() => new Promise(() => {}))

            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            expect(result.current.isLoading).toBe(true)
            expect(result.current.isError).toBe(false)
            expect(result.current.sharedChats).toEqual([])
        })
    })

    describe('Atualização otimista de cache', () => {
        it('não força refetch após deletar um chat', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            const initialCallCount = mockGetAllSharedChats.mock.calls.length

            await result.current.handleDeleteSingleChat('1')

            expect(mockGetAllSharedChats.mock.calls.length).toBe(initialCallCount)
        })

        it('não força refetch após deletar todos os chats', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            const initialCallCount = mockGetAllSharedChats.mock.calls.length

            await result.current.handleDeleteAllChats()

            expect(mockGetAllSharedChats.mock.calls.length).toBe(initialCallCount)
        })

        it('não força refetch após deletar múltiplos chats', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            const initialCallCount = mockGetAllSharedChats.mock.calls.length

            await result.current.deleteMultipleChats(['1', '2'])

            expect(mockGetAllSharedChats.mock.calls.length).toBe(initialCallCount)
        })
    })

    describe('Parâmetros do hook', () => {
        it('funciona sem share_id fornecido', async () => {
            const { result } = renderHook(() => useSharingFunctions(null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.sharedChats).toBeDefined()
        })

        it('funciona com share_id fornecido', async () => {
            const { result } = renderHook(() => useSharingFunctions('1'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.sharedChats).toBeDefined()
        })

        it('funciona sem handleNewChat fornecido', async () => {
            const { result } = renderHook(() => useSharingFunctions('1'), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            // Não deve lançar erro mesmo sem handleNewChat
            await expect(result.current.handleDeleteSingleChat('2')).resolves.not.toThrow()
        })

        it('funciona com handleNewChat fornecido', async () => {
            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useSharingFunctions('1', mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await result.current.handleDeleteSingleChat('1')
            expect(mockHandleNewChat).toHaveBeenCalled()
        })
    })
})
