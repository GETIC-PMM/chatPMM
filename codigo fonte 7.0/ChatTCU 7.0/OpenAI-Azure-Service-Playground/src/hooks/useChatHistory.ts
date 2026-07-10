import { useCallback, useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
    getImageByChatMessageImageId,
    getSharedChatBySharingId,
    listArchive,
    listChatMessages,
    listChats
} from 'src/infrastructure/api'
import { IChat } from 'src/infrastructure/utils/types'
import { useArchiveFunctions } from './useArchiveFunctions'
import useChat from './useChat'
import { useAppTitle } from './useAppTitle'
import { getMessage } from 'src/pages/chatpage/ChatPage'

const makePath = (chat: IChat | null) => {
    if (chat) return chat.id_agente ? `/agent/${chat.id_agente}/chat/${chat.id}` : `/chat/${chat.id}`
    return '/'
}

interface UseChatHistoryParams {
    chat_id: string | undefined
    share_id: string | null
    isShared: boolean
    handleAlert: (...args: any[]) => void
    onClearLLMSettings: () => void
}

export function useChatHistory({ chat_id, share_id, isShared, handleAlert, onClearLLMSettings }: UseChatHistoryParams) {
    const navigate = useNavigate()
    const location = useLocation()
    const chatHandler = useChat()
    const handleAppTitle = useAppTitle()

    const [chatsHistory, setChatsHistory] = useState<IChat[]>([])
    const [cachedChats, setCachedChats] = useState<IChat[]>([])
    const [chatId, setChatId] = useState<string>('')
    const [activeChat, setActiveChat] = useState<IChat | null>(null)
    const chatRef = useRef<IChat>({} as IChat)

    // Sync chatId com params da rota
    useEffect(() => {
        if (chat_id) setChatId(chat_id)
        else if (share_id) setChatId(share_id)
        else setChatId('')
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [chat_id, share_id])

    // Dispara reset de LLM ao trocar de chat
    useEffect(() => {
        if (chatId) onClearLLMSettings()
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [chatId])

    // Sync chatRef
    useEffect(() => {
        if (activeChat) chatRef.current = activeChat
    }, [activeChat])

    // Query: histórico de chats
    const { isLoading, isSuccess, isFetching } = useQuery({
        queryKey: ['chatHistory'],
        queryFn: listChats,
        onError: () => handleAlert('error', `${getMessage('msg.chatErroListar')}`),
        onSuccess: (data: IChat[]) => setChatsHistory(data),
        staleTime: Infinity,
        cacheTime: Infinity,
        refetchOnWindowFocus: false
    })

    // Query: mensagens do chat ativo
    useQuery({
        queryKey: ['cachedChats', chatId],
        queryFn: async () => {
            if (!chatId) return null
            if (!isShared) return listChatMessages(chatId)
            const compart = await getSharedChatBySharingId(chatId)
            compart.chat.shared = true
            return compart.chat
        },
        onSuccess: data => {
            if (data) {
                const isArchiveTab = new URLSearchParams(window.location.search).get('tab') === 'archive'
                const chatComStatus = { ...data, arquivado: isArchiveTab ?? data.arquivado ?? false }
                setActiveChat(chatComStatus)
                setCachedChats(prev => {
                    const alreadyExists = prev.some(c => c.id === data.id)
                    if (alreadyExists) return prev.map(c => (c.id === data.id ? chatComStatus : c))
                    return [...prev, chatComStatus]
                })
                getImageLoaded(data.mensagens, data.id)
            }
        },
        onError: () => {
            const isHome = !location.pathname.includes('chat')
            if (isShared || isHome) {
                handleAlert('error', `${getMessage('msg.linkRevogado')}`)
                navigate('/')
            } else {
                handleAlert('error', `${getMessage('msg.chatErroListar')}`)
            }
        },
        staleTime: 5 * 60 * 1000,
        cacheTime: 5 * 60 * 1000,
        refetchOnWindowFocus: false,
        refetchOnReconnect: false,
        refetchOnMount: false,
        retry: 3,
        retryDelay: 1 * 1000,
        enabled: !!chatId
    })

    // Archive
    const handleAfterArchive = useCallback(() => navigate('/'), [navigate])
    const { handleArchiveChat } = useArchiveFunctions('', activeChat, handleAfterArchive)

    const onUnArchiveChat = async (chat: IChat | null) => {
        if (!chat) return
        await handleArchiveChat(chat)
        setActiveChat(prev => (prev?.id === chat.id ? { ...prev, arquivado: false } : prev))
        setCachedChats(prev => prev.map(c => (c.id === chat.id ? { ...c, arquivado: false } : c)))
        navigate(`${makePath({ ...chat, arquivado: false })}?tab=history`)
    }

    // Imagens
    const fetchImageById = async (activeChatId: string, messageCodigo: string, imageId: string) => {
        const image = await getImageByChatMessageImageId(activeChatId, messageCodigo, imageId)
        return image?.image_base64 ?? null
    }

    const getUpdatedMessageImages = async (message: any, activeChatId: string) => {
        if (!(message.imagens?.length > 0 && message.papel === 'USER')) return null
        const newImages = await Promise.all(
            message.imagens.map((image_id: string) => fetchImageById(activeChatId, message.codigo, image_id))
        )
        return { codigo: message.codigo, imagens: newImages }
    }

    const updateMessageWithImages = (message: any, updatedImagesList: any[]) => {
        const updated = updatedImagesList.find(item => item && item.codigo === message.codigo)
        return updated ? { ...message, imagens: updated.imagens } : message
    }

    const getImageLoaded = async (messages: any, activeChatId: string) => {
        if (!messages?.length || !activeChatId) return
        const updatedImagesList = await Promise.all(
            messages.map((message: any) => getUpdatedMessageImages(message, activeChatId))
        )
        setActiveChat(prev => {
            if (!prev) return prev
            return {
                ...prev,
                mensagens: prev.mensagens.map(msg => updateMessageWithImages(msg, updatedImagesList))
            }
        })
    }

    // Handlers de chat
    const handleSetActiveChat = (chatUpdated: IChat) => {
        if (!chatUpdated) return
        chatHandler.set(chatUpdated)
        const idMatch = chatHandler.isChatById(chatUpdated) || chatHandler.isChatByTempChatId(chatUpdated)
        if (idMatch) {
            setActiveChat(() => chatUpdated)
            handleAppTitle(`ChatTCU Playground | ${chatUpdated.titulo?.toUpperCase()}`)
            return
        }
        if (chatUpdated.id === '' && chatUpdated.temp_chat_id) {
            const activeMatch = chatHandler.get()
            if (activeMatch?.temp_chat_id === chatUpdated.temp_chat_id) {
                setActiveChat(() => chatUpdated)
            }
        }
    }

    const updateChatHistorys = (updatedChat: IChat) => {
        setChatsHistory(prevChats =>
            Object.values(prevChats).map(chat => {
                chatHandler.set(chat)
                return chatHandler.isChatById(updatedChat) || chatHandler.isChatByTempChatId(updatedChat)
                    ? updatedChat
                    : chat
            })
        )
    }

    const updateCachedChats = (updatedChat: IChat) => {
        setCachedChats(prev =>
            prev.map(chat => {
                chatHandler.set(chat)
                return chatHandler.isChatById(updatedChat) || chatHandler.isChatByTempChatId(updatedChat)
                    ? updatedChat
                    : chat
            })
        )
    }

    const initNewChat = (newChat: IChat | null) => {
        setActiveChat(newChat)
        if (newChat) {
            setCachedChats(prev => [newChat, ...Object.values(prev)])
            setChatsHistory(prev => [newChat, ...Object.values(prev)])
        }
    }

    const updateChatStream = (updatedChat: IChat) => {
        handleSetActiveChat(updatedChat)
    }

    const persistChatHistory = (updatedChat: IChat) => {
        updateCachedChats(updatedChat)
        updateChatHistorys(updatedChat)
        handleAppTitle(`ChatTCU Playground | ${updatedChat.titulo?.toUpperCase()}`)
    }

    const handleGoToOriginalChat = async (chat: IChat | null) => {
        if (!chat) return
        const { id: chatId } = chat
        const arquivados = await listArchive()
        if (!arquivados) {
            navigate(`/chat/${chatId}?tab=history`)
            return
        }
        const isArquivado = arquivados.find(a => a.id === chatId)
        if (isArquivado) {
            navigate(`/chat/${chatId}?tab=archive`)
        } else if (chat.id_agente && chat.id_agente !== '') {
            navigate(`/agent/${chat.id_agente}/chat/${chatId}?tab=history`)
        } else {
            navigate(`/chat/${chatId}?tab=history`)
        }
    }

    return {
        chatsHistory,
        setChatsHistory,
        cachedChats,
        activeChat,
        setActiveChat,
        chatRef,
        isLoading,
        isSuccess,
        isFetching,
        initNewChat,
        updateChatStream,
        persistChatHistory,
        onUnArchiveChat,
        handleGoToOriginalChat
    }
}
