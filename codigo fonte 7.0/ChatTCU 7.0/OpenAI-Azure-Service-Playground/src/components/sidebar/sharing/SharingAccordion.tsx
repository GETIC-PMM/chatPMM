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
import React, { useEffect, useRef } from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { CheckboxUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'

import { getChatTitle } from '../history/components/history-content/components/history-accordion/HistoryAccordion'
import { ISharedChat } from '../../../infrastructure/utils/types'
import { IUserInfo } from '../../../hooks/useUserInfo'
import AccordionSumary from '../../accordion-sumary/AccordionSumary'
import If from '../../operator/if'
import SharedActionsMenu, { SharedActionMenuType } from '../../share-actions-menu/SharedActionsMenu'

interface SharingAccordionProps {
    title: string
    chats: ISharedChat[]
    isLoading: boolean
    isError: boolean
    profile?: IUserInfo
    summaryClassName: string
    summaryClassNameTitle: string
    counter: number
    summaryAriaControls: string
    summaryId: string
    onClickDeleteAll: () => void
    onDeleteItem: (item: ISharedChat) => void
    onChatClick: (sharedChat: ISharedChat) => void
    handleClick: (event: any) => void
    anchorEl: any
    handleClose: () => void
    isSelectionMode: boolean
    selectedChats: string[]
    onToggleSelectionMode: () => void
    onToggleSelectChat: (chatId: string) => void
    onSelectAllChats: () => void
    onDeleteSelectedChats: () => void
    onCopySelectedLinks: () => void
    hasNextPage?: boolean
    onLoadMore?: () => void
    isFetchingNextPage?: boolean
    selectedChatId?: string | null
}

const SharingAccordion: React.FC<SharingAccordionProps> = ({
    title,
    chats,
    isLoading,
    isError,
    profile,
    summaryClassName,
    summaryClassNameTitle,
    counter,
    summaryAriaControls,
    summaryId,
    onClickDeleteAll,
    onDeleteItem,
    onChatClick,
    handleClick,
    anchorEl,
    handleClose,
    isSelectionMode,
    selectedChats,
    onToggleSelectionMode,
    onToggleSelectChat,
    onSelectAllChats,
    onDeleteSelectedChats,
    onCopySelectedLinks,
    hasNextPage = false,
    onLoadMore,
    isFetchingNextPage = false,
    selectedChatId
}) => {
    //const { share_id } = useParams()
    const sentinelRef = useRef<HTMLDivElement>(null)

    const formatDateString = (dateString: Date | undefined) => {
        if (dateString) {
            const date = moment.utc(dateString, 'YYYY-MM-DD HH:mm:ss').tz('America/Sao_Paulo')
            return date.format('DD/MM/YYYY - HH[h]mm')
        }
    }

    // Intersection Observer para detectar quando o usuário chega ao final da lista
    useEffect(() => {
        if (!hasNextPage || !onLoadMore) return

        const observer = new IntersectionObserver(
            entries => {
                const [entry] = entries
                if (entry.isIntersecting && !isFetchingNextPage) {
                    onLoadMore()
                }
            },
            {
                threshold: 0.1,
                rootMargin: '100px'
            }
        )

        const currentSentinel = sentinelRef.current
        if (currentSentinel) {
            observer.observe(currentSentinel)
        }

        return () => {
            if (currentSentinel) {
                observer.unobserve(currentSentinel)
            }
        }
    }, [hasNextPage, onLoadMore, isFetchingNextPage])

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
        return title
    }

    return (
        <Paper>
            <Accordion expanded={true}>
                <Box className={`sharing__title-accordion ${isSelectionMode ? 'selection-mode-active' : ''}`}>
                    <AccordionSumary
                        className='sharing__accordion-summary'
                        expanded={true}
                        counter={counter}
                        summaryClassName={summaryClassName}
                        summaryClassNameTitle={summaryClassNameTitle}
                        summaryAriaControls={summaryAriaControls}
                        handleClick={handleClick}
                        summaryId={summaryId}
                        summaryTitle={getDisplayTitle()}
                        hideMenuIcon={isSelectionMode}
                        hideCounter={isSelectionMode}
                        showChevron={false}
                    />

                    {isSelectionMode && (
                        <Tooltip title={allChatsSelected ? 'Desmarcar todos' : 'Selecionar todos'}>
                            <CheckboxUnio
                                checked={allChatsSelected}
                                indeterminate={someChatsSelected}
                                onChange={onSelectAllChats}
                                size='small'
                                className='sharing__selection-checkbox sharing__select-all-checkbox'
                                onClick={e => e.stopPropagation()}
                            />
                        </Tooltip>
                    )}

                    <Box>
                        <If test={isSelectionMode}>
                            <Box className='sharing__selection-mode-actions'>
                                {selectedChats.length === 0 && (
                                    <Box className='sharing__tab-counter sharing__selection-counter'>{counter}</Box>
                                )}

                                <Tooltip title={`Copiar selecionados (${selectedChats.length})`}>
                                    <IconButton
                                        size='small'
                                        onClick={onCopySelectedLinks}
                                        disabled={selectedChats.length === 0}
                                        data-testid='copy-selected-icon-button'
                                        className='sharing__selection-icon-btn'>
                                        <span className='icon-copy sharing__selection-icon' />
                                    </IconButton>
                                </Tooltip>

                                <Tooltip title={`Revogar selecionados (${selectedChats.length})`}>
                                    <IconButton
                                        size='small'
                                        onClick={onDeleteSelectedChats}
                                        disabled={selectedChats.length === 0}
                                        data-testid='revoke-selected-icon-button'
                                        className='sharing__selection-icon-btn'>
                                        <span className='icon-trash sharing__selection-icon' />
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
                                        className='sharing__selection-icon-btn'>
                                        <span className='icon-x sharing__selection-icon' />
                                    </IconButton>
                                </Tooltip>
                            </Box>
                        </If>

                        <If test={!isSelectionMode}>
                            <Menu
                                className='sharing__menu'
                                anchorEl={anchorEl}
                                open={Boolean(anchorEl)}
                                onClose={handleMenuClose}>
                                <If test={profile?.perfilDev}>
                                    <MenuItem>
                                        <Box
                                            className='sharing__container-texto'
                                            data-testid='select-multiple-button'
                                            onClick={() => {
                                                onToggleSelectionMode()
                                                handleClose()
                                            }}>
                                            <span className='icon-check' />
                                            <Typography className='sharing__texto'>
                                                {formatMessage('label.selecionarChats')}
                                            </Typography>
                                        </Box>
                                    </MenuItem>
                                    <Divider variant='middle' />
                                </If>

                                <MenuItem onClick={handleMenuClose}>
                                    <Box
                                        className='sharing__container-texto'
                                        data-testid='revoke-all-button'
                                        color='secondary'
                                        onClick={onClickDeleteAll}>
                                        <span className='icon-link' />
                                        <Typography className='sharing__texto'>
                                            {formatMessage('label.revogarLinks')}
                                        </Typography>
                                    </Box>
                                </MenuItem>
                            </Menu>
                        </If>
                    </Box>
                </Box>
                <AccordionDetails>
                    <List sx={{ pt: '0', padding: '0' }}>
                        {isLoading && (
                            <div
                                style={{ paddingTop: '16px' }}
                                className='info-text'>
                                Carregando chats...
                            </div>
                        )}
                        {isError && <div className='info-text'>Ocorreu um erro ao carregar chats</div>}
                        {!isLoading && !isError && (
                            <div>
                                {chats.length > 0 ? (
                                    chats.map((item: ISharedChat) => {
                                        const titulo = getChatTitle(item.chat)

                                        return (
                                            <ListItemButton
                                                className='sharing__chat-item'
                                                key={item.id}
                                                selected={selectedChatId === item.id}>
                                                <Box className='sharing__chat-list-name'>
                                                    <Box
                                                        onClick={() => {
                                                            if (isSelectionMode) {
                                                                onToggleSelectChat(item.id)
                                                            } else {
                                                                onChatClick(item)
                                                            }
                                                        }}
                                                        style={{
                                                            display: 'flex',
                                                            alignItems: 'center',
                                                            width: '100%'
                                                        }}>
                                                        <If test={isSelectionMode}>
                                                            <CheckboxUnio
                                                                className='sharing__checkbox'
                                                                checked={selectedChats.includes(item.id)}
                                                                onChange={() => onToggleSelectChat(item.id)}
                                                                size='small'
                                                                style={{ marginRight: '8px' }}
                                                                onClick={e => e.stopPropagation()}
                                                            />
                                                        </If>

                                                        <Tooltip
                                                            placement='right-start'
                                                            title={titulo}
                                                            arrow
                                                            slotProps={{
                                                                popper: {
                                                                    modifiers: [
                                                                        {
                                                                            name: 'offset',
                                                                            options: {
                                                                                offset: [0, 70]
                                                                            }
                                                                        }
                                                                    ]
                                                                }
                                                            }}>
                                                            <Box className='sharing__chat-info'>
                                                                <p className='sharing__title'>{titulo}</p>
                                                                <Box>
                                                                    <p className='sharing__datehours'>
                                                                        {formatDateString(item.data_compartilhamento)}
                                                                    </p>
                                                                </Box>
                                                            </Box>
                                                        </Tooltip>
                                                    </Box>

                                                    <If test={!isSelectionMode}>
                                                        <Box className='sharing__icones sharing__icones--hover-only'>
                                                            <SharedActionsMenu
                                                                type={SharedActionMenuType.SENT}
                                                                item={item}
                                                                onDeleteItem={onDeleteItem}
                                                            />
                                                        </Box>
                                                    </If>
                                                </Box>
                                            </ListItemButton>
                                        )
                                    })
                                ) : (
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
                            </div>
                        )}

                        {/* Sentinel para paginação automática */}
                        {chats.length > 0 && hasNextPage && (
                            <div
                                ref={sentinelRef}
                                style={{ height: '20px', width: '100%' }}
                            />
                        )}

                        {/* Indicador de carregamento */}
                        {isFetchingNextPage && <SimpleLoading />}

                        {isLoading && <SimpleLoading />}
                    </List>
                </AccordionDetails>
            </Accordion>
        </Paper>
    )
}

export default SharingAccordion
