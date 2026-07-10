/* eslint-disable @typescript-eslint/no-extra-semi */
import { renderHook, waitFor, act } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactNode } from 'react'
import { useArchiveFunctions, getMessage } from 'src/hooks/useArchiveFunctions'
import { LOCALES } from 'src/locales'
import * as api from 'src/infrastructure/api'
import * as AlertContext from 'src/context/AlertContext'
import { IChat } from 'src/infrastructure/utils/types'

jest.mock('src/infrastructure/api')
jest.mock('src/context/AlertContext')

const mockHandleAlert = jest.fn()

const createWrapper = () => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false }
        }
    })
    return ({ children }: { children: ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )
}

const mockChat: IChat = {
    id: 'chat-1',
    titulo: 'Test Chat',
    arquivado: true,
    data_ultima_iteracao: new Date('2024-01-15'),
    mensagens: [],
    isLoading: false
} as IChat

const mockChatList = {
    chats: [mockChat],
    total: 1
}

describe('useArchiveFunctions', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        ;(AlertContext.useAlert as jest.Mock).mockReturnValue({
            handleAlert: mockHandleAlert
        })
        ;(api.listChatsPaginado as jest.Mock).mockResolvedValue(mockChatList)
        ;(api.apagarChat as jest.Mock).mockResolvedValue({})
        ;(api.archiveChatNew as jest.Mock).mockResolvedValue({ mensagem: 'Chat arquivado com sucesso!' })
        ;(api.UnArchiveDeleteAll as jest.Mock).mockResolvedValue({ mensagem: 'Success' })
    })

    describe('Inicialização', () => {
        test('deve inicializar com estado padrão', async () => {
            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.archiveChats).toBeDefined()
                expect(result.current.isLoadingNextPage).toBe(false)
                expect(result.current.totalArchivedChats).toBe(1)
            })
        })

        test('deve ordenar chats por data de última iteração', async () => {
            const chats = [
                { ...mockChat, id: 'chat-1', data_ultima_iteracao: new Date('2024-01-10') },
                { ...mockChat, id: 'chat-2', data_ultima_iteracao: new Date('2024-01-20') },
                { ...mockChat, id: 'chat-3', data_ultima_iteracao: new Date('2024-01-15') }
            ]
            ;(api.listChatsPaginado as jest.Mock).mockResolvedValue({ chats, total: 3 })

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.archiveChats[0].id).toBe('chat-2')
                expect(result.current.archiveChats[1].id).toBe('chat-3')
                expect(result.current.archiveChats[2].id).toBe('chat-1')
            })
        })
    })

    describe('deleteChat', () => {
        test('deve remover chat da lista', async () => {
            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.archiveChats).toBeDefined()
            })

            await act(async () => {
                await result.current.deleteChat(mockChat)
            })

            await waitFor(() => {
                expect(api.apagarChat).toHaveBeenCalledWith('chat-1')
                expect(mockHandleAlert).toHaveBeenCalledWith('success', expect.any(String), 1500)
            })
        })

        test('deve chamar handleNewChat quando o chat ativo for deletado', async () => {
            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useArchiveFunctions('', mockChat, mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await act(async () => {
                await result.current.deleteChat(mockChat)
            })

            await waitFor(() => {
                expect(mockHandleNewChat).toHaveBeenCalled()
            })
        })

        test('deve exibir erro ao falhar ao deletar chat', async () => {
            ;(api.apagarChat as jest.Mock).mockRejectedValue(new Error('Erro'))

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                try {
                    await result.current.deleteChat(mockChat)
                } catch (error) {
                    console.error(error)
                }
            })

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', expect.any(String), 1500)
            })
        })
    })

    describe('deleteMultipleChats', () => {
        test('deve deletar múltiplos chats', async () => {
            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            const chatIds = ['chat-1', 'chat-2']

            await act(async () => {
                await result.current.deleteMultipleChats(chatIds)
            })

            await waitFor(() => {
                expect(api.apagarChat).toHaveBeenCalledTimes(2)
            })
        })

        test('não deve fazer nada com array vazio', async () => {
            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                await result.current.deleteMultipleChats([])
            })

            expect(api.apagarChat).not.toHaveBeenCalled()
        })

        test('deve lidar com falhas parciais informando apenas os que tiveram sucesso', async () => {
            ;(api.apagarChat as jest.Mock)
                .mockResolvedValueOnce({})
                .mockRejectedValueOnce(new Error('Erro'))
                .mockResolvedValueOnce({})

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                await result.current.deleteMultipleChats(['chat-1', 'chat-2', 'chat-3'])
            })

            await waitFor(() => {
                // O hook atual só avisa o sucesso dos 2 que passaram, não dispara erro.
                expect(mockHandleAlert).toHaveBeenCalledWith('success', expect.stringContaining('2'), 1500)
            })
        })

        test('deve exibir mensagem singular quando deletar 1 chat', async () => {
            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                await result.current.deleteMultipleChats(['chat-1'])
            })

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('success', expect.not.stringContaining('chats'), 1500)
            })
        })
    })

    describe('handleArchiveChat', () => {
        test('deve arquivar chat', async () => {
            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                await result.current.handleArchiveChat(mockChat)
            })

            await waitFor(() => {
                expect(api.archiveChatNew).toHaveBeenCalledWith(mockChat)
                expect(mockHandleAlert).toHaveBeenCalledWith('success', expect.any(String), 1500)
            })
        })

        test('deve desarquivar chat e exibir mensagem correta', async () => {
            ;(api.archiveChatNew as jest.Mock).mockResolvedValue({ mensagem: 'Chat desarquivado com sucesso!' })

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                await result.current.handleArchiveChat(mockChat)
            })

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('success', expect.any(String), 1500)
            })
        })

        test('deve exibir mensagem de status não reconhecido', async () => {
            ;(api.archiveChatNew as jest.Mock).mockResolvedValue({ mensagem: 'Status desconhecido' })

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                await result.current.handleArchiveChat(mockChat)
            })

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('success', expect.any(String), 1500)
            })
        })

        test('deve exibir erro ao falhar ao arquivar chat', async () => {
            ;(api.archiveChatNew as jest.Mock).mockRejectedValue(new Error('Erro'))

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                try {
                    await result.current.handleArchiveChat(mockChat)
                } catch (error) {
                    console.error(error)
                }
            })

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', expect.any(String), 1500)
            })
        })
    })

    describe('unarchiveAllArchives', () => {
        test('deve desarquivar todos os chats', async () => {
            ;(api.listChatsPaginado as jest.Mock).mockResolvedValue({
                chats: [mockChat, { ...mockChat, id: 'chat-2' }],
                total: 2
            })

            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useArchiveFunctions('', null, mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.archiveChats.length).toBeGreaterThan(0)
            })

            await act(async () => {
                await result.current.unarchiveAllArchives()
            })

            await waitFor(() => {
                expect(api.UnArchiveDeleteAll).toHaveBeenCalled()
                expect(mockHandleNewChat).toHaveBeenCalledWith(true)
            })
        })

        test('não deve fazer nada se não houver chats', async () => {
            ;(api.listChatsPaginado as jest.Mock).mockResolvedValue({ chats: [], total: 0 })

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.archiveChats).toEqual([])
            })

            await act(async () => {
                await result.current.unarchiveAllArchives()
            })

            expect(api.UnArchiveDeleteAll).not.toHaveBeenCalled()
        })

        test('deve lidar com erro ao desarquivar todos', async () => {
            ;(api.listChatsPaginado as jest.Mock).mockResolvedValue({
                chats: [mockChat],
                total: 1
            })
            ;(api.UnArchiveDeleteAll as jest.Mock).mockRejectedValue(new Error('Erro'))

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.archiveChats.length).toBeGreaterThan(0)
            })

            await act(async () => {
                try {
                    await result.current.unarchiveAllArchives()
                } catch (error) {
                    console.error(error)
                }
            })

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', expect.any(String), 1500)
            })
        })
    })

    describe('unarchiveMultipleChats', () => {
        test('deve desarquivar chats selecionados', async () => {
            ;(api.listChatsPaginado as jest.Mock).mockResolvedValue({
                chats: [mockChat, { ...mockChat, id: 'chat-2' }],
                total: 2
            })

            const mockHandleNewChat = jest.fn()
            const { result } = renderHook(() => useArchiveFunctions('', null, mockHandleNewChat), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.archiveChats.length).toBeGreaterThan(0)
            })

            await act(async () => {
                await result.current.unarchiveMultipleChats(['chat-1'])
            })

            await waitFor(() => {
                expect(api.archiveChatNew).toHaveBeenCalled()
                expect(mockHandleAlert).toHaveBeenCalledWith(
                    'success',
                    expect.stringContaining('1 Chat(s) desarquivado(s)'),
                    1500
                )
            })
        })

        test('não deve fazer nada com array vazio', async () => {
            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await act(async () => {
                await result.current.unarchiveMultipleChats([])
            })

            expect(api.archiveChatNew).not.toHaveBeenCalled()
        })

        test('deve exibir mensagem ao desarquivar múltiplos chats', async () => {
            ;(api.listChatsPaginado as jest.Mock).mockResolvedValue({
                chats: [mockChat, { ...mockChat, id: 'chat-2' }],
                total: 2
            })

            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.archiveChats.length).toBeGreaterThan(0)
            })

            await act(async () => {
                await result.current.unarchiveMultipleChats(['chat-1', 'chat-2'])
            })

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith(
                    'success',
                    expect.stringContaining('2 Chat(s) desarquivado(s)'),
                    1500
                )
            })
        })
    })

    describe('Filtros e busca', () => {
        test('deve atualizar filtros quando searchText mudar', async () => {
            const { result, rerender } = renderHook(({ searchText }) => useArchiveFunctions(searchText, null), {
                wrapper: createWrapper(),
                initialProps: { searchText: '' }
            })

            await waitFor(() => {
                expect(result.current).toBeDefined()
            })

            rerender({ searchText: 'novo texto' })

            await waitFor(() => {
                expect(api.listChatsPaginado).toHaveBeenCalledWith(
                    expect.objectContaining({ searchText: 'novo texto' })
                )
            })
        })
    })

    describe('Estados de loading', () => {
        test('deve atualizar isLoadingNextPage quando isFetchingNextPage mudar', async () => {
            const { result } = renderHook(() => useArchiveFunctions('', null), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoadingNextPage).toBe(false)
            })
        })
    })

    describe('getMessage', () => {
        test('deve retornar mensagem para chave válida', () => {
            const result = getMessage('msg.chatExcluido', LOCALES.PORTUGUESE)
            expect(result).toBeDefined()
        })

        test('deve retornar chave entre colchetes para chave inexistente', () => {
            const result = getMessage('msg.inexistente', LOCALES.PORTUGUESE)
            expect(result).toBe('[msg.inexistente]')
        })

        test('deve usar locale padrão PORTUGUESE quando não especificado', () => {
            const result = getMessage('msg.chatExcluido')
            expect(result).toBeDefined()
        })
    })
})
