import {
    Box,
    IconButton,
    Menu,
    MenuItem,
    Typography,
    Tooltip,
    Paper,
    Accordion,
    AccordionSummary,
    AccordionDetails
} from '@mui/material'
import React, { useRef, useEffect, useState } from 'react'
import If from 'src/components/operator/if'
import PromptActionsMenu from 'src/components/sidebar/prompts/prompt-actions-menu/PromptActionsMenu'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { usePromptContext } from 'src/context/PromptContext'
import { CheckboxUnio } from 'src/design-system'
import { usePromptsLibraryFunctions } from 'src/hooks/usePromptLibraryFunctions'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IPrompt } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'

import './PromptsAccordion.scss'

interface IPromptsAccordionProps {
    profile?: IUserInfo
    prompts: IPrompt[]
    title: string
    isLoading: boolean
    currentTab: 'meus' | 'publicos'
    onPromptSelect?: (prompt: IPrompt) => void
    hasNextPage?: boolean
    isFetchingNextPage?: boolean
    onLoadMore: () => void
    isSelectionMode: boolean
    selectedPrompts: string[]
    onToggleSelectionMode: () => void
    onToggleSelectPrompt: (promptId: string) => void
    onSelectAllPrompts: () => void
    onDeleteSelectedPrompts: () => void
    onNewConversationWithPrompt?: (promptContent: string) => void
    isSearchActive?: boolean
}

const PromptsAccordion: React.FC<IPromptsAccordionProps> = ({
    profile,
    prompts = [],
    title,
    onPromptSelect,
    isLoading,
    hasNextPage,
    isFetchingNextPage,
    onLoadMore,
    currentTab,
    isSelectionMode,
    selectedPrompts,
    onToggleSelectionMode,
    onToggleSelectPrompt,
    onSelectAllPrompts,
    onDeleteSelectedPrompts,
    onNewConversationWithPrompt,
    isSearchActive = false
}) => {
    const sentinelRef = useRef<HTMLDivElement>(null)
    const isFetchingRef = useRef(false)
    const [anchorEl, setAnchorEl] = useState<HTMLElement | null>(null)
    const [menuAnchorEl, setMenuAnchorEl] = useState<null | HTMLElement>(null)
    const [menuPrompt, setMenuPrompt] = useState<IPrompt | null>(null)
    const { setPromptContent } = usePromptContext()

    const { toggleFavorite, isFavoriting } = usePromptsLibraryFunctions('')

    useEffect(() => {
        isFetchingRef.current = isFetchingNextPage ?? false
    }, [isFetchingNextPage])

    useEffect(() => {
        const sentinel = sentinelRef.current
        if (!sentinel) return

        const observer = new IntersectionObserver(
            entries => {
                if (entries[0].isIntersecting && hasNextPage && !isFetchingRef.current) {
                    onLoadMore()
                }
            },
            {
                threshold: 0.1
            }
        )

        observer.observe(sentinel)

        return () => {
            observer.disconnect()
        }
    }, [hasNextPage, onLoadMore])

    const handleClick = (event: React.MouseEvent<HTMLElement>) => {
        event.stopPropagation()
        setAnchorEl(event.currentTarget)
    }

    const handleClose = () => {
        setAnchorEl(null)
    }

    const hasNoPrompts = !isLoading && prompts.length === 0 && !isFetchingNextPage
    const allPromptsSelected = prompts.length > 0 && prompts.every(prompt => selectedPrompts.includes(prompt.id))
    const somePromptsSelected = selectedPrompts.length > 0 && selectedPrompts.length < prompts.length

    const isMyPromptsTab = currentTab === 'meus'
    const canShowSelection = isMyPromptsTab && prompts.length > 0

    const canDelete = isMyPromptsTab

    const getDisplayTitle = () => {
        if (isSelectionMode) {
            if (selectedPrompts.length === 0) {
                return formatMessage('label.selecionarPrompts')
            }
            return `${selectedPrompts.length} selecionado${selectedPrompts.length > 1 ? 's' : ''}`
        }
        return title
    }

    const handlePromptMenu = (event: React.MouseEvent<HTMLElement>, prompt: IPrompt) => {
        event.stopPropagation()
        setMenuAnchorEl(event.currentTarget)
        setMenuPrompt(prompt)
    }

    const handleClosePromptMenu = () => {
        setMenuAnchorEl(null)
        setMenuPrompt(null)
    }

    const handleUnfavoriteClick = (event: React.MouseEvent, prompt: IPrompt) => {
        event.stopPropagation()
        toggleFavorite(prompt.id, prompt.isFavorito)
    }

    const renderSelectionModeActions = () => {
        return (
            <>
                {canDelete && (
                    <Tooltip title={`${formatMessage('label.excluirSelecionados')} (${selectedPrompts.length})`}>
                        <IconButton
                            size='small'
                            onClick={onDeleteSelectedPrompts}
                            style={{
                                cursor: selectedPrompts.length > 0 ? 'pointer' : 'not-allowed',
                                opacity: selectedPrompts.length > 0 ? 1 : 0.5,
                                padding: '4px'
                            }}>
                            <span
                                className='icon-trash'
                                style={{ fontSize: '15px' }}
                            />
                        </IconButton>
                    </Tooltip>
                )}
            </>
        )
    }

    return (
        <Box className='prompts-accordion'>
            <Paper>
                <Accordion expanded={true}>
                    <Box
                        className={`prompts-accordion__title-accordion ${
                            isSelectionMode ? 'selection-mode-active' : ''
                        }`}>
                        <AccordionSummary
                            className='prompts-accordion__accordion-summary'
                            expandIcon={null}
                            aria-controls='panel-content'
                            id='panel-header'>
                            <Typography className='prompts-accordion__titulo prompts-accordion__titulo--expanded'>
                                {getDisplayTitle()}
                            </Typography>

                            {!isSelectionMode && canShowSelection && (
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
                            <Tooltip title={allPromptsSelected ? 'Desmarcar todos' : 'Selecionar todos'}>
                                <CheckboxUnio
                                    checked={allPromptsSelected}
                                    indeterminate={somePromptsSelected}
                                    onChange={onSelectAllPrompts}
                                    size='small'
                                    className='prompts-accordion__selection-checkbox prompts-accordion__select-all-checkbox'
                                    onClick={e => e.stopPropagation()}
                                />
                            </Tooltip>
                        )}

                        {isSelectionMode && (
                            <Box className='prompts-accordion__selection-mode-actions'>
                                {renderSelectionModeActions()}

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
                                className='prompts-accordion__menu'
                                anchorEl={anchorEl}
                                open={Boolean(anchorEl)}
                                onClose={handleClose}>
                                <If test={canShowSelection}>
                                    <MenuItem
                                        onClick={e => {
                                            e.stopPropagation()
                                            onToggleSelectionMode()
                                            handleClose()
                                        }}>
                                        <Box className='prompts-accordion__container-texto'>
                                            <span className='icon-check' />
                                            <Typography className='prompts-accordion__texto'>
                                                {formatMessage('label.selecionarPrompts')}
                                            </Typography>
                                        </Box>
                                    </MenuItem>
                                </If>
                            </Menu>
                        )}
                    </Box>

                    <AccordionDetails className='prompts-accordion__accordion-details'>
                        <Box className='prompts-accordion__list'>
                            <Box className='prompts-accordion__content'>
                                <If test={isLoading && prompts.length === 0}>
                                    <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
                                        <SimpleLoading />
                                    </Box>
                                </If>

                                <If test={hasNoPrompts}>
                                    {isSearchActive ? (
                                        <Box className='prompts-accordion__no-prompts'>
                                            <Box className='prompts-accordion__no-prompts-icon'>
                                                <span className='icon-search' />
                                            </Box>
                                            <p className='prompts-accordion__no-prompts-title'>
                                                Nenhum prompt encontrado
                                            </p>
                                            <Box className='prompts-accordion__no-prompts-subtitle'>
                                                Tente ajustar os termos da sua busca.
                                            </Box>
                                        </Box>
                                    ) : (
                                        <Box className='prompts-accordion__no-prompts'>
                                            <Box className='prompts-accordion__no-prompts-icon'>
                                                <span className='icon-ia-agent-library' />
                                            </Box>
                                            <p className='prompts-accordion__no-prompts-title'>
                                                Nenhum prompt encontrado
                                            </p>
                                            <p className='prompts-accordion__no-prompts-subtitle'>
                                                {formatMessage('label.bibliotecaPrompts.vazio')}
                                            </p>
                                        </Box>
                                    )}
                                </If>

                                {prompts.map(prompt => (
                                    <Box
                                        key={`prompt-item-${prompt.id}`}
                                        className='prompts-accordion__item-content'
                                        onClick={() => {
                                            if (isSelectionMode) {
                                                onToggleSelectPrompt(prompt.id)
                                            } else {
                                                onPromptSelect?.(prompt)
                                            }
                                        }}
                                        style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                                        <If test={isSelectionMode}>
                                            <CheckboxUnio
                                                className='prompts-accordion__checkbox'
                                                checked={selectedPrompts.includes(prompt.id)}
                                                onChange={() => onToggleSelectPrompt(prompt.id)}
                                                size='small'
                                                onClick={e => e.stopPropagation()}
                                                style={{ marginTop: '4px' }}
                                            />
                                        </If>

                                        <Box
                                            className='prompts-accordion__item-text'
                                            style={{ flex: 1 }}>
                                            <Box className='prompts-accordion__item-header'>
                                                <button
                                                    type='button'
                                                    className='prompts-accordion__item-text-btn'
                                                    tabIndex={0}
                                                    aria-label={`Selecionar prompt: ${prompt.title}`}
                                                    onClick={() => setPromptContent(prompt.content)}>
                                                    <Tooltip
                                                        placement='right-start'
                                                        title={prompt.title}
                                                        arrow
                                                        slotProps={{
                                                            popper: {
                                                                modifiers: [
                                                                    {
                                                                        name: 'offset',
                                                                        options: {
                                                                            offset: [0, 60]
                                                                        }
                                                                    }
                                                                ]
                                                            }
                                                        }}>
                                                        <Typography className='prompts-accordion__item-title'>
                                                            {prompt.title}
                                                        </Typography>
                                                    </Tooltip>

                                                    <Tooltip
                                                        placement='right-start'
                                                        title={prompt.description}
                                                        arrow
                                                        slotProps={{
                                                            popper: {
                                                                modifiers: [
                                                                    {
                                                                        name: 'offset',
                                                                        options: {
                                                                            offset: [0, 60]
                                                                        }
                                                                    }
                                                                ]
                                                            }
                                                        }}>
                                                        <p className='prompts-accordion__item-description'>
                                                            {prompt.description}
                                                        </p>
                                                    </Tooltip>
                                                </button>
                                                <If test={prompt.isFavorito}>
                                                    <IconButton
                                                        size='small'
                                                        onClick={e => handleUnfavoriteClick(e, prompt)}
                                                        disabled={isFavoriting}
                                                        className='prompts-accordion__favorite-star'>
                                                        <span className='icon-star-filled' />
                                                    </IconButton>
                                                </If>

                                                <If test={!isSelectionMode}>
                                                    <IconButton
                                                        size='small'
                                                        className='prompts-accordion__item-menu'
                                                        onClick={e => handlePromptMenu(e, prompt)}>
                                                        <span className='icon-more-vertical' />
                                                    </IconButton>
                                                </If>
                                            </Box>
                                        </Box>
                                    </Box>
                                ))}

                                {hasNextPage && (
                                    <Box
                                        ref={sentinelRef}
                                        sx={{ height: '1px' }}
                                    />
                                )}

                                <If test={isFetchingNextPage}>
                                    <SimpleLoading />
                                </If>
                            </Box>
                        </Box>
                    </AccordionDetails>
                </Accordion>
            </Paper>

            <PromptActionsMenu
                prompt={menuPrompt}
                anchorEl={menuAnchorEl}
                open={Boolean(menuAnchorEl)}
                onClose={handleClosePromptMenu}
                handleEditPrompt={() => {}}
                handleFavoritarPrompt={() => {}}
                handleVisualizarrPrompt={() => {}}
                setAnchorEl={setMenuAnchorEl}
                profile={profile}
                onNewConversationWithPrompt={onNewConversationWithPrompt}
                onCloseDrawer={() => menuPrompt && onPromptSelect?.(menuPrompt)}
            />
        </Box>
    )
}

export default PromptsAccordion
