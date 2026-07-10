import moment from 'moment'
import { useCallback, useContext, useMemo, useState } from 'react'
import { LOCALES, messages } from 'src/locales'
import { formatMessage } from 'src/locales/intlHelper'

import { Box } from '@mui/material'

import { ISharedChat } from 'src/infrastructure/utils/types'
import { useAlert } from 'src/context/AlertContext'
import { Environment, EnvironmentContext } from 'src/context/AppContext'
import { useSharingFunctions } from 'src/hooks/useSharingFunctions'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { filterSharedChats } from 'src/utils/FilterUtils'
import DialogGeneric from '../../dialog-generic/DialogGeneric'
import FilterField from '../../filter-field/FilterField'
import SharingAccordion from './SharingAccordion'

import './Sharing.scss'

interface SharingProps {
    onSharedChatSelect: (sharedChat: ISharedChat) => void
    profile?: IUserInfo
    handleNewChat: (newChat?: boolean) => void
    share_id: string | null
}

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`
const Sharing: React.FC<SharingProps> = ({ onSharedChatSelect, profile, handleNewChat, share_id }) => {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams
    const [searchText, setSearchText] = useState<string>('')
    const [expanded, setExpanded] = useState<boolean>(true)
    const [anchorEl, setAnchorEl] = useState<HTMLElement | null>(null)

    const [openDeleteAllModal, setOpenDeleteAllModal] = useState(false)
    const [openDeleteSentModal, setOpenDeleteSentModal] = useState(false)
    const [openModalDeleteSelected, setOpenModalDeleteSelected] = useState(false)

    const [selectedChatIdToDelete, setSelectedChatIdToDelete] = useState<string | null>(null)
    const { handleAlert } = useAlert()

    const [isSelectionMode, setIsSelectionMode] = useState(false)
    const [selectedChats, setSelectedChats] = useState<string[]>([])
    const [selectedChatId, setSelectedChatId] = useState<string | null>(null)

    const {
        sharedChats,
        isLoading,
        isError,
        refetch,
        fetchNextPage,
        hasNextPage,
        isFetchingNextPage,
        handleDeleteAllChats,
        handleDeleteSingleChat,
        deleteMultipleChats
    } = useSharingFunctions(share_id, handleNewChat)

    const filteredSentChats = useMemo(() => {
        return filterSharedChats(sharedChats, searchText)
    }, [sharedChats, searchText])

    const hasTotalChats = useMemo(() => {
        if (isLoading || searchText !== '' || isSelectionMode) {
            return true
        }
        return filteredSentChats.length > 0
    }, [filteredSentChats.length, isLoading, searchText, isSelectionMode])

    const handleClick = (event: React.MouseEvent<HTMLElement>) => {
        event.stopPropagation()
        setAnchorEl(event.currentTarget)
    }

    const handleClose = () => {
        setAnchorEl(null)
    }

    const handleShowDeleteAllModal = () => {
        setOpenDeleteAllModal(true)
    }

    const handleHideDeleteAllModal = () => {
        setOpenDeleteAllModal(false)
    }

    const handleShowDeleteSentModal = (item: ISharedChat) => {
        setSelectedChatIdToDelete(item.id)
        setOpenDeleteSentModal(true)
    }

    const handleHideDeleteSentModal = () => {
        setSelectedChatIdToDelete(null)
        setOpenDeleteSentModal(false)
    }

    const handleClearAllSentConversations = useCallback(async () => {
        setOpenDeleteAllModal(false)
        await handleDeleteAllChats()
    }, [handleDeleteAllChats])

    const handleDeleteSentConfirm = useCallback(async () => {
        if (!selectedChatIdToDelete) return
        setOpenDeleteSentModal(false)
        setSelectedChatIdToDelete(null)
        await handleDeleteSingleChat(selectedChatIdToDelete)
    }, [selectedChatIdToDelete, handleDeleteSingleChat])

    const handleToggleSelectionMode = useCallback(() => {
        setIsSelectionMode(!isSelectionMode)
        setSelectedChats([])
    }, [isSelectionMode])

    const handleToggleSelectChat = (chatId: string) => {
        setSelectedChats(prev => (prev.includes(chatId) ? prev.filter(id => id !== chatId) : [...prev, chatId]))
    }

    const handleSelectAllChats = useCallback(() => {
        const allChatIds = filteredSentChats.map(chat => chat.id)
        if (selectedChats.length === allChatIds.length) {
            setSelectedChats([])
        } else {
            setSelectedChats(allChatIds)
        }
    }, [filteredSentChats, selectedChats.length])

    const handleDeleteSelectedChats = useCallback(() => {
        if (selectedChats.length === 0) return
        setOpenModalDeleteSelected(true)
    }, [selectedChats.length])

    const handleCopySelectedLinks = async () => {
        if (selectedChats.length === 0) return

        try {
            const selectedChatItems = filteredSentChats.filter(chat => selectedChats.includes(chat.id))
            const baseUrl = window.location.origin
            const links = selectedChatItems.map(chat => ({
                title: chat.chat.titulo ?? 'Chat sem título',
                link: `${baseUrl}/share/${chat.id}`,
                date: chat.data_compartilhamento
            }))

            let textToCopy = ''

            if (links.length === 1) {
                textToCopy = links[0].link
            } else {
                textToCopy = links
                    .map((item, index) => {
                        const date = moment(item.date).format('DD/MM/YYYY')
                        return `${index + 1}. ${item.title} (${date})\n   ${item.link}`
                    })
                    .join('\n\n')
            }

            await navigator.clipboard.writeText(textToCopy)

            const message =
                selectedChats.length === 1
                    ? `${getMessage('msg.linkCopiadoAreaTransferencia')}`
                    : `${selectedChats.length} links copiados para a área de transferência`

            handleAlert('success', message)
        } catch (error) {
            console.error('Erro ao copiar links:', error)
            handleAlert('error', `${getMessage('msg.linkErroCopiar')}`)
        }
    }

    const handleConfirmDeleteSelected = useCallback(async () => {
        setSelectedChats([])
        setIsSelectionMode(false)
        setOpenModalDeleteSelected(false)

        try {
            await deleteMultipleChats(selectedChats)
        } catch (error) {
            console.error(`${getMessage('msg.links.erro.revogar.selecionados')}`, error)
        }
    }, [selectedChats, deleteMultipleChats])

    const handleSharedChatSelect = (sharedChat: ISharedChat) => {
        setSelectedChatId(sharedChat.id)
        onSharedChatSelect(sharedChat)
    }

    return (
        <Box className='sharing'>
            <Box className={`sharing__container ${inTeams ? 'sharing__container__teams' : ''}`}>
                <Box className='sharing__main'>
                    {hasTotalChats && (
                        <>
                            <Box>
                                <FilterField
                                    query={searchText}
                                    title=''
                                    onFilterChange={setSearchText}
                                    placeholder={formatMessage('label.filtrarCompartilhados')}
                                    icon_position='end'
                                />
                            </Box>

                            <SharingAccordion
                                title={formatMessage('label.chatsCompartilhados')}
                                chats={filteredSentChats}
                                isLoading={isLoading}
                                isError={isError}
                                profile={profile}
                                expanded={expanded}
                                onChange={() => setExpanded(prev => !prev)}
                                summaryClassName='accordionSummary'
                                summaryClassNameTitle='sharing__titulo'
                                counter={sharedChats?.length ?? 0}
                                summaryAriaControls='panel-content'
                                summaryId='panel-header'
                                onClickDeleteAll={handleShowDeleteAllModal}
                                onDeleteItem={handleShowDeleteSentModal}
                                onRefresh={refetch}
                                hasNextPage={hasNextPage}
                                onLoadMore={fetchNextPage}
                                isFetchingNextPage={isFetchingNextPage}
                                onChatClick={handleSharedChatSelect}
                                handleClick={handleClick}
                                anchorEl={anchorEl}
                                handleClose={handleClose}
                                isSelectionMode={isSelectionMode}
                                selectedChats={selectedChats}
                                onToggleSelectionMode={handleToggleSelectionMode}
                                onToggleSelectChat={handleToggleSelectChat}
                                onSelectAllChats={handleSelectAllChats}
                                onDeleteSelectedChats={handleDeleteSelectedChats}
                                onCopySelectedLinks={handleCopySelectedLinks}
                                selectedChatId={selectedChatId}
                            />
                        </>
                    )}

                    {!isLoading && !isError && !hasTotalChats && filteredSentChats.length === 0 && (
                        <Box className='sharing__accordion-empty'>
                            <Box className='sharing__title-accordion'>
                                <h6>Compartilhados</h6>
                            </Box>
                            <Box className='sharing__nenhum-arquivo'>
                                <Box className='sharing__nenhum-arquivo-icon'>
                                    <span className='icon-share' />
                                </Box>
                                <p className='sharing__nenhum-arquivo-title'>Nenhum chat compartilhado</p>
                                <Box className='sharing__nenhum-arquivo-subtitle'>
                                    Quando compartilhar uma conversa, ela aparecerá aqui
                                </Box>
                            </Box>
                        </Box>
                    )}
                </Box>
            </Box>

            <DialogGeneric
                open={openDeleteAllModal}
                onClose={handleHideDeleteAllModal}
                titulo='Revogar todos os links compartilhados'
                conteudoAsReactNode='Os usuários que possuem os links perderão os acessos aos chats'
                icone='icon-link-2-off'
                onCancel={handleHideDeleteAllModal}
                onConfirm={handleClearAllSentConversations}
                cancelText='Cancelar'
                confirmText='Confirmar'
            />

            <DialogGeneric
                open={openDeleteSentModal}
                onClose={handleHideDeleteSentModal}
                titulo='Revogar link de compartilhamento'
                conteudoAsReactNode='Os usuários que possuem o link perderão o acesso ao chat.'
                icone='icon-link-2-off'
                onCancel={handleHideDeleteSentModal}
                onConfirm={handleDeleteSentConfirm}
                cancelText='Cancelar'
                confirmText='Confirmar'
            />

            <DialogGeneric
                open={openModalDeleteSelected}
                onClose={() => setOpenModalDeleteSelected(false)}
                titulo={selectedChats.length === 1 ? 'Revogar link selecionado' : 'Revogar links selecionados'}
                conteudoAsReactNode='Os usuários que possuem o link perderão o acesso ao chat.'
                icone='icon-link-2-off'
                onCancel={() => setOpenModalDeleteSelected(false)}
                onConfirm={handleConfirmDeleteSelected}
                cancelText='Cancelar'
                confirmText='Confirmar'
            />
        </Box>
    )
}

export default Sharing
