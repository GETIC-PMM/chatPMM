import { act, renderHook } from '@testing-library/react'
import { useHistoryContentFunctions } from 'src/components/sidebar/history/historyContentFunctions'
import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAlert } from 'src/context/AlertContext'
import {
    apagarChat,
    apagarTodosChatsFixados,
    apagarTodosChatsRecentes,
    desafixarTodosChats,
    fixarChat,
    listChatsPaginado
} from 'src/infrastructure/api'

jest.mock('@tanstack/react-query', () => ({
    useInfiniteQuery: jest.fn(),
    useMutation: jest.fn(),
    useQueryClient: jest.fn()
}))

jest.mock('src/context/AlertContext', () => ({
    useAlert: jest.fn()
}))

jest.mock('src/infrastructure/api', () => ({
    apagarChat: jest.fn(),
    apagarTodosChatsFixados: jest.fn(),
    apagarTodosChatsRecentes: jest.fn(),
    desafixarTodosChats: jest.fn(),
    fixarChat: jest.fn(),
    listChatsPaginado: jest.fn()
}))

const mockHandleNewChat = jest.fn()
const mockHandleAlert = jest.fn()
const mockQueryClient = {
    setQueriesData: jest.fn(),
    cancelQueries: jest.fn().mockResolvedValue(undefined),
    getQueryData: jest.fn(),
    setQueryData: jest.fn(),
    refetchQueries: jest.fn().mockResolvedValue(undefined),
    invalidateQueries: jest.fn().mockResolvedValue(undefined)
}

const mockChat = {
    id: 'chat-1',
    title: 'Sample chat',
    fixado: false
}

const createInfiniteQueryResult = overrides => ({
    data: { pages: [{ total: 1, chats: [mockChat] }] },
    fetchNextPage: jest.fn(),
    hasNextPage: false,
    isFetchingNextPage: false,
    isLoading: false,
    refetch: jest.fn().mockResolvedValue(undefined),
    isError: false,
    ...overrides
})

const renderHistoryHook = (props = { searchText: '', activeChat: null }) =>
    renderHook(({ searchText, activeChat }) => useHistoryContentFunctions(mockHandleNewChat, searchText, activeChat), {
        initialProps: props
    })

let fixedQueryResult
let recentQueryResult
let fixedQueryFn
let recentQueryFn
let fixedQueryOptions
let recentQueryOptions
let mutationConfigs

beforeEach(() => {
    jest.clearAllMocks()
    mutationConfigs = []
    fixedQueryResult = createInfiniteQueryResult()
    recentQueryResult = createInfiniteQueryResult()

    let callIndex = 0
    useInfiniteQuery.mockImplementation(options => {
        const payload = callIndex === 0 ? fixedQueryResult : recentQueryResult
        if (callIndex === 0) {
            fixedQueryFn = options.queryFn
            fixedQueryOptions = options
        } else {
            recentQueryFn = options.queryFn
            recentQueryOptions = options
        }
        callIndex += 1
        return payload
    })

    useMutation.mockImplementation((configOrMutationFn, legacyOptions = {}) => {
        const options = typeof configOrMutationFn === 'function' ? legacyOptions : configOrMutationFn ?? {}
        const mutationFn = typeof configOrMutationFn === 'function' ? configOrMutationFn : options.mutationFn

        const mutateAsync = jest.fn(async variables => {
            let context
            try {
                if (options.onMutate) {
                    context = await options.onMutate(variables)
                }
                const data = await mutationFn(variables)
                if (options.onSuccess) {
                    await options.onSuccess(data, variables, context)
                }
                return data
            } catch (error) {
                if (options.onError) {
                    options.onError(error, variables, context)
                }
                throw error
            } finally {
                if (options.onSettled) {
                    options.onSettled(undefined, undefined, variables, context)
                }
            }
        })
        mutationConfigs.push({ mutationFn, options, mutateAsync })
        return { mutateAsync }
    })

    mockQueryClient.getQueryData.mockImplementation(queryKey => {
        const [scope] = Array.isArray(queryKey) ? queryKey : []
        if (scope === 'fixedChats') return fixedQueryResult.data
        if (scope === 'recentChats') return recentQueryResult.data
        return undefined
    })

    useQueryClient.mockReturnValue(mockQueryClient)
    useAlert.mockReturnValue({ handleAlert: mockHandleAlert })
    listChatsPaginado.mockResolvedValue({ total: 0, chats: [] })
})

describe('delete operations', () => {
    it('deletes a single chat, refreshes caches, and alerts success', async () => {
        apagarChat.mockResolvedValue(true)
        const { result } = renderHistoryHook()

        await act(async () => {
            await result.current.deleteChat(mockChat)
        })

        expect(apagarChat).toHaveBeenCalledWith('chat-1')
        expect(mockQueryClient.cancelQueries).toHaveBeenCalledWith({ queryKey: ['fixedChats'] })
        expect(mockQueryClient.cancelQueries).toHaveBeenCalledWith({ queryKey: ['recentChats'] })
        expect(mockQueryClient.setQueriesData).toHaveBeenCalled()
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Chat excluído', 1500)
    })

    it('handles mixed delete results and shows error message', async () => {
        apagarChat.mockImplementation(id => (id === 'fail' ? Promise.reject(new Error('boom')) : Promise.resolve(true)))
        const { result } = renderHistoryHook()

        await act(async () => {
            await result.current.deleteMultipleChats(['ok', 'fail'])
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Chat excluído', 1500)
        expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Ocorreu um erro ao apagar 1 chat', 1500)
    })

    it('resets active chat when deleted chat was open', async () => {
        apagarChat.mockResolvedValue(true)
        const { result } = renderHistoryHook({ searchText: '', activeChat: mockChat })

        await act(async () => {
            await result.current.deleteChat(mockChat)
        })

        expect(mockHandleNewChat).toHaveBeenCalledTimes(1)
    })
})

describe('pin/unpin mutations', () => {
    it('pins chat and shows favoritado message', async () => {
        fixarChat.mockResolvedValue({ ok: true })
        const { result } = renderHistoryHook()

        await act(async () => {
            await result.current.fixOrUnpinChat({ ...mockChat, fixado: false })
        })

        expect(fixarChat).toHaveBeenCalledWith({ ...mockChat, fixado: true })
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Chat favoritado', 1500)
    })

    it('unpins chat and shows desfavoritado message', async () => {
        fixarChat.mockResolvedValue({ ok: true })
        const { result } = renderHistoryHook()

        await act(async () => {
            await result.current.fixOrUnpinChat({ ...mockChat, fixado: true })
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Chat desfavoritado', 1500)
    })

    it('shows error when pin mutation fails', async () => {
        fixarChat.mockRejectedValue(new Error('fail'))
        const { result } = renderHistoryHook()

        await act(async () => {
            await expect(result.current.fixOrUnpinChat(mockChat)).rejects.toThrow('fail')
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Ocorreu um erro ao fixar chat', 1500)
    })
})

describe('bulk pinned operations', () => {
    it('unfixes all chats, counts items, and alerts plural', async () => {
        fixedQueryResult.data = {
            pages: [
                {
                    chats: [
                        { ...mockChat, id: 'a' },
                        { ...mockChat, id: 'b' }
                    ],
                    total: 2
                }
            ]
        }
        desafixarTodosChats.mockResolvedValue(true)
        const { result } = renderHistoryHook()

        await act(async () => {
            await result.current.handleUnfixAllChats()
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Chats desfavoritados', 1500)
        expect(mockHandleNewChat).toHaveBeenCalled()
    })

    it('shows singular error when unfix all fails', async () => {
        fixedQueryResult.data = {
            pages: [
                {
                    chats: [{ ...mockChat, id: 'solo' }],
                    total: 1
                }
            ]
        }
        desafixarTodosChats.mockRejectedValue(new Error('fail'))
        const { result } = renderHistoryHook()

        await act(async () => {
            await expect(result.current.handleUnfixAllChats()).rejects.toThrow('fail')
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Ocorreu um erro ao desfavoritar chat', 1500)
    })
})

describe('clear conversations', () => {
    it('clears recents, closes modal, logs, and alerts success', async () => {
        apagarTodosChatsRecentes.mockResolvedValue(true)
        const { result } = renderHistoryHook()

        act(() => {
            result.current.setOpenModalDeleteAllRecent(true)
        })
        await act(async () => {
            await result.current.handleClearRecentsConversations()
        })

        expect(result.current.openModalDeleteAllRecent).toBe(false)
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Chats recentes apagados', 1500)
    })

    it('clears pinned chats, closes modal, and notifies success', async () => {
        apagarTodosChatsFixados.mockResolvedValue(true)
        const { result } = renderHistoryHook()

        act(() => {
            result.current.setOpenModalDeleteAllFixed(true)
        })
        await act(async () => {
            await result.current.handleClearPinnedConversations()
        })

        expect(result.current.openModalDeleteAllFixed).toBe(false)
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Chats favoritados apagados', 1500)
        expect(mockHandleNewChat).toHaveBeenCalled()
    })

    it('shows error when clearing recents fails', async () => {
        apagarTodosChatsRecentes.mockRejectedValue(new Error('fail'))
        const { result } = renderHistoryHook()

        await act(async () => {
            await expect(result.current.handleClearRecentsConversations()).rejects.toThrow('fail')
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Ocorreu um erro ao apagar chats', 1500)
    })

    it('shows error when clearing pinned fails', async () => {
        apagarTodosChatsFixados.mockRejectedValue(new Error('fail'))
        const { result } = renderHistoryHook()

        await act(async () => {
            await expect(result.current.handleClearPinnedConversations()).rejects.toThrow('fail')
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Ocorreu um erro ao apagar chats favoritados', 1500)
    })
})

describe('pagination and filters', () => {
    it('fetchChats sends filters with correct flags', async () => {
        listChatsPaginado.mockResolvedValue({ total: 5, chats: [] })
        renderHistoryHook()

        await fixedQueryFn({ pageParam: 2 })
        await recentQueryFn({})

        expect(listChatsPaginado).toHaveBeenCalledWith(
            expect.objectContaining({ page: 2, fixados: true, per_page: 15 })
        )
        expect(listChatsPaginado).toHaveBeenCalledWith(
            expect.objectContaining({ page: 1, fixados: false, per_page: 15 })
        )
    })

    it('getNextPageParam returns false when fully loaded and next index otherwise', () => {
        renderHistoryHook()
        const noNext = fixedQueryOptions.getNextPageParam({ total: 2, chats: [mockChat, mockChat] }, [
            { total: 2, chats: [mockChat, mockChat] }
        ])
        const nextPage = fixedQueryOptions.getNextPageParam({ total: 3, chats: [mockChat] }, [
            { total: 3, chats: [mockChat, undefined] }
        ])

        expect(noNext).toBe(false)
        expect(nextPage).toBe(2)
    })

    it('updates filters when search text changes', () => {
        const { result, rerender } = renderHistoryHook({ searchText: '', activeChat: null })
        expect(result.current.filters.searchText).toBe('')
        rerender({ searchText: 'support', activeChat: null })
        expect(result.current.filters.searchText).toBe('support')
    })

    it('recent getNextPageParam mirrors fixed query logic', () => {
        renderHistoryHook()
        const noNext = recentQueryOptions.getNextPageParam({ total: 1, chats: [mockChat] }, [
            { total: 1, chats: [mockChat] }
        ])
        const nextPage = recentQueryOptions.getNextPageParam({ total: 4, chats: [mockChat] }, [
            { total: 4, chats: [mockChat, undefined, mockChat] }
        ])

        expect(noNext).toBe(false)
        expect(nextPage).toBe(2)
    })
})

describe('scrolling and memo effects', () => {
    it('fetches more recent chats when reaching bottom', () => {
        fixedQueryResult.hasNextPage = false
        recentQueryResult.hasNextPage = true
        recentQueryResult.isFetchingNextPage = false
        const { result } = renderHistoryHook()

        act(() => {
            result.current.handleScroll({
                currentTarget: { scrollTop: 100, scrollHeight: 200, clientHeight: 100 }
            })
        })

        expect(recentQueryResult.fetchNextPage).toHaveBeenCalled()
    })
})

describe('modal helpers', () => {
    it('toggles modal flags when invoking clear handlers', async () => {
        apagarTodosChatsFixados.mockResolvedValue(true)
        apagarTodosChatsRecentes.mockResolvedValue(true)
        const { result } = renderHistoryHook()

        act(() => {
            result.current.setOpenModalDeleteAllFixed(true)
            result.current.setOpenModalDeleteAllRecent(true)
        })
        await act(async () => {
            await result.current.handleClearPinnedConversations()
            await result.current.handleClearRecentsConversations()
        })

        expect(result.current.openModalDeleteAllFixed).toBe(false)
        expect(result.current.openModalDeleteAllRecent).toBe(false)
    })
})

describe('error boundary configuration', () => {
    it('returns true for 401/403 and false otherwise', () => {
        renderHistoryHook()
        const configWithBoundary = mutationConfigs.find(cfg => cfg.options.useErrorBoundary)
        const error401 = { response: { status: 401 } }
        const error403 = { response: { status: 403 } }
        const error500 = { response: { status: 500 } }

        expect(configWithBoundary.options.useErrorBoundary(error401)).toBe(true)
        expect(configWithBoundary.options.useErrorBoundary(error403)).toBe(true)
        expect(configWithBoundary.options.useErrorBoundary(error500)).toBe(false)
    })

    it('configures boundary guards for each mutation', () => {
        renderHistoryHook()
        const [, fixConfig, unfixConfig, clearRecentsConfig, clearFixedConfig] = mutationConfigs
        const error401 = { response: { status: 401 } }
        const error500 = { response: { status: 500 } }

        expect(fixConfig.options.useErrorBoundary(error401)).toBe(true)
        expect(fixConfig.options.useErrorBoundary(error500)).toBe(false)
        expect(unfixConfig.options.useErrorBoundary(error401)).toBe(true)
        expect(unfixConfig.options.useErrorBoundary(error500)).toBe(false)
        expect(clearRecentsConfig.options.useErrorBoundary(error401)).toBe(true)
        expect(clearRecentsConfig.options.useErrorBoundary(error500)).toBe(false)
        expect(clearFixedConfig.options.useErrorBoundary(error401)).toBe(true)
        expect(clearFixedConfig.options.useErrorBoundary(error500)).toBe(false)
    })
})
