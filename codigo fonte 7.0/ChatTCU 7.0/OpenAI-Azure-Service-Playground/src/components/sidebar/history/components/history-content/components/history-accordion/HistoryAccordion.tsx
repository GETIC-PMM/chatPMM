import {
    Accordion,
    AccordionDetails,
    Box,
    Divider,
    List,
    ListItemButton,
    Menu,
    MenuItem,
    Paper,
    Tooltip,
    Typography,
    IconButton
} from '@mui/material'
import moment from 'moment-timezone'
import React from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import AccordionSumary from 'src/components/accordion-sumary/AccordionSumary'
import ChatActionsMenu from 'src/components/chat-actions-menu/ChatActionsMenu'
import If from 'src/components/operator/if'
import { CheckboxUnio } from 'src/design-system'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IChat } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'

import '../../../../History.scss'

interface IHistoryAccordionProps {
    profile: IUserInfo
    chats: IChat[]
    isFixeds?: boolean
    expanded: boolean
    onChange: () => void
    summaryClassName: string
    summaryTitle: string
    summaryClassNameTitle: string
    counter: number
    summaryAriaControls: string
    summaryId: string
    handleChatClick: (chat: IChat) => void
    fixChatOnTop: (chat: IChat) => void
    handleStartShareChat: (chat: IChat) => void
    handleInputChange: (chatId: string, newTitle: string) => void
    handlEditChat: (chat: IChat) => Promise<void>
    activeChat: IChat | null
    handleClick: (event: any) => void
    anchorEl: any
    handleClose: () => void
    handleOpenConfirmClearAllDialog: () => void
    handleShowDeleteFixedModal: () => void
    handleShowModal?: () => void
    isLoadingNextPage: boolean
    hasNextPage: boolean
    onLoadMore: () => void
    isSelectionMode: boolean
    selectedChats: string[]
    onToggleSelectionMode: () => void
    onToggleSelectChat: (chatId: string) => void
    onSelectAllChats: () => void
    onDeleteSelectedChats: () => void
    isLoading?: boolean
    isError?: boolean
    handleDeleteChat: (chat: IChat) => Promise<void>
    handleArchiveChat: (chat: IChat) => void
}

export const getChatTitle = (chat: IChat): string => {
    const titulo = chat.titulo ?? 'Sem título'

    if (chat.id_agente === 'voto') {
        return 'Voto: processo ' + titulo
    } else if (chat.id_agente === 'gabi') {
        return 'Gabi: ' + titulo
    } else if (chat.id_agente === 'acordao') {
        return 'Acórdão Rel.: processo ' + titulo
    } else if (chat.id_agente === 'embargo_declaracao') {
        return 'Embargo Dec.: processo ' + titulo
    } else if (chat.id_agente === 'ac') {
        return 'AC.: processo ' + titulo
    } else if (chat.id_agente === 'tce') {
        return 'TCE.: processo ' + titulo
    } else if (chat.id_agente === 'cc') {
        return 'CC.: processo ' + titulo
    } else {
        return titulo
    }
}

const TOOLTIP_SLOT_PROPS = {
    popper: {
        modifiers: [
            {
                name: 'offset' as const,
                options: {
                    offset: [0, 80]
                }
            }
        ]
    }
}

const HistoryAccordion: React.FC<IHistoryAccordionProps> = ({
    profile,
    chats,
    isFixeds = false,
    expanded,
    onChange,
    summaryClassName,
    summaryTitle,
    summaryClassNameTitle,
    counter,
    summaryAriaControls,
    summaryId,
    handleChatClick,
    fixChatOnTop,
    handleStartShareChat,
    handleInputChange,
    handlEditChat,
    activeChat,
    handleClick,
    anchorEl,
    handleClose,
    handleOpenConfirmClearAllDialog,
    handleShowDeleteFixedModal,
    handleShowModal,
    isLoadingNextPage,
    hasNextPage,
    onLoadMore,
    isSelectionMode,
    selectedChats,
    onToggleSelectionMode,
    onToggleSelectChat,
    onSelectAllChats,
    onDeleteSelectedChats,
    isLoading,
    isError,
    handleDeleteChat,
    handleArchiveChat
}) => {
    // CORREÇÃO 🟡: usar ref em vez de document.querySelector com ID global.
    // Com dois acordeons na tela (fixados + recentes), o querySelector pegava
    // apenas o primeiro elemento encontrado no DOM, quebrando o infinite scroll
    // do segundo acordeon silenciosamente.
    const sentinelRef = React.useRef<HTMLDivElement | null>(null)

    const formatDateString = (dateString: Date | undefined) => {
        if (dateString) {
            const date = moment.utc(dateString, 'YYYY-MM-DD HH:mm:ss').tz('America/Sao_Paulo')
            return date.format('DD/MM/YYYY - HH[h]mm')
        }
    }

    React.useEffect(() => {
        if (isLoadingNextPage) return

        // CORREÇÃO 🟡: referência direta via ref, sem querySelector global.
        const loadingElement = sentinelRef.current
        if (!loadingElement) return

        const observer = new IntersectionObserver(
            entries => {
                entries.forEach(entry => {
                    if (entry.isIntersecting && hasNextPage && !isLoadingNextPage) {
                        onLoadMore()
                    }
                })
            },
            { threshold: 0.1 }
        )

        observer.observe(loadingElement)
        return () => observer.disconnect()
    }, [hasNextPage, isLoadingNextPage, onLoadMore])
    // CORREÇÃO 🟡: removido `isFixeds` das dependências — era usado apenas para
    // montar o seletor de ID, o que não é mais necessário com a abordagem de ref.

    const handleMenuClose = (event?: {}, reason?: 'backdropClick' | 'escapeKeyDown') => {
        if (isSelectionMode && selectedChats.length > 0 && reason === 'backdropClick') {
            return
        }
        handleClose()
    }

    const allChatsSelected = chats.length > 0 && chats.every(chat => selectedChats.includes(chat.id))
    const someChatsSelected = selectedChats.length > 0 && selectedChats.length < chats.length

    const getDisplayTitle = () => {
        if (isSelectionMode) {
            if (selectedChats.length === 0) {
                return formatMessage('label.selecionarChats')
            }
            return `${selectedChats.length} selecionado${selectedChats.length > 1 ? 's' : ''}`
        }
        return summaryTitle
    }

    return (
        <Paper>
            <Accordion
                expanded={expanded}
                onChange={() => onChange()}>
                <Box className={`history__title-accordion ${isSelectionMode ? 'selection-mode-active' : ''}`}>
                    <AccordionSumary
                        className='history__accordion-summary'
                        expanded={expanded}
                        counter={counter}
                        summaryClassName={summaryClassName}
                        summaryClassNameTitle={summaryClassNameTitle}
                        summaryAriaControls={summaryAriaControls}
                        handleClick={handleClick}
                        summaryId={summaryId}
                        summaryTitle={getDisplayTitle()}
                        hideMenuIcon={isSelectionMode}
                        hideCounter={isSelectionMode}
                    />

                    {isSelectionMode && (
                        <Tooltip title={allChatsSelected ? 'Desmarcar todos' : 'Selecionar todos'}>
                            <CheckboxUnio
                                checked={allChatsSelected}
                                indeterminate={someChatsSelected}
                                onChange={onSelectAllChats}
                                size='small'
                                className='history__selection-checkbox history__select-all-checkbox'
                                onClick={e => e.stopPropagation()}
                            />
                        </Tooltip>
                    )}

                    <Box>
                        <If test={isSelectionMode}>
                            <Box className='history__selection-mode-actions'>
                                {selectedChats.length === 0 && (
                                    <Box className='history__tab-counter history__selection-counter'>{counter}</Box>
                                )}

                                <Tooltip title={`Excluir selecionados (${selectedChats.length})`}>
                                    <IconButton
                                        size='small'
                                        onClick={onDeleteSelectedChats}
                                        disabled={selectedChats.length === 0}
                                        data-testid='delete-selected-icon-button'
                                        className='history__selection-icon-btn'>
                                        <span className='icon-trash history__selection-icon' />
                                    </IconButton>
                                </Tooltip>

                                <Tooltip title={formatMessage('label.cancelarSelecao')}>
                                    <IconButton
                                        size='small'
                                        onClick={() => {
                                            onToggleSelectionMode()
                                            handleClose()
                                        }}
                                        data-testid='cancel-selection-icon-button'
                                        className='history__selection-icon-btn'>
                                        <span className='icon-x history__selection-icon' />
                                    </IconButton>
                                </Tooltip>
                            </Box>
                        </If>

                        <If test={!isSelectionMode}>
                            <If test={isFixeds}>
                                <Menu
                                    anchorEl={anchorEl}
                                    open={Boolean(anchorEl)}
                                    onClose={handleMenuClose}>
                                    <If test={profile?.perfilDev}>
                                        <MenuItem>
                                            <Box
                                                className='history__container-texto'
                                                data-testid='select-multiple-button'
                                                onClick={() => {
                                                    onToggleSelectionMode()
                                                    handleClose()
                                                }}>
                                                <span className='icon-check' />
                                                <Typography className='history__texto'>
                                                    {formatMessage('label.selecionarChats')}
                                                </Typography>
                                            </Box>
                                        </MenuItem>
                                        <Divider variant='middle' />
                                    </If>

                                    <MenuItem onClick={handleMenuClose}>
                                        <Box
                                            className='history__container-texto'
                                            data-testid='clear-all-button'
                                            color='secondary'
                                            onClick={handleOpenConfirmClearAllDialog}>
                                            <span className='icon-pin-off' />
                                            <Typography className='history__texto'>
                                                Desfavoritar todos os chats
                                            </Typography>
                                        </Box>
                                    </MenuItem>
                                    <Divider variant='middle' />
                                    <MenuItem onClick={handleMenuClose}>
                                        <Box
                                            className='history__container-texto'
                                            data-testid='clear-pinned-button'
                                            color='secondary'
                                            onClick={handleShowDeleteFixedModal}>
                                            <span className='icon-trash' />
                                            <Typography className='history__texto'>
                                                Excluir todos os favoritos
                                            </Typography>
                                        </Box>
                                    </MenuItem>
                                </Menu>
                            </If>
                            <If test={!isFixeds}>
                                <Menu
                                    keepMounted
                                    anchorEl={anchorEl}
                                    open={Boolean(anchorEl)}
                                    onClose={handleMenuClose}>
                                    <If test={profile?.perfilDev}>
                                        <MenuItem>
                                            <Box
                                                className='history__container-texto'
                                                data-testid='select-multiple-button'
                                                onClick={() => {
                                                    onToggleSelectionMode()
                                                    handleClose()
                                                }}>
                                                <span className='icon-check' />
                                                <Typography className='history__texto'>
                                                    {formatMessage('label.selecionarChats')}
                                                </Typography>
                                            </Box>
                                        </MenuItem>
                                        <Divider variant='middle' />
                                    </If>

                                    <MenuItem onClick={handleMenuClose}>
                                        <Box
                                            className='history__container-texto'
                                            data-testid='clear-all-button'
                                            color='secondary'
                                            onClick={handleShowModal}>
                                            <span className='icon-trash' />
                                            <Typography className='history__texto'>
                                                {formatMessage('label.excluirChats')}
                                            </Typography>
                                        </Box>
                                    </MenuItem>
                                </Menu>
                            </If>
                        </If>
                    </Box>
                </Box>
                <AccordionDetails className='history__accordion-scroll'>
                    <List className='history__list'>
                        {isLoading && (
                            <div
                                style={{ paddingTop: '16px' }}
                                className='info-text'>
                                Carregando chats...
                            </div>
                        )}
                        {isError && <div className='info-text'>Ocorreu um erro ao carregar chats</div>}
                        {!isLoading &&
                            !isError &&
                            chats.map(chat => (
                                <ListItemButton
                                    key={`list-item-button-${chat.id}`}
                                    selected={activeChat?.id === chat.id}>
                                    <Box className='history__chat-list-name'>
                                        <Box
                                            onClick={() => {
                                                if (isSelectionMode) {
                                                    onToggleSelectChat(chat.id)
                                                } else {
                                                    handleChatClick(chat)
                                                }
                                            }}
                                            className='history__chat-item-content'>
                                            <If test={isSelectionMode}>
                                                <CheckboxUnio
                                                    className='history__checkbox'
                                                    checked={selectedChats.includes(chat.id)}
                                                    onChange={() => onToggleSelectChat(chat.id)}
                                                    size='small'
                                                    onClick={e => e.stopPropagation()}
                                                />
                                            </If>
                                            {/* CORREÇÃO 🟢: usando TOOLTIP_SLOT_PROPS em vez de
                                                objeto inline — preserva a eficácia do React.memo */}
                                            <Tooltip
                                                placement='right-start'
                                                title={getChatTitle(chat)}
                                                arrow
                                                slotProps={TOOLTIP_SLOT_PROPS}>
                                                <Box className='history__chat-info'>
                                                    <p className='history__title'>{getChatTitle(chat)}</p>
                                                    <Box>
                                                        <p className='history__datehours'>
                                                            {formatDateString(chat.data_atualizacao_conteudo)}
                                                        </p>
                                                    </Box>
                                                </Box>
                                            </Tooltip>
                                        </Box>

                                        <If test={!isSelectionMode}>
                                            <Box className='history__icones history__icones--hover-only'>
                                                <ChatActionsMenu
                                                    profile={profile}
                                                    chat={chat}
                                                    handleFixOnTop={fixChatOnTop}
                                                    handleArchiveChat={handleArchiveChat}
                                                    handleStartShareChat={handleStartShareChat}
                                                    handleInputChange={handleInputChange}
                                                    handleEditChat={handlEditChat}
                                                    handleDeleteChat={handleDeleteChat}
                                                    isPinned={isFixeds}
                                                />
                                            </Box>
                                        </If>
                                    </Box>
                                </ListItemButton>
                            ))}

                        {/* CORREÇÃO 🟡: sentinela via ref — sem ID global no DOM,
                            cada acordeon observa seu próprio elemento de forma isolada. */}
                        {hasNextPage && !isLoadingNextPage && (
                            <Box
                                ref={sentinelRef}
                                className='history__sentinel'
                            />
                        )}

                        {isLoadingNextPage && <SimpleLoading />}

                        {isLoading && <SimpleLoading />}
                    </List>
                </AccordionDetails>
            </Accordion>
        </Paper>
    )
}

export default React.memo(HistoryAccordion)
