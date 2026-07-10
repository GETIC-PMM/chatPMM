import {
    Accordion,
    AccordionDetails,
    AccordionSummary,
    Box,
    List,
    ListItemButton,
    Tooltip,
    Typography,
    Menu,
    MenuItem,
    Divider,
    IconButton,
    Paper
} from '@mui/material'
import moment from 'moment-timezone'
import { useState, useEffect, useRef } from 'react'
import { useParams } from 'react-router-dom'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { CheckboxUnio } from 'src/design-system'
import { useArchiveFunctions } from 'src/hooks/useArchiveFunctions'
import { formatMessage } from 'src/locales/intlHelper'

import { getChatTitle } from '../history/components/history-content/components/history-accordion/HistoryAccordion'
import { IChat } from '../../../infrastructure/utils/types'
import { IUserInfo } from '../../../hooks/useUserInfo'
import ArchiveActionsMenu from '../../archive-actions-menu/ArchiveActionsMenu'
import CounterAccordeon from '../../counter-accordeon/CounterAccordeon'
import If from '../../operator/if'

interface ArchiveAccordionProps {
    profile: IUserInfo
    title: string
    chats: IChat[]
    isLoading: boolean
    isError?: boolean
    onChatClick: (chat: IChat) => void
    totalArchivedChats: number
    setChatAtivo?: (chat: IChat) => void
    isSelectionMode: boolean
    selectedChats: string[]
    onToggleSelectionMode: () => void
    onToggleSelectChat: (chatId: string) => void
    onSelectAllChats: () => void
    onDeleteSelectedChats: () => void
    onUnArchiveSelectedChats: () => void
    hasNextPage?: boolean
    onLoadMore?: () => void
    isLoadingNextPage?: boolean
    handleNewChat: (newChat?: boolean) => void
    activeChat: IChat | null
    onUnArchiveChat?: (chat: IChat) => void
}

const ArchiveAccordion: React.FC<ArchiveAccordionProps> = ({
    profile,
    title,
    chats,
    isLoading,
    isError,
    onChatClick,
    totalArchivedChats,
    isSelectionMode,
    selectedChats,
    onToggleSelectionMode,
    onToggleSelectChat,
    onSelectAllChats,
    onDeleteSelectedChats,
    onUnArchiveSelectedChats,
    hasNextPage = false,
    onLoadMore,
    isLoadingNextPage,
    handleNewChat,
    activeChat,
    onUnArchiveChat
}) => {
    const [anchorEl, setAnchorEl] = useState<HTMLElement | null>(null)
    const loaderRef = useRef<HTMLDivElement | null>(null)
    const { chat_id } = useParams()

    const { deleteChat, unarchiveAllArchives } = useArchiveFunctions('', activeChat, handleNewChat)

    const formatDateString = (dateString: Date | undefined) => {
        if (dateString) {
            const date = moment.utc(dateString, 'YYYY-MM-DD HH:mm:ss').tz('America/Sao_Paulo')
            return date.format('DD/MM/YYYY - HH[h]mm')
        }
    }

    const onHandleUnArchive = (chat: IChat) => {
        onUnArchiveChat?.(chat)
    }

    const onHandleDelete = (chat: IChat) => deleteChat(chat)

    useEffect(() => {
        if (isLoading || !onLoadMore || !hasNextPage) return

        const observer = new IntersectionObserver(
            entries => {
                const target = entries[0]
                if (target.isIntersecting && !isLoadingNextPage) {
                    onLoadMore()
                }
            },
            { threshold: 0.1, rootMargin: '100px' }
        )

        const currentLoader = loaderRef.current
        if (currentLoader) observer.observe(currentLoader)

        return () => {
            if (currentLoader) observer.unobserve(currentLoader)
            observer.disconnect()
        }
    }, [hasNextPage, isLoading, isLoadingNextPage, onLoadMore])

    const handleClick = (event: React.MouseEvent<HTMLElement>) => {
        event.stopPropagation()
        setAnchorEl(event.currentTarget)
    }

    const handleClose = () => setAnchorEl(null)

    const chatCounter = isLoading ? 0 : totalArchivedChats
    const allChatsSelected = chats.length > 0 && chats.every(chat => selectedChats.includes(chat.id))
    const someChatsSelected = selectedChats.length > 0 && selectedChats.length < chats.length

    const getDisplayTitle = () => {
        if (isSelectionMode) {
            if (selectedChats.length === 0) return formatMessage('label.selecionarChats')
            return `${selectedChats.length} selecionado${selectedChats.length > 1 ? 's' : ''}`
        }
        return title
    }

    return (
        <Paper>
            <Accordion expanded={true}>
                <Box className={`archive__title-accordion ${isSelectionMode ? 'selection-mode-active' : ''}`}>
                    <AccordionSummary
                        className='archive__accordion-summary'
                        expandIcon={null}
                        aria-controls='panel-content'
                        id='panel-header'>
                        <If test={isSelectionMode}>
                            <Tooltip title={allChatsSelected ? 'Desmarcar todos' : 'Selecionar todos'}>
                                <CheckboxUnio
                                    checked={allChatsSelected}
                                    indeterminate={someChatsSelected}
                                    onChange={onSelectAllChats}
                                    size='small'
                                    className='archive__select-all-checkbox'
                                    onClick={e => e.stopPropagation()}
                                />
                            </Tooltip>
                        </If>

                        <Typography className='archive__titulo archive__titulo--expanded'>
                            {getDisplayTitle()}
                        </Typography>

                        {!isSelectionMode && (
                            <CounterAccordeon
                                chatCounter={chatCounter}
                                totalChats={totalArchivedChats}
                            />
                        )}

                        {!isSelectionMode && (
                            <IconButton
                                onClick={handleClick}
                                style={{ cursor: 'pointer', padding: '4px' }}>
                                <span
                                    className='icon-more-vertical'
                                    style={{ fontSize: '15px' }}
                                />
                            </IconButton>
                        )}
                    </AccordionSummary>

                    {isSelectionMode && (
                        <Box className='archive__selection-mode-actions'>
                            <Tooltip title={selectedChats.length > 0 ? 'Desarquivar selecionados' : ''}>
                                <span>
                                    {' '}
                                    <IconButton
                                        size='small'
                                        onClick={onUnArchiveSelectedChats}
                                        disabled={selectedChats.length === 0}
                                        style={{ padding: '4px' }}>
                                        <span
                                            className='icon-archive'
                                            style={{ fontSize: '14px' }}
                                        />
                                    </IconButton>
                                </span>
                            </Tooltip>

                            <Tooltip title={selectedChats.length > 0 ? formatMessage('label.excluirSelecionados') : ''}>
                                <span>
                                    <IconButton
                                        size='small'
                                        onClick={onDeleteSelectedChats}
                                        disabled={selectedChats.length === 0}
                                        style={{
                                            cursor: selectedChats.length > 0 ? 'pointer' : 'not-allowed',
                                            opacity: selectedChats.length > 0 ? 1 : 0.5,
                                            padding: '4px'
                                        }}>
                                        <span
                                            className='icon-trash'
                                            style={{ fontSize: '15px' }}
                                        />
                                    </IconButton>
                                </span>
                            </Tooltip>

                            <Tooltip title={formatMessage('label.cancelarSelecao')}>
                                <IconButton
                                    size='small'
                                    onClick={() => {
                                        onToggleSelectionMode()
                                        handleClose()
                                    }}
                                    style={{ cursor: 'pointer', padding: '4px' }}>
                                    <span
                                        className='icon-x'
                                        style={{ fontSize: '15px' }}
                                    />
                                </IconButton>
                            </Tooltip>
                        </Box>
                    )}

                    {!isSelectionMode && (
                        <Menu
                            anchorEl={anchorEl}
                            open={Boolean(anchorEl)}
                            onClose={handleClose}>
                            <If test={profile?.perfilDev}>
                                <MenuItem
                                    onClick={e => {
                                        e.stopPropagation()
                                        onToggleSelectionMode()
                                        handleClose()
                                    }}>
                                    <Box className='archive__container-texto'>
                                        <span className='icon-check' />
                                        <Typography className='archive__texto'>
                                            {formatMessage('label.selecionarChats')}
                                        </Typography>
                                    </Box>
                                </MenuItem>
                                <Divider variant='middle' />
                            </If>
                            <MenuItem
                                onClick={e => {
                                    e.stopPropagation()
                                    unarchiveAllArchives()
                                    handleClose()
                                }}>
                                <Box className='archive__container-texto'>
                                    <span className='icon-archive' />
                                    <Typography className='archive__texto'>
                                        {formatMessage('label.desarquivarChats')}
                                    </Typography>
                                </Box>
                            </MenuItem>
                        </Menu>
                    )}
                </Box>

                <AccordionDetails>
                    <List sx={{ pt: '0', padding: '0' }}>
                        {isLoading && chats.length === 0 && (
                            <>
                                <SimpleLoading />
                                <div className='info-text'>Carregando chats...</div>
                            </>
                        )}

                        {isError && <div className='info-text'>Ocorreu um erro ao carregar chats</div>}

                        {!isError &&
                            chats.map((item: IChat) => (
                                <ListItemButton
                                    className='archive__chat-item'
                                    key={item.id}
                                    selected={chat_id === item.id}>
                                    <Box className='archive__chat-list-name'>
                                        <Box
                                            onClick={() =>
                                                isSelectionMode ? onToggleSelectChat(item.id) : onChatClick(item)
                                            }>
                                            <If test={isSelectionMode}>
                                                <CheckboxUnio
                                                    checked={selectedChats.includes(item.id)}
                                                    onChange={() => onToggleSelectChat(item.id)}
                                                    size='small'
                                                    onClick={e => e.stopPropagation()}
                                                />
                                            </If>
                                            <Tooltip
                                                title={getChatTitle(item)}
                                                placement='right-start'>
                                                <Box className='archive__chat-info'>
                                                    <p className='archive__title'>{getChatTitle(item)}</p>
                                                    <p className='archive__datehours'>
                                                        {formatDateString(item.data_atualizacao_conteudo)}
                                                    </p>
                                                </Box>
                                            </Tooltip>
                                        </Box>

                                        <If test={!isSelectionMode}>
                                            <Box className='archive__icones archive__icones--hover-only'>
                                                <ArchiveActionsMenu
                                                    chat={item}
                                                    handleDeleteChat={() => onHandleDelete(item)}
                                                    onUnArchive={() => onHandleUnArchive(item)}
                                                />
                                            </Box>
                                        </If>
                                    </Box>
                                </ListItemButton>
                            ))}

                        {hasNextPage && (
                            <Box
                                ref={loaderRef}
                                sx={{ height: '30px', display: 'flex', justifyContent: 'center', marginY: '10px' }}>
                                {isLoadingNextPage && <SimpleLoading />}
                            </Box>
                        )}
                    </List>
                </AccordionDetails>
            </Accordion>
        </Paper>
    )
}

export default ArchiveAccordion
