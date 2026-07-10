/* @refresh reset */
import React, { useEffect, useState } from 'react'
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { LOCALES, messages } from 'src/locales'
import { v4 as uuidv4 } from 'uuid'
import { useSidebarState } from '../../hooks/useSidebarState'
import { useAgentSelection } from '../../hooks/useAgentSelection'
import { useShareChat } from '../../hooks/useShareChat'
import { useChatSignals } from '../../hooks/useChatSignals'
import { useChatHistory } from '../../hooks/useChatHistory'
import { Box, CssBaseline, Drawer } from '@mui/material'

import ChatBoxV2 from '../../components/chat-box/ChatBoxV2'
import UploadWrapper from '../../components/GenericDrawer/UploadWrapper'
import Header from '../../components/layout/Header'
import MessageToast from '../../components/message-toast/MessageToast'
import ShareChatModal from '../../components/share-chat-modal/ShareChatModal'
import { ISelectedFiles } from '../../shared/interfaces/SelectedFiles'
import { useAgent } from '../../context/AgentContext'
import { useAlert } from '../../context/AlertContext'
import { UploadModalProvider } from '../../context/UploadModalContext'
import { useUserInfo } from '../../hooks/useUserInfo'
import AgenteGabi from '../agent-page/agente-gabi-v2/AgenteGabiV2'
import AgenteTic from '../agent-page/agente-tic/AgenteTic'
import AgenteVoto from '../agent-page/agente-voto/AgenteVoto'
import NovidadesPage from '../novidades/NovidadesPage'
import { useChatNavigation } from '../../hooks/useChatNavigation'
import { usePreferences } from 'src/hooks/usePreferences'
import { AgentModel } from '../../shared/interfaces/AgentModel'
import './ChatPage.scss'
import ChatPageSidebar from 'src/components/chat-page/ChatPageSidebar'

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const ChatPage: React.FC = () => {
    // Rota e contexto
    const navigate = useNavigate()
    const location = useLocation()
    const isShared = location.pathname.includes('share')
    const { chat_id, agent_id: routeAgentId } = useParams()
    const [searchParams] = useSearchParams()
    const share_id = searchParams.get('share_id')

    const { agentId, setAgentId } = useAgent()
    const profile = useUserInfo()
    const { alerts, handleAlert } = useAlert()
    const { isLoading: isPrefsLoading } = usePreferences()

    // Hooks de UI
    const {
        isShowSidebar,
        isShowDesktopSidebar,
        isMenuClose,
        isTelaMedia,
        drawerWidth,
        currentDrawerWidth,
        handleMenuButtonClick,
        handleClikShowSidebar,
        handleClickShowSidebarOrTabSwitcher
    } = useSidebarState()

    // Sinais de reset
    const { toClearImages, setToClearImages, toClearLLMSettings, setToClearLLMSettings } = useChatSignals()

    // Histórico de chat
    const {
        chatsHistory,
        setChatsHistory,
        cachedChats,
        activeChat,
        setActiveChat,
        isLoading,
        isSuccess,
        isFetching,
        initNewChat,
        updateChatStream,
        persistChatHistory,
        onUnArchiveChat,
        handleGoToOriginalChat
    } = useChatHistory({
        chat_id,
        share_id,
        isShared,
        handleAlert,
        onClearLLMSettings: () => setToClearLLMSettings(true)
    })

    // Seleção de agente (depende de activeChat)
    const {
        selectedAgent,
        setSelectedAgent,
        isAgentSelectionEnabled,
        isModelLocked,
        setIsModelLocked,
        isAgentsLoading
    } = useAgentSelection({ activeChat })

    // Compartilhamento
    const {
        openShareModal,
        chatToShare,
        handleStartShareChat,
        handleContinueConversation,
        handleCloseShareModal,
        handleSharedChatSelect
    } = useShareChat(handleAlert, setChatsHistory)

    // Estado local
    const [resetKey, setResetKey] = useState<number>(0)
    const [updatedFoldersFromChipsActions] = useState<any[]>([])
    const [filesSelected, setFilesSelected] = useState<ISelectedFiles[]>([])
    const [isUploadModalOpen, setIsUploadModalOpen] = useState(false)

    // Navegação (depende de cachedChats e setActiveChat)
    const { handleDefaultNavigation } = useChatNavigation({
        setActiveChat,
        setSelectedAgent,
        setFilesSelected,
        cachedChats
    })

    useEffect(() => {
        if (routeAgentId && routeAgentId !== agentId) {
            setAgentId(routeAgentId)
            return
        }
        if (!routeAgentId && agentId !== null) {
            setAgentId(null)
        }
    }, [routeAgentId, agentId, setAgentId])

    useEffect(() => {
        try {
            if (typeof performance === 'undefined' || typeof performance.getEntriesByName !== 'function') return
            const marks = performance.getEntriesByName('history_to_chat_click')
            if (!marks || marks.length === 0) return
        } catch (error) {
            console.error('Erro ao acessar a Performance API:', error)
        }
    }, [activeChat?.id])

    const handleRequestOpenUpload = () => setIsUploadModalOpen(true)

    const handleOpenNewChatOrTab = (path: string, chat_id?: string) => {
        chat_id ? navigate(`/chat/${chat_id}?tab=${path}`) : navigate(`/?tab=${path}`)
    }

    const handleResetAgenteGabi = () => {
        const currentAgent = selectedAgent
        setResetKey(prevKey => prevKey + 1)
        setTimeout(() => {
            if (currentAgent) setSelectedAgent(currentAgent)
        }, 0)
    }

    const renderChatBoxV2 = () => (
        <ChatBoxV2
            profile={profile}
            activeChat={activeChat}
            onInitNewChat={initNewChat}
            updateChatStream={updateChatStream}
            filesSelected={filesSelected}
            setFilesSelected={setFilesSelected}
            onUnArchiveChat={onUnArchiveChat}
            onAlert={handleAlert}
            setActiveChat={setActiveChat}
            setSelectedAgent={setSelectedAgent}
            selectedAgent={selectedAgent}
            isSharedChat={isShared}
            isModelLocked={isModelLocked}
            setIsModelLocked={setIsModelLocked}
            shareId={share_id}
            onGoToOriginalChat={handleGoToOriginalChat}
            onContinueConversation={handleContinueConversation}
            handleStartShareChat={handleStartShareChat}
            toClearImages={toClearImages}
            toClearLLMSettings={toClearLLMSettings}
            handleOpenNewChatOrTab={handleOpenNewChatOrTab}
        />
    )

    const renderAgentContent = (effectiveAgentId: string | undefined, currentPath: string) => {
        const agentChatIdFromSharing =
            isShared && activeChat && activeChat.id_agente !== null ? activeChat.id_agente ?? '' : ''

        const tiposGeracao = ['acordao', 'voto', 'embargo_declaracao', 'tce', 'ac', 'cc']

        const getMapTipo = (tipo: string): 'ACORDAO' | 'VOTO' | 'EMBARGO_DECLARACAO' | 'TCE' | 'AC' | 'CC' => {
            const map: Record<string, 'ACORDAO' | 'VOTO' | 'EMBARGO_DECLARACAO' | 'TCE' | 'AC' | 'CC'> = {
                acordao: 'ACORDAO',
                embargo_declaracao: 'EMBARGO_DECLARACAO',
                tce: 'TCE',
                ac: 'AC',
                cc: 'CC'
            }
            return map[tipo] ?? 'VOTO'
        }

        const isAgenteGeracao =
            tiposGeracao.includes(effectiveAgentId ?? '') || tiposGeracao.includes(agentChatIdFromSharing)

        if (isAgenteGeracao) {
            const tipoParaUsar = effectiveAgentId ?? agentChatIdFromSharing ?? 'voto'
            if (currentPath.includes('/chat/') && !activeChat) return null
            return (
                <AgenteVoto
                    key={`agent-${tipoParaUsar}`}
                    activeChat={activeChat}
                    onInitNewChat={initNewChat}
                    handleStartShareChat={handleStartShareChat}
                    onUnArchiveChat={onUnArchiveChat}
                    tipoGeracao={getMapTipo(tipoParaUsar)}
                    isSharedChat={isShared}
                    shareId={share_id}
                    onGoToOriginalChat={handleGoToOriginalChat}
                    onContinueConversation={handleContinueConversation}
                    setActiveChat={setActiveChat}
                />
            )
        }

        if (effectiveAgentId === 'gabi') {
            if (currentPath.includes('/chat/') && !activeChat) return null
            return (
                <AgenteGabi
                    key={`gabi-${resetKey}`}
                    profile={profile}
                    isShow={isShowDesktopSidebar}
                    isMobile={isTelaMedia}
                    handleStartShareChat={handleStartShareChat}
                    onReset={handleResetAgenteGabi}
                    activeChat={activeChat}
                    onInitNewChat={initNewChat}
                    updateChatStream={updateChatStream}
                    onStreamEnd={persistChatHistory}
                    onUnArchiveChat={onUnArchiveChat}
                    isSharedChat={isShared}
                    shareId={share_id}
                    onGoToOriginalChat={handleGoToOriginalChat}
                    onContinueConversation={handleContinueConversation}
                    onRequestOpenUpload={handleRequestOpenUpload}
                />
            )
        }

        if (effectiveAgentId === 'tic') {
            if (currentPath.includes('/chat/') && !activeChat) return null
            return <AgenteTic key='tic' />
        }

        if (currentPath.startsWith('/agent/')) return null

        return renderChatBoxV2()
    }

    const renderMainContent = () => {
        if (isPrefsLoading || isAgentsLoading) return null

        const currentPath = location.pathname
        const browserPath = window.location.pathname
        const urlAgentId = browserPath.match(/^\/agent\/([^/]+)/)?.[1]
        const effectiveAgentId = routeAgentId ?? agentId ?? urlAgentId

        if (currentPath.startsWith('/chat/') && !currentPath.includes('/agent/')) {
            if (effectiveAgentId || browserPath.startsWith('/agent/')) return null
            return renderChatBoxV2()
        }

        if (currentPath === '/' && !effectiveAgentId) {
            return renderChatBoxV2()
        }

        return renderAgentContent(effectiveAgentId, currentPath)
    }

    const isNovidadesModalOpen = location.pathname === '/novidades'

    return (
        <UploadModalProvider>
            <Box className='chat-page__root'>
                <CssBaseline />
                <Header
                    onClickShowSidebar={handleMenuButtonClick}
                    profile={profile}
                />
                <Box
                    component='nav'
                    className='chat-page__nav'
                    sx={{ width: { md: isShowDesktopSidebar ? drawerWidth : 0 } }}>
                    <ChatPageSidebar
                        isShowSidebar={isShowSidebar}
                        isShowDesktopSidebar={isShowDesktopSidebar}
                        isMenuClose={isMenuClose}
                        isTelaMedia={isTelaMedia}
                        drawerWidth={drawerWidth}
                        currentDrawerWidth={currentDrawerWidth}
                        handleMenuButtonClick={handleMenuButtonClick}
                        handleClikShowSidebar={handleClikShowSidebar}
                        handleClickShowSidebarOrTabSwitcher={handleClickShowSidebarOrTabSwitcher}
                        profile={profile}
                        chatsHistory={chatsHistory}
                        isLoading={isLoading}
                        isSuccess={isSuccess}
                        isFetching={isFetching}
                        activeChat={activeChat}
                        setActiveChat={setActiveChat}
                        onChatClick={initNewChat}
                        updateChatHistory={setChatsHistory}
                        updatedFoldersFromChipsActions={updatedFoldersFromChipsActions}
                        filesSelected={filesSelected}
                        setFilesSelected={setFilesSelected}
                        onSharedChatSelect={handleSharedChatSelect}
                        onUnArchiveChat={onUnArchiveChat}
                        setSelectedAgent={setSelectedAgent}
                        selectedAgent={selectedAgent}
                        isArchive={!!activeChat?.arquivado || isShared}
                        setIsModelLocked={setIsModelLocked}
                        isAgentSelectionEnabled={isAgentSelectionEnabled}
                        setToClearImages={setToClearImages}
                        setToClearLLMSettings={setToClearLLMSettings}
                        handleDefaultNavigation={handleDefaultNavigation}
                    />
                </Box>

                <Box
                    component='main'
                    data-testid='chatbox-area'
                    className='chat-page__main'>
                    {renderMainContent()}
                </Box>

                <Drawer
                    anchor='right'
                    open={isNovidadesModalOpen}
                    onClose={() => navigate('/')}
                    sx={{ '& .MuiDrawer-paper': { width: '90%', maxWidth: '90%' } }}>
                    <NovidadesPage />
                </Drawer>
            </Box>

            <ShareChatModal
                data-testid='share-chat-modal'
                profile={profile}
                chat={chatToShare}
                open={openShareModal}
                onClose={handleCloseShareModal}
                handleAlert={handleAlert}
            />

            {(alerts ?? []).map((toast, index) => {
                const { ...rest } = toast
                return (
                    <MessageToast
                        key={uuidv4()}
                        {...rest}
                        index={index}
                    />
                )
            })}

            <Box sx={{ display: isUploadModalOpen ? 'block' : 'none' }}>
                <UploadWrapper
                    profile={profile}
                    updatedFoldersFromChipsActions={updatedFoldersFromChipsActions}
                    filesSelected={filesSelected}
                    setFilesSelected={setFilesSelected}
                    setSelectedAgent={setSelectedAgent as (agent: AgentModel) => void}
                    selectedAgent={selectedAgent}
                    autoOpenUpload={isUploadModalOpen}
                    onModalStateChange={(isOpen: boolean) => {
                        if (!isOpen) setIsUploadModalOpen(false)
                    }}
                />
            </Box>
        </UploadModalProvider>
    )
}

export default ChatPage
