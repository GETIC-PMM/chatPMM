import { AxiosError } from 'axios'
import React, { useState } from 'react'
import { LOCALES, messages } from 'src/locales'

import { useMutation } from '@tanstack/react-query'
import { Box } from '@mui/material'

import { IChat } from '../../../infrastructure/utils/types'
import { getSidebarTabClassName } from '../../../infrastructure/utils/util'
import { useAlert } from '../../../context/AlertContext'
import { useAppTitle } from '../../../hooks/useAppTitle'
import { IUserInfo } from '../../../hooks/useUserInfo'
import { renameChat } from '../../../infrastructure/api'

import ShareChatModal from '../../share-chat-modal/ShareChatModal'
import HistoryContent from './components/history-content/HistoryContent'

interface IHistory {
    profile: IUserInfo
    isShow: boolean
    isMobile: boolean
    chatsHistory: IChat[]
    isSuccess: boolean
    isFetching: boolean
    activeChat: IChat | null
    onChatClick: (chat: IChat | null) => void
    updateChatHistory: React.Dispatch<React.SetStateAction<IChat[]>>
    hideSidebar: () => void
    setSelectedAgent: any
    isArchive: boolean
    isAgentSelectionEnabled: boolean
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
}

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const History: React.FC<IHistory> = ({
    profile,
    isMobile,
    isShow,
    chatsHistory,
    isSuccess,
    isFetching,
    onChatClick,
    hideSidebar,
    updateChatHistory,
    setSelectedAgent,
    isArchive,
    activeChat,
    isAgentSelectionEnabled,
    setIsModelLocked
}) => {
    const [fixadoExpanded, setFixadoExpanded] = useState(true)
    const [recenteExpanded, setRecenteExpanded] = useState(true)

    const [chatToBeShared, setChatToBeShared] = useState<IChat | null>(null)

    const { handleAlert } = useAlert()

    const handleAppTitle = useAppTitle()

    const mutateEditChat = useMutation(
        async (chat: IChat) => await renameChat({ chat_id: chat.id, novo_nome: chat.titulo }),
        {
            onSuccess: () => {
                handleAlert('success', `${getMessage('msg.chatRenomeado')}`)
            },
            onError: () => {
                handleAlert('error', `${getMessage('msg.chatErroRenomear')}`)
            },
            useErrorBoundary: (error: AxiosError) => {
                const responseStatus = error.response?.status
                return responseStatus === 401 || responseStatus === 403
            }
        }
    )

    const handleNewChat = () => {
        onChatClick(null)
        handleAppTitle('ChatTCU')
        hideSidebar()
    }

    const handleShowDeleteFixedModal = () => null

    const handlEditChat = async (chat: IChat) => {
        updateChatHistory(prevChats =>
            Object.values(prevChats).map(prevChat =>
                prevChat.id === chat.id ? { ...prevChat, titulo: chat.titulo, editing: false } : prevChat
            )
        )
        await mutateEditChat.mutateAsync(chat)
    }

    const handleInputChange = (chatId: string, newTitle: string) => {
        updateChatHistory(prevChats =>
            prevChats.map(chat => (chat.id === chatId ? { ...chat, titulo: newTitle } : chat))
        )
    }

    const handleChatClick = (chat: IChat) => {
        onChatClick(chat)

        handleAppTitle(`ChatTCU | ${chat.titulo?.toUpperCase()}`)
        hideSidebar()
    }

    const [anchorEl2, setAnchorEl2] = useState(null)

    const handleClick2 = event => {
        event.stopPropagation()
        setAnchorEl2(event.currentTarget)
    }

    const handleClose2 = () => {
        setAnchorEl2(null)
    }

    const [anchorEl, setAnchorEl] = useState(null)

    const handleClick = event => {
        event.stopPropagation()
        setAnchorEl(event.currentTarget)
    }

    const handleClose = () => {
        setAnchorEl(null)
    }

    const handleStartShareChat = (chat: IChat) => {
        setChatToBeShared(chat)
    }

    const handleShareChatModalClose = () => {
        setChatToBeShared(null)
    }
    return (
        <Box className='history'>
            <Box className={getSidebarTabClassName(isMobile, isShow)}>
                <Box data-testid='share-chat-modal'>
                    <ShareChatModal
                        profile={profile}
                        chat={chatToBeShared}
                        onClose={handleShareChatModalClose}
                        open={Boolean(chatToBeShared)}
                        handleAlert={handleAlert}
                    />
                </Box>
                <Box>
                    <Box className='history__container'>
                        <HistoryContent
                            profile={profile}
                            anchorEl={anchorEl}
                            anchorEl2={anchorEl2}
                            fixadoExpanded={fixadoExpanded}
                            handlEditChat={handlEditChat}
                            handleClick={handleClick}
                            handleClick2={handleClick2}
                            handleClose={handleClose}
                            handleClose2={handleClose2}
                            handleInputChange={handleInputChange}
                            handleStartShareChat={handleStartShareChat}
                            handleShowDeleteFixedModal={handleShowDeleteFixedModal}
                            recenteExpanded={recenteExpanded}
                            setFixadoExpanded={setFixadoExpanded}
                            setRecenteExpanded={setRecenteExpanded}
                            handleNewChat={handleNewChat}
                            handleChatClick={handleChatClick}
                            activeChat={activeChat}
                        />
                    </Box>
                </Box>
            </Box>
        </Box>
    )
}

export default History
