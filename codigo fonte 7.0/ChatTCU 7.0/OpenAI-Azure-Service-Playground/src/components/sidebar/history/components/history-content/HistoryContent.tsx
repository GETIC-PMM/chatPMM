import React, { useCallback, useContext, useMemo, useState } from 'react'
import { formatMessage } from 'src/locales/intlHelper'

import { Box } from '@mui/material'

import { IChat } from '../../../../../infrastructure/utils/types'
import { Environment, EnvironmentContext } from '../../../../../context/AppContext'
import { IUserInfo } from '../../../../../hooks/useUserInfo'
import FilterField from '../../../../filter-field/FilterField'
import If from '../../../../operator/if'
import DeleteAllChatsFixedModal from './components/delete-all-chats-fixed-modal/DeleteAllChatsFixedModal'
import DeleteAllChatsRecentModal from './components/delete-all-chats-recent-modal/DeleteAllChatsRecent'
import DeleteChatsSelectedModal from './components/delete-chats-selected-modal/DeleteChatsSelectedModal'
import HistoryAccordion from './components/history-accordion/HistoryAccordion'
import { useHistoryContentFunctions } from '../../historyContentFunctions'
import { useArchiveFunctions } from '../../../../../hooks/useArchiveFunctions'
import { useChatNavigation } from '../../../../../hooks/useChatNavigation'

import '../../History.scss'

export interface IHistoryContentProps {
    profile: IUserInfo
    fixadoExpanded: boolean
    recenteExpanded: boolean
    setFixadoExpanded: React.Dispatch<React.SetStateAction<boolean>>
    setRecenteExpanded: React.Dispatch<React.SetStateAction<boolean>>

    handleClick: (event: any) => void
    handleClick2: (event: any) => void
    handleClose: () => void
    handleClose2: () => void
    handleStartShareChat: (chat: IChat) => void

    handlEditChat: (chat: IChat) => Promise<void>
    handleInputChange: (chatId: string, newTitle: string) => void
    handleShowDeleteFixedModal: () => void

    anchorEl: any
    anchorEl2: any

    handleNewChat: () => void
    handleChatClick: (chat: IChat) => void
    activeChat: IChat | null
}

const HistoryContent: React.FC<IHistoryContentProps> = ({
    profile,
    fixadoExpanded,
    recenteExpanded,
    setFixadoExpanded,
    setRecenteExpanded,
    handleClick,
    handleClick2,
    handleClose,
    handleClose2,
    handleStartShareChat,
    handlEditChat,
    handleInputChange,
    handleShowDeleteFixedModal,
    anchorEl,
    anchorEl2,
    handleNewChat,
    handleChatClick: handleChatClickProp,
    activeChat
}) => {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams

    const { openChatUrl } = useChatNavigation({
        setActiveChat: () => {},
        setSelectedAgent: () => {},
        setFilesSelected: () => []
    })

    const handleChatClick = useCallback(
        (chat: IChat) => {
            try {
                if (typeof performance !== 'undefined' && typeof performance.mark === 'function') {
                    performance.mark('history_to_chat_click')
                }
            } catch (error) {
                return `Erro ao clicar no chat: ${error}`
            }

            handleChatClickProp(chat)
            openChatUrl(chat)
        },
        [handleChatClickProp, openChatUrl]
    )

    const handleAfterArchive = useCallback(() => {
        handleNewChat()
    }, [handleNewChat])

    const [searchText, setSearchText] = useState<string>('')
    const [isFixedSelectionMode, setIsFixedSelectionMode] = useState(false)
    const [isRecentSelectionMode, setIsRecentSelectionMode] = useState(false)
    const [selectedFixedChats, setSelectedFixedChats] = useState<string[]>([])
    const [selectedRecentChats, setSelectedRecentChats] = useState<string[]>([])
    const [openModalDeleteSelected, setOpenModalDeleteSelected] = useState(false)
    const [deleteSelectedType, setDeleteSelectedType] = useState<'fixed' | 'recent'>('fixed')

    const {
        openModalDeleteAllFixed,
        setOpenModalDeleteAllFixed,
        openModalDeleteAllRecent,
        setOpenModalDeleteAllRecent,
        handleScroll,
        fixOrUnpinChat,
        deleteChat,
        deleteMultipleChats,
        handleUnfixAllChats,
        handleClearPinnedConversations,
        handleClearRecentsConversations,
        fixedData,
        recentData,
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
    } = useHistoryContentFunctions(handleNewChat, searchText, activeChat)

    const { handleArchiveChat } = useArchiveFunctions('', activeChat, handleAfterArchive)

    const fixedChats = useMemo(() => fixedData?.pages.flatMap(page => page.chats) ?? [], [fixedData])
    const recentChats = useMemo(() => recentData?.pages.flatMap(page => page.chats) ?? [], [recentData])

    const fixedTotal = useMemo(() => fixedData?.pages[0]?.total ?? 0, [fixedData])
    const recentTotal = useMemo(() => recentData?.pages[0]?.total ?? 0, [recentData])

    const hasTotalChats = useMemo(() => {
        if (isLoadingRecentChats || isLoadingFixedChats || searchText !== '') {
            return true
        }
        return fixedChats.length > 0 || recentChats.length > 0
    }, [fixedChats.length, recentChats.length, isLoadingRecentChats, isLoadingFixedChats, searchText])

    const showNoResultsState = useMemo(() => {
        return !isLoadingFixedChats && !isLoadingRecentChats && recentChats.length === 0 && fixedChats.length === 0
    }, [isLoadingFixedChats, isLoadingRecentChats, recentChats.length, fixedChats.length])

    const showEmptyState = useMemo(() => {
        return !hasTotalChats && showNoResultsState
    }, [hasTotalChats, showNoResultsState])

    const showLoadingStateFixed = useMemo(() => {
        return (
            (isLoadingFixedChats && fixedChats.length === 0) ||
            (!isLoadingFixedChats && fixedChats.length > 0) ||
            (searchText !== '' && fixedChats.length > 0)
        )
    }, [isLoadingFixedChats, fixedChats.length, searchText])

    const showLoadingStateRecents = useMemo(() => {
        return (
            (isLoadingRecentChats && recentChats.length === 0) ||
            (!isLoadingRecentChats && recentChats.length > 0) ||
            (searchText !== '' && recentChats.length > 0)
        )
    }, [isLoadingRecentChats, recentChats.length, searchText])

    const handleToggleFixedSelectionMode = () => {
        setIsFixedSelectionMode(prev => !prev)
        setSelectedFixedChats([])
    }

    const handleToggleSelectFixedChat = (chatId: string) => {
        setSelectedFixedChats(prev => (prev.includes(chatId) ? prev.filter(id => id !== chatId) : [...prev, chatId]))
    }

    const handleSelectAllFixedChats = useCallback(() => {
        const allChatIds = fixedChats.map(chat => chat.id)

        if (selectedFixedChats.length === allChatIds.length) {
            setSelectedFixedChats([])
        } else {
            setSelectedFixedChats(allChatIds)
        }
    }, [fixedChats, selectedFixedChats.length])

    const handleDeleteSelectedFixedChats = useCallback(() => {
        if (selectedFixedChats.length === 0) return
        setDeleteSelectedType('fixed')
        setOpenModalDeleteSelected(true)
    }, [selectedFixedChats.length])

    const handleToggleRecentSelectionMode = () => {
        setIsRecentSelectionMode(prev => !prev)
        setSelectedRecentChats([])
    }

    const handleToggleSelectRecentChat = (chatId: string) => {
        setSelectedRecentChats(prev => (prev.includes(chatId) ? prev.filter(id => id !== chatId) : [...prev, chatId]))
    }

    const handleSelectAllRecentChats = useCallback(() => {
        const allChatIds = recentChats.map(chat => chat.id)

        if (selectedRecentChats.length === allChatIds.length) {
            setSelectedRecentChats([])
        } else {
            setSelectedRecentChats(allChatIds)
        }
    }, [recentChats, selectedRecentChats.length])

    const handleDeleteSelectedRecentChats = useCallback(() => {
        if (selectedRecentChats.length === 0) return
        setDeleteSelectedType('recent')
        setOpenModalDeleteSelected(true)
    }, [selectedRecentChats.length])

    const handleConfirmDeleteSelected = useCallback(async () => {
        try {
            const chatsToDelete = deleteSelectedType === 'fixed' ? selectedFixedChats : selectedRecentChats

            if (deleteSelectedType === 'fixed') {
                setSelectedFixedChats([])
                setIsFixedSelectionMode(false)
            } else {
                setSelectedRecentChats([])
                setIsRecentSelectionMode(false)
            }

            setOpenModalDeleteSelected(false)

            await deleteMultipleChats(chatsToDelete)
        } catch (error) {
            console.error('Erro ao excluir chats selecionados:', error)
        }
    }, [deleteSelectedType, selectedFixedChats, selectedRecentChats, deleteMultipleChats])

    const selectedCount = useMemo(
        () => (deleteSelectedType === 'fixed' ? selectedFixedChats.length : selectedRecentChats.length),
        [deleteSelectedType, selectedFixedChats.length, selectedRecentChats.length]
    )

    const handleToggleFixado = useCallback(() => {
        setFixadoExpanded(prevState => !prevState)
    }, [setFixadoExpanded])

    const handleToggleRecente = useCallback(() => {
        setRecenteExpanded(prevState => !prevState)
    }, [setRecenteExpanded])

    return (
        <Box
            className={`history__message-list ${inTeams ? 'history__message-list-teams' : ''}`}
            onScroll={handleScroll}
            data-testid='history-content'>
            <If test={hasTotalChats}>
                <Box
                    className='history__fixados-recentes'
                    data-testid='fixed-recent-container'>
                    <Box>
                        <FilterField
                            data-testid='filter-field'
                            onFilterChange={setSearchText}
                            placeholder={formatMessage('label.filtrarRecentesFixados')}
                            icon_position='end'
                        />
                    </Box>

                    <If test={showNoResultsState}>
                        <Box
                            className='history__nenhum-arquivo'
                            data-testid='no-results-message'>
                            <Box className='history__nenhum-arquivo-icon'>
                                <span className='icon-search' />
                            </Box>
                            <p className='history__nenhum-arquivo-title'>Nenhum resultado encontrado</p>
                            <Box className='history__nenhum-arquivo-subtitle'>
                                Que tal tentar novamente com outras palavras?
                            </Box>
                        </Box>
                    </If>

                    <If test={showLoadingStateFixed}>
                        <HistoryAccordion
                            isFixeds
                            profile={profile}
                            onChange={handleToggleFixado}
                            expanded={fixadoExpanded}
                            chats={fixedChats}
                            summaryAriaControls='panel1a-content'
                            summaryId='panel1a-header'
                            summaryClassName=''
                            summaryClassNameTitle='history__titulo-fixados'
                            summaryTitle={formatMessage('label.fixados')}
                            counter={fixedTotal}
                            handleClick={handleClick2}
                            anchorEl={anchorEl2}
                            handleClose={handleClose2}
                            handleOpenConfirmClearAllDialog={handleUnfixAllChats}
                            handleChatClick={handleChatClick}
                            fixChatOnTop={fixOrUnpinChat}
                            handleStartShareChat={handleStartShareChat}
                            handleInputChange={handleInputChange}
                            handlEditChat={handlEditChat}
                            handleShowDeleteFixedModal={() => setOpenModalDeleteAllFixed(true)}
                            isLoading={isLoadingFixedChats}
                            isError={isErrorFixedChats}
                            isLoadingNextPage={isFetchingNextFixedPage}
                            hasNextPage={hasNextFixedPage ?? false}
                            onLoadMore={fetchNextFixedPage}
                            activeChat={activeChat}
                            isSelectionMode={isFixedSelectionMode}
                            selectedChats={selectedFixedChats}
                            onToggleSelectionMode={handleToggleFixedSelectionMode}
                            onToggleSelectChat={handleToggleSelectFixedChat}
                            onSelectAllChats={handleSelectAllFixedChats}
                            onDeleteSelectedChats={handleDeleteSelectedFixedChats}
                            handleNewChat={handleNewChat}
                            handleDeleteChat={deleteChat}
                            handleArchiveChat={handleArchiveChat}
                        />
                    </If>

                    <If test={showLoadingStateRecents}>
                        <HistoryAccordion
                            profile={profile}
                            onChange={handleToggleRecente}
                            expanded={recenteExpanded}
                            chats={recentChats}
                            summaryAriaControls='panel2a-content'
                            summaryId='panel2a-header'
                            summaryClassName='accordionSummaryRecentes'
                            summaryClassNameTitle='history__titulo-recentes'
                            summaryTitle={formatMessage('label.recentes')}
                            counter={recentTotal}
                            handleClick={handleClick}
                            anchorEl={anchorEl}
                            handleClose={handleClose}
                            handleShowModal={() => setOpenModalDeleteAllRecent(true)}
                            handleOpenConfirmClearAllDialog={handleUnfixAllChats}
                            handleChatClick={handleChatClick}
                            fixChatOnTop={fixOrUnpinChat}
                            handleStartShareChat={handleStartShareChat}
                            handleInputChange={handleInputChange}
                            handlEditChat={handlEditChat}
                            handleShowDeleteFixedModal={handleShowDeleteFixedModal}
                            isLoadingNextPage={isFetchingNextRecentPage}
                            isLoading={isLoadingRecentChats}
                            isError={isErrorRecentChats}
                            hasNextPage={hasNextRecentPage ?? false}
                            onLoadMore={fetchNextRecentPage}
                            activeChat={activeChat}
                            isSelectionMode={isRecentSelectionMode}
                            selectedChats={selectedRecentChats}
                            onToggleSelectionMode={handleToggleRecentSelectionMode}
                            onToggleSelectChat={handleToggleSelectRecentChat}
                            onSelectAllChats={handleSelectAllRecentChats}
                            onDeleteSelectedChats={handleDeleteSelectedRecentChats}
                            handleNewChat={handleNewChat}
                            handleDeleteChat={deleteChat}
                            handleArchiveChat={handleArchiveChat}
                        />
                    </If>
                </Box>
            </If>

            <If test={showEmptyState}>
                <Box
                    className='history__fixados-recentes'
                    data-testid='fixed-recent-container'>
                    <Box className='archive__accordion-empty'>
                        <Box className='archive__title-accordion'>
                            <h6>Chats</h6>
                        </Box>
                        <Box
                            className='history__nenhum-arquivo'
                            data-testid='no-results-message'>
                            <Box className='history__nenhum-arquivo-icon'>
                                <span className='icon-message' />
                            </Box>
                            <p className='history__nenhum-arquivo-title'>Nenhum chat ativo</p>
                            <p className='history__nenhum-arquivo-subtitle'>Inicie uma nova conversa para começar</p>
                        </Box>
                    </Box>
                </Box>
            </If>

            <DeleteAllChatsFixedModal
                open={openModalDeleteAllFixed}
                onClose={() => setOpenModalDeleteAllFixed(false)}
                onCancel={() => setOpenModalDeleteAllFixed(false)}
                onConfirm={handleClearPinnedConversations}
            />

            <DeleteAllChatsRecentModal
                open={openModalDeleteAllRecent}
                onClose={() => setOpenModalDeleteAllRecent(false)}
                onCancel={() => setOpenModalDeleteAllRecent(false)}
                onConfirm={handleClearRecentsConversations}
            />

            <DeleteChatsSelectedModal
                open={openModalDeleteSelected}
                selectedCount={selectedCount}
                onClose={() => setOpenModalDeleteSelected(false)}
                onCancel={() => setOpenModalDeleteSelected(false)}
                onConfirm={handleConfirmDeleteSelected}
            />
        </Box>
    )
}

export default HistoryContent
