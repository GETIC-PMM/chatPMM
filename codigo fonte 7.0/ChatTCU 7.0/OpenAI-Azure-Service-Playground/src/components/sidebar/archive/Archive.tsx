import { useCallback, useContext, useMemo, useState } from 'react'
import { formatMessage } from 'src/locales/intlHelper'

import { Box } from '@mui/material'

import { IChat } from '../../../infrastructure/utils/types'
import { Environment, EnvironmentContext } from '../../../context/AppContext'
import { useArchiveFunctions } from '../../../hooks/useArchiveFunctions'
import { IUserInfo } from '../../../hooks/useUserInfo'
import { filterArchiveChats } from 'src/utils/FilterUtils'
import DialogGeneric from '../../dialog-generic/DialogGeneric'
import FilterField from '../../filter-field/FilterField'
import ArchiveAccordion from './ArchiveAccordion'

import './Archive.scss'

interface IArchive {
    profile: IUserInfo
    isShow: boolean
    isMobile: boolean
    onChatClick: (chat: IChat | null) => void
    onUnArchiveChat: (chat: IChat) => void
    handleNewChat: (newChat?: boolean) => void
    activeChat: IChat | null
}

const Archive: React.FC<IArchive> = ({ profile, onChatClick, handleNewChat, activeChat, onUnArchiveChat }) => {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams

    const [searchText, setSearchText] = useState<string>('')
    const [isSelectionMode, setIsSelectionMode] = useState(false)
    const [selectedChats, setSelectedChats] = useState<string[]>([])
    const [openModalDeleteSelected, setOpenModalDeleteSelected] = useState(false)
    const [openModalUnArchiveSelected, setOpenModalUnArchiveSelected] = useState(false)

    const {
        archiveChats,
        isLoadingNextPage,
        isLoading,
        isError,
        deleteMultipleChats,
        totalArchivedChats,
        unarchiveMultipleChats,
        hasNextArchivePage,
        fetchNextArchivePage
    } = useArchiveFunctions(searchText, activeChat, handleNewChat)

    const hasTotalChats = useMemo(() => {
        if (isLoading || isLoadingNextPage || searchText !== '' || isSelectionMode) {
            return true
        }
        return totalArchivedChats > 0
    }, [isLoading, isLoadingNextPage, totalArchivedChats, searchText, isSelectionMode])

    const showNoResultsState = useMemo(() => {
        return !isLoading && totalArchivedChats === 0
    }, [isLoading, totalArchivedChats])

    const showLoadingState = useMemo(() => {
        return (
            (isLoading && totalArchivedChats === 0) ||
            (!isLoading && totalArchivedChats > 0) ||
            (searchText !== '' && totalArchivedChats > 0)
        )
    }, [isLoading, totalArchivedChats, searchText])

    const filteredArchiveChats = useMemo(() => {
        return filterArchiveChats(archiveChats, searchText)
    }, [archiveChats, searchText])

    const handleToggleSelectionMode = () => {
        setIsSelectionMode(prev => !prev)
        setSelectedChats([])
    }

    const handleToggleSelectChat = (chatId: string) => {
        setSelectedChats(prev => (prev.includes(chatId) ? prev.filter(id => id !== chatId) : [...prev, chatId]))
    }

    const handleSelectAllChats = useCallback(() => {
        const allChatIds = filteredArchiveChats.map(chat => chat.id)
        if (selectedChats.length === allChatIds.length) {
            setSelectedChats([])
        } else {
            setSelectedChats(allChatIds)
        }
    }, [filteredArchiveChats, selectedChats.length])

    const handleDeleteSelectedChats = useCallback(() => {
        if (selectedChats.length === 0) return
        setOpenModalDeleteSelected(true)
    }, [selectedChats.length])

    const handleUnArchiveSelectedChats = useCallback(() => {
        if (selectedChats.length === 0) return
        setOpenModalUnArchiveSelected(true)
    }, [selectedChats.length])

    const handleConfirmDelete = useCallback(async () => {
        if (selectedChats.length === 0) return

        setSelectedChats([])
        setIsSelectionMode(false)
        setOpenModalDeleteSelected(false)

        try {
            await deleteMultipleChats(selectedChats)
        } catch (error) {
            console.error('Erro ao excluir chats selecionados:', error)
        }
    }, [selectedChats, deleteMultipleChats])

    const handleConfirmUnArchive = useCallback(async () => {
        if (selectedChats.length === 0) return

        setSelectedChats([])
        setIsSelectionMode(false)
        setOpenModalUnArchiveSelected(false)

        try {
            await unarchiveMultipleChats(selectedChats)
        } catch (error) {
            console.error('Erro ao desarquivar os chats selecionados:', error)
        }
    }, [selectedChats, unarchiveMultipleChats])

    const deleteDialogContent = useMemo(
        () => (
            <>
                {selectedChats.length === 1
                    ? 'Ao excluir este chat, caso haja compartilhamento, o link será revogado.'
                    : 'Ao excluir os chats, caso haja compartilhamento, os links serão revogados.'}
            </>
        ),
        [selectedChats.length]
    )

    const unarchiveDialogContent = useMemo(
        () => (
            <>
                {selectedChats.length === 1
                    ? 'O chat sairá de arquivados e voltará para chats.'
                    : 'Os chats sairão de arquivados e voltarão para chats.'}
                <br />
            </>
        ),
        [selectedChats.length]
    )

    return (
        <Box className='archive'>
            <Box
                className={`archive__container ${inTeams ? 'archive__container__teams' : ''}`}
                data-testid='archive-content'>
                <Box className='archive__main'>
                    {hasTotalChats && (
                        <>
                            <Box>
                                <FilterField
                                    query={searchText}
                                    title=''
                                    onFilterChange={setSearchText}
                                    placeholder={formatMessage('label.filtrarArquivados')}
                                    icon_position='end'
                                />
                            </Box>

                            {showNoResultsState && (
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
                            )}

                            {showLoadingState && (
                                <ArchiveAccordion
                                    title={formatMessage('label.chatsArquivados')}
                                    chats={archiveChats}
                                    isLoading={isLoading}
                                    isLoadingNextPage={isLoadingNextPage}
                                    isError={isError}
                                    totalArchivedChats={totalArchivedChats}
                                    onChatClick={onChatClick}
                                    profile={profile}
                                    isSelectionMode={isSelectionMode}
                                    selectedChats={selectedChats}
                                    onToggleSelectionMode={handleToggleSelectionMode}
                                    onToggleSelectChat={handleToggleSelectChat}
                                    onSelectAllChats={handleSelectAllChats}
                                    onDeleteSelectedChats={handleDeleteSelectedChats}
                                    onUnArchiveSelectedChats={handleUnArchiveSelectedChats}
                                    hasNextPage={hasNextArchivePage}
                                    onLoadMore={fetchNextArchivePage}
                                    handleNewChat={handleNewChat}
                                    activeChat={activeChat}
                                    onUnArchiveChat={onUnArchiveChat}
                                />
                            )}
                        </>
                    )}

                    {!hasTotalChats && totalArchivedChats === 0 && (
                        <Box className='archive__accordion-empty'>
                            <Box className='archive__title-accordion'>
                                <h6>Arquivados</h6>
                            </Box>
                            <Box className='archive__nenhum-arquivo'>
                                <Box className='archive__nenhum-arquivo-icon'>
                                    <span className='icon-archive' />
                                </Box>
                                <p className='archive__nenhum-arquivo-title'>Nenhum chat arquivado</p>
                                <Box className='archive__nenhum-arquivo-subtitle'>Arquive um chat para vê-lo aqui</Box>
                            </Box>
                        </Box>
                    )}
                </Box>
            </Box>

            <DialogGeneric
                open={openModalDeleteSelected}
                onClose={() => setOpenModalDeleteSelected(false)}
                titulo={selectedChats.length === 1 ? 'Excluir chat selecionado' : 'Excluir chats selecionados'}
                conteudoAsReactNode={deleteDialogContent}
                icone='icon-trash'
                onCancel={() => setOpenModalDeleteSelected(false)}
                onConfirm={handleConfirmDelete}
                cancelText='Cancelar'
                confirmText='Confirmar'
            />

            <DialogGeneric
                open={openModalUnArchiveSelected}
                onClose={() => setOpenModalUnArchiveSelected(false)}
                titulo={selectedChats.length === 1 ? 'Desarquivar chat' : 'Desarquivar chats'}
                conteudoAsReactNode={unarchiveDialogContent}
                icone='icon-archive'
                onCancel={() => setOpenModalUnArchiveSelected(false)}
                onConfirm={handleConfirmUnArchive}
                cancelText='Cancelar'
                confirmText='Confirmar'
            />
        </Box>
    )
}

export default Archive
