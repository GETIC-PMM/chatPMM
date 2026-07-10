import { useEffect, useMemo, useRef, useState } from 'react'
import { LOCALES, messages } from 'src/locales'
import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query'

import { Filterchats, IChat } from '../infrastructure/utils/types'
import { useAlert } from '../context/AlertContext'
import { apagarChat, archiveChatNew, listChatsPaginado, UnArchiveDeleteAll } from '../infrastructure/api'

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const sortChatsByData = (chats: IChat[]): IChat[] => {
    return [...chats].sort((a, b) => {
        const dateA = a?.data_ultima_iteracao ? new Date(a.data_ultima_iteracao).getTime() : 0
        const dateB = b?.data_ultima_iteracao ? new Date(b.data_ultima_iteracao).getTime() : 0
        return dateB - dateA
    })
}

const removeChatFromPage = (page: any, chatId: string): IChat[] => {
    return page.chats ? page.chats.filter((c: IChat) => c.id !== chatId) : []
}

const updateInfiniteData = (oldData: any, chatId: string, chatToAdd?: IChat) => {
    if (!oldData?.pages) return oldData

    let chatAdded = false
    let totalAdjustment = 0

    const newPages = oldData.pages.map((page: any, index: number) => {
        const initialCount = page.chats?.length ?? 0
        const filteredChats = removeChatFromPage(page, chatId)

        if (filteredChats.length < initialCount) totalAdjustment--

        if (!chatToAdd || index !== 0 || chatAdded) return { ...page, chats: filteredChats }

        chatAdded = true
        totalAdjustment++
        return { ...page, chats: [chatToAdd, ...filteredChats] }
    })

    if (newPages[0]) {
        newPages[0].total = Math.max(0, (newPages[0].total ?? 0) + totalAdjustment)
    }

    return { ...oldData, pages: newPages }
}

export const useArchiveFunctions = (
    searchText: string,
    activeChat?: IChat | null,
    handleNewChat?: (newChat?: boolean) => void
) => {
    const [isLoadingNextPage, setIsLoadingNextPage] = useState<boolean>(false)
    const [filters, setFilters] = useState<Filterchats>({
        per_page: 15,
        page: 1,
        searchText: '',
        arquivados: true
    })

    const handleNewChatRef = useRef(handleNewChat)
    useEffect(() => {
        handleNewChatRef.current = handleNewChat
    }, [handleNewChat])

    const activeChatRef = useRef(activeChat)
    useEffect(() => {
        activeChatRef.current = activeChat
    }, [activeChat])

    const queryClient = useQueryClient()
    const { handleAlert } = useAlert()

    const fetchChats =
        () =>
        async ({ pageParam = 1 }) => {
            return await listChatsPaginado({ ...filters, page: pageParam })
        }

    const {
        data: archiveData,
        fetchNextPage: fetchNextArchivePage,
        hasNextPage: hasNextArchivePage,
        isFetchingNextPage: isFetchingNextArchivePage,
        isLoading,
        isError,
        refetch
    } = useInfiniteQuery({
        queryKey: ['archiveChats', filters],
        queryFn: fetchChats(),
        getNextPageParam: (lastPage, pages) => {
            const totalChats = lastPage.total
            const loadedChats = pages.flatMap(page => page.chats).filter(chat => chat !== undefined).length
            return loadedChats < totalChats ? pages.length + 1 : false
        },
        staleTime: Infinity,
        cacheTime: 1000 * 60 * 60
    })

    const archiveChats = useMemo(() => {
        const chats = archiveData?.pages.flatMap(page => page.chats) ?? []
        return sortChatsByData(chats)
    }, [archiveData])

    const totalArchivedChats = useMemo(() => archiveChats?.length ?? 0, [archiveChats])

    const optimisticallyUpdateInfiniteCache = (queryKey: any[], chatId: string, chatToAdd?: IChat) => {
        queryClient.setQueriesData({ queryKey }, (oldData: any) => updateInfiniteData(oldData, chatId, chatToAdd))
    }

    const mutateArchiveChat = useMutation({
        mutationFn: (chat: IChat) => archiveChatNew(chat),
        onMutate: async chatToToggle => {
            await queryClient.cancelQueries({ queryKey: ['archiveChats'] })
            await queryClient.cancelQueries({ queryKey: ['recentChats'] })
            await queryClient.cancelQueries({ queryKey: ['fixedChats'] })

            const previousArchive = queryClient.getQueryData(['archiveChats', filters])
            const previousRecent = queryClient.getQueryData(['recentChats', filters])
            const previousFixed = queryClient.getQueryData(['fixedChats', filters])

            if (chatToToggle.arquivado) {
                if (chatToToggle.fixado) {
                    optimisticallyUpdateInfiniteCache(['archiveChats'], chatToToggle.id)
                    optimisticallyUpdateInfiniteCache(['fixedChats'], chatToToggle.id, {
                        ...chatToToggle,
                        arquivado: false
                    })
                } else {
                    optimisticallyUpdateInfiniteCache(['archiveChats'], chatToToggle.id)
                    optimisticallyUpdateInfiniteCache(['recentChats'], chatToToggle.id, {
                        ...chatToToggle,
                        arquivado: false
                    })
                }
            } else {
                optimisticallyUpdateInfiniteCache(['recentChats'], chatToToggle.id)
                optimisticallyUpdateInfiniteCache(['fixedChats'], chatToToggle.id)
                optimisticallyUpdateInfiniteCache(['archiveChats'], chatToToggle.id, {
                    ...chatToToggle,
                    arquivado: true
                })
            }

            if (activeChatRef.current?.id === chatToToggle.id && handleNewChatRef.current && !chatToToggle.arquivado) {
                handleNewChatRef.current()
            }

            return { previousArchive, previousRecent, previousFixed }
        },
        onError: (_err, _variables, context) => {
            handleAlert('error', getMessage('msg.chatErroArquivar'), 1500)

            if (context?.previousArchive) queryClient.setQueryData(['archiveChats', filters], context.previousArchive)
            if (context?.previousRecent) queryClient.setQueryData(['recentChats', filters], context.previousRecent)
            if (context?.previousFixed) queryClient.setQueryData(['fixedChats', filters], context.previousFixed)
        },
        onSuccess: data => {
            const messageMap: Record<string, string> = {
                'Chat arquivado com sucesso!': getMessage('msg.chatArquivado'),
                'Chat desarquivado com sucesso!': getMessage('msg.chatDesarquivado')
            }
            handleAlert('success', messageMap[data.mensagem] || getMessage('msg.chatStatusNaoReconhecido'), 1500)
        }
    })

    const mutateDeleteChat = useMutation({
        mutationFn: (idChat: string) => apagarChat(idChat),
        onMutate: async idChat => {
            await queryClient.cancelQueries({ queryKey: ['archiveChats'] })
            const previousArchive = queryClient.getQueryData(['archiveChats', filters])

            optimisticallyUpdateInfiniteCache(['archiveChats'], idChat)

            if (activeChatRef.current?.id === idChat && handleNewChatRef.current) {
                handleNewChatRef.current()
            }

            return { previousArchive }
        },
        onError: (_err, _variables, context) => {
            handleAlert('error', getMessage('msg.chatErroApagar'), 1500)

            if (context?.previousArchive) queryClient.setQueryData(['archiveChats', filters], context.previousArchive)
        },
        onSuccess: () => handleAlert('success', getMessage('msg.chatExcluido'), 1500)
    })

    const mutateDeleteMultipleChats = useMutation({
        mutationFn: async (chatIds: string[]) => {
            const results = await Promise.allSettled(chatIds.map(id => apagarChat(id)))

            return { successCount: results.filter(r => r.status === 'fulfilled').length }
        },
        onMutate: async chatIds => {
            await queryClient.cancelQueries({ queryKey: ['archiveChats'] })
            const previousArchive = queryClient.getQueryData(['archiveChats', filters])

            chatIds.forEach(id => {
                optimisticallyUpdateInfiniteCache(['archiveChats'], id)
            })

            if (activeChatRef.current && chatIds.includes(activeChatRef.current.id) && handleNewChatRef.current) {
                handleNewChatRef.current()
            }

            return { previousArchive }
        },
        onError: (_err, _variables, context) => {
            handleAlert('error', getMessage('msg.chatsErroApagar'), 1500)

            if (context?.previousArchive) queryClient.setQueryData(['archiveChats', filters], context.previousArchive)
        },
        onSuccess: ({ successCount }) => {
            if (successCount > 0)
                handleAlert(
                    'success',
                    successCount === 1
                        ? getMessage('msg.chatExcluido')
                        : `${successCount} ${getMessage('msg.chatsExcluidos')}`,
                    1500
                )
        }
    })

    const mutateUnarchiveMultipleChats = useMutation({
        mutationFn: async (chatIds: string[]) => {
            const chatsToUnarchive = archiveChats.filter(chat => chatIds.includes(chat.id))
            const results = await Promise.allSettled(
                chatsToUnarchive.map(chat => archiveChatNew({ ...chat, arquivado: false }))
            )

            return { successCount: results.filter(r => r.status === 'fulfilled').length }
        },
        onMutate: async chatIds => {
            await queryClient.cancelQueries({ queryKey: ['archiveChats'] })
            await queryClient.cancelQueries({ queryKey: ['recentChats'] })
            await queryClient.cancelQueries({ queryKey: ['fixedChats'] })

            const previousArchive = queryClient.getQueryData(['archiveChats', filters])
            const previousRecent = queryClient.getQueryData(['recentChats', filters])
            const previousFixed = queryClient.getQueryData(['fixedChats', filters])

            chatIds.forEach(id => {
                const chatObj = archiveChats.find(c => c.id === id)
                optimisticallyUpdateInfiniteCache(['archiveChats'], id)

                if (chatObj && !chatObj.fixado)
                    optimisticallyUpdateInfiniteCache(['recentChats'], id, { ...chatObj, arquivado: false })
                if (chatObj?.fixado)
                    optimisticallyUpdateInfiniteCache(['fixedChats'], id, { ...chatObj, arquivado: false })
            })

            if (activeChatRef.current && chatIds.includes(activeChatRef.current.id) && handleNewChatRef.current) {
                handleNewChatRef.current(true)
            }

            return { previousArchive, previousRecent, previousFixed }
        },
        onError: (_err, _variables, context) => {
            handleAlert('error', getMessage('msg.chatsErroSelecionados'), 1500)

            if (context?.previousArchive) queryClient.setQueryData(['archiveChats', filters], context.previousArchive)
            if (context?.previousRecent) queryClient.setQueryData(['recentChats', filters], context.previousRecent)
            if (context?.previousFixed) queryClient.setQueryData(['fixedChats', filters], context.previousFixed)
        },
        onSuccess: ({ successCount }) => {
            handleAlert('success', `${successCount} Chat(s) desarquivado(s)`, 1500)
        }
    })

    const mutateUnarchiveAll = useMutation({
        mutationFn: () => UnArchiveDeleteAll(),
        onMutate: async () => {
            await queryClient.cancelQueries({ queryKey: ['archiveChats'] })
            await queryClient.cancelQueries({ queryKey: ['recentChats'] })
            await queryClient.cancelQueries({ queryKey: ['fixedChats'] })

            const previousArchive = queryClient.getQueryData(['archiveChats', filters])
            const previousRecent = queryClient.getQueryData(['recentChats', filters])
            const previousFixed = queryClient.getQueryData(['fixedChats', filters])

            archiveChats.forEach(chat => {
                optimisticallyUpdateInfiniteCache(['archiveChats'], chat.id)

                if (chat.fixado) {
                    optimisticallyUpdateInfiniteCache(['fixedChats'], chat.id, { ...chat, arquivado: false })
                } else {
                    optimisticallyUpdateInfiniteCache(['recentChats'], chat.id, { ...chat, arquivado: false })
                }
            })

            if (handleNewChatRef.current) {
                handleNewChatRef.current(true)
            }

            return { previousArchive, previousRecent, previousFixed }
        },
        onError: (_err, _variables, context) => {
            handleAlert('error', getMessage('msg.chatsErroDesarquivarTodos'), 1500)

            if (context?.previousArchive) queryClient.setQueryData(['archiveChats', filters], context.previousArchive)
            if (context?.previousRecent) queryClient.setQueryData(['recentChats', filters], context.previousRecent)
            if (context?.previousFixed) queryClient.setQueryData(['fixedChats', filters], context.previousFixed)
        },
        onSuccess: () => handleAlert('success', 'Todos os chats foram desarquivados', 1500)
    })

    const deleteChat = (chat: IChat) => mutateDeleteChat.mutate(chat.id)
    const deleteMultipleChats = (chatIds: string[]) =>
        chatIds.length > 0 ? mutateDeleteMultipleChats.mutateAsync(chatIds) : Promise.resolve()
    const handleArchiveChat = (chat: IChat) => mutateArchiveChat.mutateAsync(chat)
    const unarchiveMultipleChats = (chatIds: string[]) =>
        chatIds.length > 0 ? mutateUnarchiveMultipleChats.mutateAsync(chatIds) : Promise.resolve()
    const unarchiveAllArchives = () => archiveChats.length > 0 && mutateUnarchiveAll.mutate()

    useEffect(() => {
        setFilters(prev => ({ ...prev, searchText }))
    }, [searchText])

    useEffect(() => {
        setIsLoadingNextPage(isFetchingNextArchivePage)
    }, [isFetchingNextArchivePage])

    return {
        archiveChats,
        isLoadingNextPage,
        isLoading,
        isError,
        refetch,
        deleteChat,
        deleteMultipleChats,
        unarchiveAllArchives,
        totalArchivedChats,
        handleAlert,
        handleArchiveChat,
        unarchiveMultipleChats,
        hasNextArchivePage,
        fetchNextArchivePage
    }
}
