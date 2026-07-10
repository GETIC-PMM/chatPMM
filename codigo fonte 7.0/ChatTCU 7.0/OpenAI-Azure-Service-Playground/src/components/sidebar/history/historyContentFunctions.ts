import {
    apagarChat,
    apagarTodosChatsFixados,
    apagarTodosChatsRecentes,
    desafixarTodosChats,
    fixarChat,
    listChatsPaginado
} from '../../../infrastructure/api'
import { AxiosError } from 'axios'
import { useEffect, useState } from 'react'

import { QueryClient, useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query'

import { Filterchats, IChat } from '../../../infrastructure/utils/types'
import { useAlert } from '../../../context/AlertContext'

const sortChatsByData = (chats: IChat[]): IChat[] => {
    return [...chats].sort((a, b) => {
        const dateA = a?.data_ultima_iteracao ? new Date(a.data_ultima_iteracao).getTime() : 0
        const dateB = b?.data_ultima_iteracao ? new Date(b.data_ultima_iteracao).getTime() : 0
        return dateB - dateA
    })
}

const normalizeChatAgent = (chat: IChat): IChat => {
    if (chat.id_agente && chat.id_agente !== '') {
        return chat
    }
    return { ...chat, id_agente: undefined }
}

const removeChatById = (chats: IChat[] | undefined, chatId: string): IChat[] => {
    if (!chats) return []
    return chats.filter(chat => chat.id !== chatId)
}

const optimisticallyUpdateInfiniteCache = (
    queryClient: QueryClient,
    queryKey: any[],
    chatId: string,
    chatToAdd?: IChat
) => {
    queryClient.setQueriesData({ queryKey }, (oldData: any) => {
        if (!oldData?.pages) return oldData

        let chatAdded = false
        let totalAdjustment = 0

        const newPages = oldData.pages.map((page: any, index: number) => {
            const initialCount = page.chats?.length ?? 0
            let newChats = removeChatById(page.chats, chatId)

            if (newChats.length < initialCount) totalAdjustment--

            if (chatToAdd && index === 0 && !chatAdded) {
                newChats = [chatToAdd, ...newChats]
                chatAdded = true
                totalAdjustment++
            }

            return { ...page, chats: newChats }
        })

        if (newPages[0]) {
            newPages[0].total = Math.max(0, (newPages[0].total ?? 0) + totalAdjustment)
        }

        return { ...oldData, pages: newPages }
    })
}

export const useHistoryContentFunctions = (handleNewChat: () => void, searchText: string, activeChat: IChat | null) => {
    const [openModalDeleteAllFixed, setOpenModalDeleteAllFixed] = useState<boolean>(false)
    const [openModalDeleteAllRecent, setOpenModalDeleteAllRecent] = useState<boolean>(false)
    const queryClient = useQueryClient()
    const { handleAlert } = useAlert()

    const [filters, setFilters] = useState<Filterchats>({
        per_page: 15,
        page: 1,
        fixados: false,
        searchText: '',
        arquivados: false
    })

    // Serializa os filtros para garantir nova referência na chave do query
    const filtersKey = JSON.stringify(filters)

    const extractChatsFromInfiniteData = (data: any): IChat[] => {
        if (!data?.pages) return []
        return data.pages.flatMap((page: any) => page?.chats ?? []).filter((chat: IChat) => chat !== undefined)
    }

    const clearInfiniteCache = (queryKey: any[]) => {
        queryClient.setQueriesData({ queryKey }, (oldData: any) => {
            if (!oldData?.pages) return oldData
            return {
                ...oldData,
                pages: oldData.pages.map((page: any) => ({ ...page, chats: [], total: 0 }))
            }
        })
    }

    const mutateDeleteChat = useMutation({
        mutationFn: async (chatIds: string[]) => {
            const results = await Promise.allSettled(chatIds.map(chatId => apagarChat(chatId)))

            const successCount = results.filter(r => r.status === 'fulfilled').length
            const errorCount = results.filter(r => r.status === 'rejected').length

            return { successCount, errorCount }
        },
        onMutate: async chatIds => {
            await queryClient.cancelQueries({ queryKey: ['fixedChats'] })
            await queryClient.cancelQueries({ queryKey: ['recentChats'] })

            const previousFixed = queryClient.getQueryData(['fixedChats', filtersKey])
            const previousRecent = queryClient.getQueryData(['recentChats', filtersKey])

            chatIds.forEach(chatId => {
                optimisticallyUpdateInfiniteCache(queryClient, ['fixedChats'], chatId)
                optimisticallyUpdateInfiniteCache(queryClient, ['recentChats'], chatId)
            })

            if (activeChat && chatIds.includes(activeChat.id)) {
                handleNewChat()
            }

            return { previousFixed, previousRecent }
        },
        onSuccess: ({ successCount, errorCount }) => {
            if (successCount > 0) {
                const msg = successCount === 1 ? 'Chat excluído' : `${successCount} Chats excluídos`
                handleAlert('success', msg, 1500)
            }

            if (errorCount > 0) {
                const msg =
                    errorCount === 1
                        ? 'Ocorreu um erro ao apagar 1 chat'
                        : `Ocorreu um erro ao apagar ${errorCount} chats`
                handleAlert('error', msg, 1500)
            }
        },
        onError: (_err, _variables, context) => {
            if (context?.previousFixed) queryClient.setQueryData(['fixedChats', filtersKey], context.previousFixed)
            if (context?.previousRecent) queryClient.setQueryData(['recentChats', filtersKey], context.previousRecent)
        },
        useErrorBoundary: (error: AxiosError) => {
            const responseStatus = error.response?.status
            return responseStatus === 401 || responseStatus === 403
        }
    })

    const deleteChat = async (chat: IChat) => {
        await mutateDeleteChat.mutateAsync([chat.id])
    }

    const deleteMultipleChats = async (chatIds: string[]) => {
        await mutateDeleteChat.mutateAsync(chatIds)
    }

    const mutateFixChatOnTop = useMutation({
        mutationFn: (chat: IChat) => fixarChat(chat),
        onMutate: async chat => {
            await queryClient.cancelQueries({ queryKey: ['fixedChats'] })
            await queryClient.cancelQueries({ queryKey: ['recentChats'] })

            const previousFixed = queryClient.getQueryData(['fixedChats', filtersKey])
            const previousRecent = queryClient.getQueryData(['recentChats', filtersKey])

            if (chat.fixado) {
                optimisticallyUpdateInfiniteCache(queryClient, ['recentChats'], chat.id)
                optimisticallyUpdateInfiniteCache(queryClient, ['fixedChats'], chat.id, chat)
            } else {
                optimisticallyUpdateInfiniteCache(queryClient, ['fixedChats'], chat.id)
                optimisticallyUpdateInfiniteCache(queryClient, ['recentChats'], chat.id, chat)
            }

            return { previousFixed, previousRecent }
        },
        onSuccess: (_data, chat) => {
            if (chat.fixado) {
                handleAlert('success', 'Chat favoritado', 1500)
            } else {
                handleAlert('success', 'Chat desfavoritado', 1500)
            }
        },
        onError: (_err, _variables, context) => {
            if (context?.previousFixed) queryClient.setQueryData(['fixedChats', filtersKey], context.previousFixed)
            if (context?.previousRecent) queryClient.setQueryData(['recentChats', filtersKey], context.previousRecent)

            handleAlert('error', 'Ocorreu um erro ao fixar chat', 1500)
        },
        useErrorBoundary: (error: AxiosError) => {
            const responseStatus = error.response?.status
            return responseStatus === 401 || responseStatus === 403
        }
    })

    const mutateDesafixarAllChats = useMutation({
        mutationFn: () => desafixarTodosChats(),
        onMutate: async () => {
            await queryClient.cancelQueries({ queryKey: ['fixedChats'] })
            await queryClient.cancelQueries({ queryKey: ['recentChats'] })

            const previousFixed = queryClient.getQueryData(['fixedChats', filtersKey])
            const previousRecent = queryClient.getQueryData(['recentChats', filtersKey])
            const fixedChats = extractChatsFromInfiniteData(previousFixed)

            fixedChats.forEach(chat => {
                optimisticallyUpdateInfiniteCache(queryClient, ['fixedChats'], chat.id)
                optimisticallyUpdateInfiniteCache(queryClient, ['recentChats'], chat.id, { ...chat, fixado: false })
            })

            handleNewChat()

            return { previousFixed, previousRecent, fixedChatsCount: fixedChats.length }
        },
        onSuccess: (_data, _variables, context) => {
            const fixedChatsCount = context?.fixedChatsCount ?? 0
            const message = fixedChatsCount === 1 ? 'Chat desfavoritado' : 'Chats desfavoritados'
            handleAlert('success', message, 1500)
        },
        onError: (_err, _variables, context) => {
            if (context?.previousFixed) queryClient.setQueryData(['fixedChats', filtersKey], context.previousFixed)
            if (context?.previousRecent) queryClient.setQueryData(['recentChats', filtersKey], context.previousRecent)

            const fixedChatsCount = context?.fixedChatsCount ?? 0
            const message =
                fixedChatsCount === 1 ? 'Ocorreu um erro ao desfavoritar chat' : 'Ocorreu um erro ao desfavoritar chats'
            handleAlert('error', message, 1500)
        },
        useErrorBoundary: (error: AxiosError) => {
            const responseStatus = error.response?.status
            return responseStatus === 401 || responseStatus === 403
        }
    })

    const mutateClearAllRecentsChats = useMutation({
        mutationFn: () => apagarTodosChatsRecentes(),
        onMutate: async () => {
            await queryClient.cancelQueries({ queryKey: ['recentChats'] })
            const previousRecent = queryClient.getQueryData(['recentChats', filtersKey])

            clearInfiniteCache(['recentChats'])
            handleNewChat()

            return { previousRecent }
        },
        onSuccess: () => {
            handleAlert('success', 'Chats recentes apagados', 1500)
        },
        onError: (_err, _variables, context) => {
            if (context?.previousRecent) queryClient.setQueryData(['recentChats', filtersKey], context.previousRecent)

            handleAlert('error', 'Ocorreu um erro ao apagar chats', 1500)
        },
        useErrorBoundary: (error: AxiosError) => {
            const responseStatus = error.response?.status
            return responseStatus === 401 || responseStatus === 403
        }
    })

    const mutateClearAllFixedsChats = useMutation({
        mutationFn: () => apagarTodosChatsFixados(),
        onMutate: async () => {
            await queryClient.cancelQueries({ queryKey: ['fixedChats'] })
            const previousFixed = queryClient.getQueryData(['fixedChats', filtersKey])

            clearInfiniteCache(['fixedChats'])
            handleNewChat()

            return { previousFixed }
        },
        onSuccess: () => {
            handleAlert('success', 'Chats favoritados apagados', 1500)
        },
        onError: (_err, _variables, context) => {
            if (context?.previousFixed) queryClient.setQueryData(['fixedChats', filtersKey], context.previousFixed)

            handleAlert('error', 'Ocorreu um erro ao apagar chats favoritados', 1500)
        },
        useErrorBoundary: (error: AxiosError) => {
            const responseStatus = error.response?.status
            return responseStatus === 401 || responseStatus === 403
        }
    })

    const fetchChats =
        (isFixed: boolean) =>
        async ({ pageParam = 1 }) => {
            const response = await listChatsPaginado({ ...filters, page: pageParam, fixados: isFixed })

            // Garante que todos os chats retornados tenham id_agente normalizado
            const normalizedChats = (response?.chats ?? []).map((chat: IChat) => normalizeChatAgent(chat))

            return {
                ...response,
                chats: normalizedChats
            }
        }

    const {
        data: fixedData,
        fetchNextPage: fetchNextFixedPage,
        hasNextPage: hasNextFixedPage,
        isFetchingNextPage: isFetchingNextFixedPage,
        isLoading: isLoadingFixedChats,
        isError: isErrorFixedChats
    } = useInfiniteQuery({
        queryKey: ['fixedChats', filtersKey],
        queryFn: fetchChats(true),
        getNextPageParam: (lastPage, pages) => {
            const totalChats = lastPage.total
            const loadedChats = pages.flatMap(page => page.chats).filter(chat => chat !== undefined).length
            return loadedChats < totalChats ? pages.length + 1 : false
        },
        enabled: true,
        refetchOnMount: false,
        refetchOnWindowFocus: false,
        refetchOnReconnect: true,
        staleTime: 1000 * 30,
        cacheTime: 1000 * 60 * 10
    })

    const {
        data: recentData,
        fetchNextPage: fetchNextRecentPage,
        hasNextPage: hasNextRecentPage,
        isFetchingNextPage: isFetchingNextRecentPage,
        isLoading: isLoadingRecentChats,
        isError: isErrorRecentChats
    } = useInfiniteQuery({
        queryKey: ['recentChats', filtersKey],
        queryFn: fetchChats(false),
        getNextPageParam: (lastPage, pages) => {
            const totalChats = lastPage.total
            const loadedChats = pages.flatMap(page => page.chats).filter(chat => chat !== undefined).length
            return loadedChats < totalChats ? pages.length + 1 : false
        },
        enabled: true,
        refetchOnMount: false,
        refetchOnWindowFocus: false,
        refetchOnReconnect: true,
        staleTime: 1000 * 30,
        cacheTime: 1000 * 60 * 10
    })

    useEffect(() => {
        setFilters(prevFilters => ({
            ...prevFilters,
            searchText
        }))
    }, [searchText])

    const handleScroll = (e: React.UIEvent<HTMLDivElement>) => {
        const { scrollTop, scrollHeight, clientHeight } = e.currentTarget

        if (scrollHeight - scrollTop <= clientHeight + 50) {
            if (hasNextRecentPage && !isFetchingNextRecentPage) {
                void fetchNextRecentPage()
            }
        }
    }

    const fixOrUnpinChat = async (chat: IChat) => {
        const updatedChat = { ...chat, fixado: !chat.fixado }
        await mutateFixChatOnTop.mutateAsync(updatedChat)
    }

    const handleUnfixAllChats = async () => {
        await mutateDesafixarAllChats.mutateAsync()
    }

    const handleClearPinnedConversations = async () => {
        setOpenModalDeleteAllFixed(false)
        await mutateClearAllFixedsChats.mutateAsync()
    }

    const handleClearRecentsConversations = async () => {
        setOpenModalDeleteAllRecent(false)
        await mutateClearAllRecentsChats.mutateAsync()
    }

    return {
        openModalDeleteAllFixed,
        setOpenModalDeleteAllFixed,
        openModalDeleteAllRecent,
        setOpenModalDeleteAllRecent,
        filters,
        setFilters,
        handleScroll,
        fixOrUnpinChat,
        deleteChat,
        deleteMultipleChats,
        handleUnfixAllChats,
        handleClearPinnedConversations,
        handleClearRecentsConversations,
        fixedData,
        recentData,
        alert,
        isLoadingRecentChats,
        isLoadingFixedChats,
        isErrorFixedChats,
        isErrorRecentChats,
        isFetchingNextFixedPage,
        isFetchingNextRecentPage,
        hasNextFixedPage,
        hasNextRecentPage,
        fetchNextFixedPage,
        fetchNextRecentPage
    }
}
