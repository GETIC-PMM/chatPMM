import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQueryClient, useMutation } from '@tanstack/react-query'
import { AxiosError } from 'axios'
import { continueChatBySharingId } from 'src/infrastructure/api'
import { IChat, ISharedChat } from 'src/infrastructure/utils/types'
import { getMessage } from 'src/pages/chatpage/ChatPage'

type AlertHandler = (...args: any[]) => void

const makePath = (chat: IChat | null) => {
    if (chat) return chat.id_agente ? `/agent/${chat.id_agente}/chat/${chat.id}` : `/chat/${chat.id}`
    return '/'
}

export function useShareChat(
    handleAlert: AlertHandler,
    setChatsHistory: React.Dispatch<React.SetStateAction<IChat[]>>
) {
    const navigate = useNavigate()
    const queryClient = useQueryClient()

    const [openShareModal, setOpenShareModal] = useState(false)
    const [chatToShare, setChatToShare] = useState<IChat | null>(null)

    const mutateContinueChat = useMutation((shareId: string) => continueChatBySharingId(shareId), {
        onSuccess: async data => {
            handleAlert('success', `${getMessage('msg.chatContinuado')}`)
            if (data?.id) {
                navigate(`${makePath(data as IChat)}?tab=history`, { replace: true })
                setChatsHistory(prev => {
                    if (!Array.isArray(prev)) return [data]
                    const exists = prev.some(chat => chat.id === data.id)
                    if (exists) return prev
                    return [data, ...prev]
                })
                await queryClient.invalidateQueries({ queryKey: ['listFolders'] })
            } else {
                handleAlert('error', `${getMessage('msg.chatErroContinuar')}`)
            }
        },
        onError: () => {
            handleAlert('error', `${getMessage('msg.chatErroContinuar')}`)
        },
        useErrorBoundary: (error: AxiosError) => {
            const status = error.response?.status
            return status === 401 || status === 403
        }
    })

    const handleStartShareChat = (chat: IChat) => {
        setChatToShare(chat)
        setOpenShareModal(true)
    }

    const handleContinueConversation = async (shareId: string | null | undefined) => {
        if (!shareId) return
        await mutateContinueChat.mutateAsync(shareId)
    }

    const handleCloseShareModal = () => {
        setOpenShareModal(false)
        setChatToShare(null)
    }

    const handleSharedChatSelect = (sharedChat: ISharedChat) => {
        navigate(`/share?share_id=${sharedChat.id}&tab=share`)
    }

    return {
        openShareModal,
        chatToShare,
        handleStartShareChat,
        handleContinueConversation,
        handleCloseShareModal,
        handleSharedChatSelect
    }
}
