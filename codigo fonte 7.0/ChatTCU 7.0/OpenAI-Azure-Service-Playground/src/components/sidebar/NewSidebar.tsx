import {
    atualizaBasesConhecimentosSelecionadoNoCache,
    getBasesConhecimentosByValue
} from './history/BasesConhecimentosAccordion'
import React, { useEffect, useState } from 'react'
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { usePromptContext } from '../../context/PromptContext'
import { useAgent } from '../../context/AgentContext'
import { useQueryClient } from '@tanstack/react-query'
import { Box, Toolbar } from '@mui/material'

import { IChat, ISharedChat } from '../../infrastructure/utils/types'
import { AgentModel } from '../../shared/interfaces/AgentModel'
import { ISelectedFiles } from '../../shared/interfaces/SelectedFiles'
import { ContentType } from '../../shared/types/content-type'
import { useAppTitle } from '../../hooks/useAppTitle'
import { IUserInfo } from '../../hooks/useUserInfo'
import Archive from './archive/Archive'
import History from './history/History'
import Sharing from './sharing/Sharing'
import SidebarSwitcher from './sidebar-switcher/SidebarSwitcher'
import Upload from './upload/Upload'

import './NewSidebar.scss'
import PromptsLibrary from './prompts/prompt-library/PromptsLibrary'

interface INewSidebar {
    profile: IUserInfo
    isShow: boolean
    isMobile: boolean
    chatsHistory: IChat[]
    isLoading: boolean
    isSuccess: boolean
    isFetching: boolean
    activeChat: IChat | null
    setActiveChat: any
    hasMoreChats: boolean
    onChatClick: (chat: IChat | null, newChat?: boolean) => void
    updateChatHistory: React.Dispatch<React.SetStateAction<IChat[]>>
    hideSidebar: () => void
    updatedFoldersFromChipsActions: any[]
    filesSelected: ISelectedFiles[]
    setFilesSelected: React.Dispatch<React.SetStateAction<ISelectedFiles[]>>
    onClickShowSidebar: (newState: boolean) => void
    onSharedChatSelect: (sharedChat: ISharedChat) => void
    onUnArchiveChat: (chat: IChat | null) => void
    isArchive: boolean
    isAgentSelectionEnabled: boolean
    setSelectedAgent: any
    selectedAgent: AgentModel | undefined
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
    setToClearImages: React.Dispatch<React.SetStateAction<boolean>>
    setToClearLLMSettings: React.Dispatch<React.SetStateAction<boolean>>
    isMenuClose?: boolean
    handleDefaultNavigation: () => void
}

const NewSidebar: React.FC<INewSidebar> = ({
    profile,
    isShow,
    isMobile,
    chatsHistory,
    isLoading,
    isSuccess,
    isFetching,
    activeChat,
    setActiveChat,
    hasMoreChats,
    onChatClick,
    updateChatHistory,
    hideSidebar,
    updatedFoldersFromChipsActions,
    filesSelected,
    setFilesSelected,
    onClickShowSidebar,
    onSharedChatSelect,
    onUnArchiveChat,
    setSelectedAgent,
    selectedAgent,
    isArchive,
    isAgentSelectionEnabled,
    setIsModelLocked,
    setToClearImages,
    setToClearLLMSettings,
    isMenuClose,
    handleDefaultNavigation
}) => {
    const location = useLocation()
    const router = useNavigate()
    const [searchParams] = useSearchParams()
    const queryClient = useQueryClient()
    const { setPromptContent } = usePromptContext()
    const { setAgentId } = useAgent()

    const tabValue = searchParams.get('tab') ?? 'history'

    const [selectedTab, setSelectedTab] = useState<ContentType>(tabValue as ContentType)

    const handleAppTitle = useAppTitle()

    useEffect(() => {
        setSelectedTab(tabValue as ContentType)
    }, [tabValue, setSelectedTab])

    const handleTabChange = tabValue => {
        const shared_id = searchParams.get('share_id')
        const isShared = location.pathname.includes('share')
        const isChatOrAgentOpen = location.pathname.includes('chat') || location.pathname.includes('agent')
        const isSharedChatOpen = selectedTab === 'share' && isShared && shared_id
        const isNovidadesPage = location.pathname.includes('novidades')

        setSelectedTab(tabValue as ContentType)

        handleDefaultNavigation()

        // Se estiver na página de novidades ou em chat/agent aberto, sempre navega para a raiz
        isSharedChatOpen || isChatOrAgentOpen || isNovidadesPage
            ? router(`/?tab=${tabValue}`)
            : router(`${location.pathname}?tab=${tabValue}`)

        onClickShowSidebar(true)
    }

    const handleTabAgent = (tabValue: ContentType) => {
        // 1. Navega e atualiza contexto PRIMEIRO para evitar render intermediário
        //    onde path ainda é /chat/:id mas activeChat já é null (causa flash "Olá, Rafael")
        setAgentId(tabValue)
        setSelectedTab(tabValue as ContentType)
        router(`/agent/${tabValue}`)

        // 2. Defere os resets de estado para o próximo microtask.
        //    Assim a URL já terá mudado quando o render processar activeChat=null,
        //    evitando que ChatBoxV2 renderize a tela de boas-vindas.
        Promise.resolve().then(() => {
            handleDefaultNavigation()
            setActiveChat(null)
            setToClearImages(true)
            setToClearLLMSettings(true)
            setSelectedAgent(undefined)
        })

        hideSidebar()
        onClickShowSidebar(true)
    }

    const handleNewChat = (newChat?: boolean) => {
        setToClearImages(true)
        setToClearLLMSettings(true)
        window.dispatchEvent(new CustomEvent('resetModel'))

        router('/')
        handleDefaultNavigation()

        onChatClick(null, newChat)

        try {
            const defaultAgent = getBasesConhecimentosByValue(queryClient, null)
            if (defaultAgent) {
                atualizaBasesConhecimentosSelecionadoNoCache(queryClient, defaultAgent)
                setSelectedAgent(defaultAgent)
            } else {
                setSelectedAgent(undefined)
            }
        } catch (error) {
            console.error('Erro ao resetar agente:', error)
            setSelectedAgent(undefined)
        }

        setIsModelLocked(false)
        handleAppTitle('ChatTCU Playground')
        hideSidebar()
    }

    const handleSelectChat = (chat, type) => {
        if (type === 'archived') {
            onChatClick(chat)
            setSelectedTab('archive')
        } else if (type === 'shared') {
            onSharedChatSelect(chat)
            setSelectedTab('share')
        } else {
            // Para history, o clique agora é tratado dentro de HistoryContent via hook useChatNavigation,
            // então aqui não precisamos mais chamar onChatClick.
            setSelectedTab('history')
        }

        hideSidebar()
    }

    const handleNewChatWithPrompt = (promptContent: string) => {
        // Primeiro executa a lógica normal do novo chat
        handleNewChat()

        // Depois de um delay, define o conteúdo do prompt
        setTimeout(() => {
            setPromptContent(promptContent)
        }, 200)
    }

    const renderSidebar = () => {
        switch (selectedTab) {
            case 'files':
                return (
                    <Upload
                        profile={profile}
                        updatedFoldersFromChipsActions={updatedFoldersFromChipsActions}
                        filesSelected={filesSelected}
                        setFilesSelected={setFilesSelected}
                        setSelectedAgent={setSelectedAgent}
                        selectedAgent={selectedAgent}
                    />
                )
            case 'share':
                return (
                    <Sharing
                        onSharedChatSelect={chat => handleSelectChat(chat, 'shared')}
                        profile={profile}
                        handleNewChat={handleNewChat}
                        share_id={searchParams.get('share_id')}
                    />
                )
            case 'archive':
                return (
                    <Archive
                        profile={profile}
                        isShow={isShow}
                        isMobile={isMobile}
                        onChatClick={chat => handleSelectChat(chat, 'archived')}
                        onUnArchiveChat={onUnArchiveChat}
                        handleNewChat={handleNewChat}
                        activeChat={activeChat}
                    />
                )

            case 'prompts':
                return (
                    <PromptsLibrary
                        profile={profile}
                        isShow={isShow}
                        isMobile={isMobile}
                        hideSidebar={hideSidebar}
                        onNewConversationWithPrompt={handleNewChatWithPrompt} // Adicione esta prop
                    />
                )

            default:
                return (
                    <History
                        profile={profile}
                        isShow={isShow}
                        isMobile={isMobile}
                        chatsHistory={chatsHistory}
                        isLoading={isLoading}
                        isSuccess={isSuccess}
                        isFetching={isFetching}
                        activeChat={activeChat}
                        setActiveChat={setActiveChat}
                        hasMoreChats={hasMoreChats}
                        onChatClick={onChatClick}
                        updateChatHistory={updateChatHistory}
                        hideSidebar={hideSidebar}
                        setSelectedAgent={setSelectedAgent}
                        isArchive={isArchive}
                        isAgentSelectionEnabled={isAgentSelectionEnabled}
                        setIsModelLocked={setIsModelLocked}
                    />
                )
        }
    }

    const openFilesTab = () => {
        setSelectedTab('files')
        setTimeout(() => {
            onClickShowSidebar(true)
        }, 50)
    }

    useEffect(() => {
        const params = new URLSearchParams(location.search)
        if (params.get('tab') === 'files') {
            openFilesTab()
        }
        // eslint-disable-next-line
    }, [location])

    return (
        <Box className='new-sidebar'>
            <Toolbar />
            <Box className='new-sidebar__container'>
                <SidebarSwitcher
                    profile={profile}
                    selected={selectedTab}
                    onClickNewChat={handleNewChat}
                    onContentTypeChange={handleTabChange}
                    handleTabAgent={handleTabAgent}
                    hideSidebar={hideSidebar}
                    isMenuClose={isMenuClose}
                />
                {!isMenuClose && <Box sx={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>{renderSidebar()}</Box>}
            </Box>
        </Box>
    )
}

export default NewSidebar
