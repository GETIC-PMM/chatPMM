import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { AxiosError } from 'axios'
import { useMemo, useState, useCallback } from 'react'
import { deleteAllSharingChats, deleteSharingChat, getAllSharedChats } from '../infrastructure/api'
import { useAlert } from '../context/AlertContext'
import { LOCALES, messages } from 'src/locales'

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const PAGE_SIZE = 15

export const useSharingFunctions = (share_id: string | null, handleNewChat?: (newChat?: boolean) => void) => {
    const queryClient = useQueryClient()
    const { handleAlert } = useAlert()
    const [visibleCount, setVisibleCount] = useState(PAGE_SIZE)

    const {
        data: allSharedChats = [],
        isLoading,
        isError,
        refetch
    } = useQuery({
        queryKey: ['sharingSent'],
        queryFn: getAllSharedChats,
        onError: () => {
            console.error(`${getMessage('msg.chatsErroCarregarCompartilhados')}`)
        },
        refetchOnMount: true,
        refetchOnWindowFocus: false,
        staleTime: 1000 * 60 * 5,
        cacheTime: 1000 * 60 * 5
    })

    // Chats visíveis na tela (paginação client-side)
    const sharedChats = useMemo(() => {
        return allSharedChats.slice(0, visibleCount)
    }, [allSharedChats, visibleCount])

    const hasNextPage = visibleCount < allSharedChats.length
    const isFetchingNextPage = false

    const fetchNextPage = useCallback(() => {
        if (hasNextPage) {
            setVisibleCount(prev => Math.min(prev + PAGE_SIZE, allSharedChats.length))
        }
    }, [hasNextPage, allSharedChats.length])

    const removeChatsFromCache = (chatIds: string[]) => {
        queryClient.setQueryData(['sharingSent'], (old: any) => {
            if (!Array.isArray(old)) return old
            const toRemove = new Set(chatIds)
            return old.filter((chat: any) => !toRemove.has(chat.id))
        })
    }

    const mutateDeleteMultipleChats = useMutation({
        mutationFn: async ({ chatIds }: { chatIds: string[] }) => {
            const results = await Promise.allSettled(chatIds.map(chatId => deleteSharingChat(chatId)))
            const successCount = results.filter(r => r.status === 'fulfilled').length
            const errorCount = results.filter(r => r.status === 'rejected').length
            return { successCount, errorCount }
        },
        onMutate: async ({ chatIds }) => {
            await queryClient.cancelQueries({ queryKey: ['sharingSent'] })
            const previousShared = queryClient.getQueryData(['sharingSent'])
            removeChatsFromCache(chatIds)
            if (share_id && chatIds.includes(share_id) && handleNewChat) handleNewChat()
            return { previousShared }
        },
        onSuccess: ({ successCount, errorCount }) => {
            if (successCount > 0) {
                const message =
                    successCount === 1 ? `${getMessage('msg.linkRevogado')}` : `${successCount} Links revogados`
                handleAlert('success', message, 1500)
            }
            if (errorCount > 0) {
                const message =
                    errorCount === 1 ? `${getMessage('msg.linkErroRevogar1')}` : `Erro ao revogar ${errorCount} links`
                handleAlert('error', message, 1500)
            }
        },
        onError: (error: AxiosError, variables: { chatIds: string[] }, context) => {
            if (context?.previousShared) queryClient.setQueryData(['sharingSent'], context.previousShared)
            const message =
                variables.chatIds.length === 1
                    ? `${getMessage('msg.linkErroRevogar')}`
                    : `Erro ao revogar ${variables.chatIds.length} links`
            handleAlert('error', message, 1500)
            const responseStatus = error.response?.status
            if (responseStatus === 401 || responseStatus === 403) throw error
        }
    })

    const deleteAllMutation = useMutation({
        mutationFn: () => deleteAllSharingChats(),
        onMutate: async () => {
            await queryClient.cancelQueries({ queryKey: ['sharingSent'] })
            const previousShared = queryClient.getQueryData(['sharingSent'])
            queryClient.setQueryData(['sharingSent'], [])
            setVisibleCount(PAGE_SIZE)
            if (handleNewChat) handleNewChat(true)
            return { previousShared }
        },
        onSuccess: data => {
            handleAlert('success', data.mensagem, 1500)
        },
        onError: (error: AxiosError, _variables, context) => {
            if (context?.previousShared) queryClient.setQueryData(['sharingSent'], context.previousShared)
            handleAlert('error', `${getMessage('msg.linksErroTodos')}`, 1500)
            const responseStatus = error.response?.status
            if (responseStatus === 401 || responseStatus === 403) throw error
        }
    })

    const deleteOneMutation = useMutation({
        mutationFn: (chatId: string) => deleteSharingChat(chatId),
        onMutate: async (chatId: string) => {
            await queryClient.cancelQueries({ queryKey: ['sharingSent'] })
            const previousShared = queryClient.getQueryData(['sharingSent'])
            removeChatsFromCache([chatId])
            if (share_id === chatId && handleNewChat) handleNewChat()
            return { previousShared }
        },
        onSuccess: data => {
            handleAlert('success', data.mensagem, 1500)
        },
        onError: (error: AxiosError, _variables, context) => {
            if (context?.previousShared) queryClient.setQueryData(['sharingSent'], context.previousShared)
            handleAlert('error', `${getMessage('msg.linkErroRevogar')}`, 1500)
            const responseStatus = error.response?.status
            if (responseStatus === 401 || responseStatus === 403) throw error
        }
    })

    const handleDeleteSingleChat = async (chatId: string) => await deleteOneMutation.mutateAsync(chatId)
    const deleteMultipleChats = async (chatIds: string[]) => await mutateDeleteMultipleChats.mutateAsync({ chatIds })
    const handleDeleteAllChats = async () => await deleteAllMutation.mutateAsync()

    return {
        sharedChats,
        totalCount: allSharedChats.length,
        isLoading,
        isError,
        refetch,
        fetchNextPage,
        hasNextPage,
        isFetchingNextPage,
        handleDeleteSingleChat,
        deleteMultipleChats,
        handleDeleteAllChats
    }
}
