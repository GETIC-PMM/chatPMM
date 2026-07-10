import React, { useState, useEffect } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import FilterField from 'src/components/filter-field/FilterField'
import If from 'src/components/operator/if'
import { usePromptUIContext } from 'src/context/PromptUIContext'
import { ButtonUnio } from 'src/design-system'
import { usePromptsLibraryFunctions } from 'src/hooks/usePromptLibraryFunctions'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IPrompt } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, Tabs, Tab, Divider } from '@mui/material'

import CreatePromptModal from '../create-prompt-modal/CreatePromptModal'
import PromptsAccordion from '../prompt-accordion/PromptsAccordion'

import './PromptContent.scss'

export interface IPromptsContentProps {
    profile: IUserInfo
    onPromptSelect?: (prompt: IPrompt) => void
    onNewConversationWithPrompt?: (promptContent: string) => void
}

const PromptsContent: React.FC<IPromptsContentProps> = ({ profile, onPromptSelect, onNewConversationWithPrompt }) => {
    const [searchText, setSearchText] = useState<string>('')
    const [currentTab, setCurrentTab] = useState<'meus' | 'publicos'>('meus')
    const location = useLocation()
    const navigate = useNavigate()

    const [isSelectionMode, setIsSelectionMode] = useState(false)
    const [selectedPrompts, setSelectedPrompts] = useState<string[]>([])
    const [openModalDeleteSelected, setOpenModalDeleteSelected] = useState(false)
    const [initialPromptText, setInitialPromptText] = useState<string>('')
    const { openCreatePromptModal, setOpenCreatePromptModal, promptModalText, setPromptLibraryDrawerOpen } =
        usePromptUIContext()

    const {
        isLoading,
        myPrompts,
        publicPrompts,
        myPromptsCount,
        publicPromptsCount,
        createPrompt,
        isCreatingPrompt,
        handleOpenCreateModal,
        fetchNextMyPromptsPage,
        hasNextMyPromptsPage,
        isFetchingNextMyPromptsPage,
        fetchNextPublicPromptsPage,
        hasNextPublicPromptsPage,
        isFetchingNextPublicPromptsPage,
        deletePrompt,
        deleteMultiplePrompts
    } = usePromptsLibraryFunctions(searchText)

    useEffect(() => {
        const sessionKey = `processed-create-prompt-${location.pathname}`
        const hasProcessed = sessionStorage.getItem(sessionKey) === 'true'

        if (openCreatePromptModal && !hasProcessed) {
            sessionStorage.setItem(sessionKey, 'true')
            setOpenCreatePromptModal(true)
            setInitialPromptText(promptModalText ?? '')
            navigate(location.pathname + location.search, { replace: true, state: {} })
        } else if (!openCreatePromptModal) {
            sessionStorage.removeItem(sessionKey)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [openCreatePromptModal])

    const handleTabChange = (event: React.SyntheticEvent, newValue: 'meus' | 'publicos') => {
        setCurrentTab(newValue)
        setSelectedPrompts([])
        setIsSelectionMode(false)
        setSearchText('')
    }

    const promptsForCurrentTab = currentTab === 'meus' ? myPrompts : publicPrompts

    const activeTabHasPrompts =
        (currentTab === 'meus' && myPromptsCount > 0) || (currentTab === 'publicos' && publicPromptsCount > 0)

    const onLoadMore = currentTab === 'meus' ? fetchNextMyPromptsPage : fetchNextPublicPromptsPage
    const hasNextPage = currentTab === 'meus' ? hasNextMyPromptsPage : hasNextPublicPromptsPage
    const isFetchingNextPage = currentTab === 'meus' ? isFetchingNextMyPromptsPage : isFetchingNextPublicPromptsPage

    const handleToggleSelectionMode = () => {
        setIsSelectionMode(!isSelectionMode)
        setSelectedPrompts([])
    }

    const handleToggleSelectPrompt = (promptId: string) => {
        setSelectedPrompts(prev => (prev.includes(promptId) ? prev.filter(id => id !== promptId) : [...prev, promptId]))
    }

    const handleSelectAllPrompts = () => {
        const allPromptIds = promptsForCurrentTab.map(prompt => prompt.id)
        if (selectedPrompts.length === allPromptIds.length) {
            setSelectedPrompts([])
        } else {
            setSelectedPrompts(allPromptIds)
        }
    }

    const handleDeleteSelectedPrompts = () => {
        if (selectedPrompts.length === 0) return
        setOpenModalDeleteSelected(true)
    }

    const handleConfirmDelete = () => {
        try {
            deleteMultiplePrompts(selectedPrompts)
            setSelectedPrompts([])
            setIsSelectionMode(false)
            setOpenModalDeleteSelected(false)
        } catch (error) {
            console.error('Erro ao excluir prompts selecionados:', error)
        }
    }

    const handleClose = () => {
        setOpenCreatePromptModal(false)
        setInitialPromptText('')
        setPromptLibraryDrawerOpen(false)
    }

    const isSearchActive = searchText.length > 0

    if (isLoading && !searchText) {
        return (
            <Box className='prompts-content'>
                <Box className='prompts-content__header'>
                    <Box>
                        <ButtonUnio
                            size='small'
                            variant='outlined'
                            disabled>
                            {formatMessage('label.novoPrompt')}
                        </ButtonUnio>
                    </Box>
                </Box>
                <Divider />
                <Box
                    className='prompts-content__main-content'
                    sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <p style={{ color: 'var(--cor-texto-secundario)' }}>Carregando prompts...</p>
                </Box>
            </Box>
        )
    }

    return (
        <Box
            className='prompts-content'
            data-testid='prompts-content'>
            <Box className='prompts-content__header'>
                <ButtonUnio
                    size='small'
                    data-testid='criar-prompt'
                    variant='outlined'
                    disableElevation
                    disabled={isCreatingPrompt}
                    onClick={handleOpenCreateModal}>
                    {formatMessage('label.novoPrompt')}
                </ButtonUnio>
            </Box>
            <Divider />

            <Box className='prompts-content__main-content'>
                <Box className='prompts-content__tabs'>
                    <Tabs
                        value={currentTab}
                        onChange={handleTabChange}
                        variant='fullWidth'
                        className='prompts-content__tabs-container'>
                        <Tab
                            value='meus'
                            label={
                                <span className='prompts-content__tab-label'>
                                    {formatMessage('label.meusPrompts')}{' '}
                                    <span className='prompts-content__tab-count'>{myPromptsCount}</span>
                                </span>
                            }
                        />
                        <Tab
                            value='publicos'
                            label={
                                <span className='prompts-content__tab-label'>
                                    {formatMessage('label.promptsPublicos')}{' '}
                                    <span className='prompts-content__tab-count'>{publicPromptsCount}</span>
                                </span>
                            }
                        />
                    </Tabs>
                </Box>

                <If test={activeTabHasPrompts || searchText !== ''}>
                    <Box className='prompts-content__search'>
                        <FilterField
                            data-testid='filter-field'
                            query={searchText}
                            title=''
                            onFilterChange={setSearchText}
                            placeholder={formatMessage('label.filtrarPrompts')}
                            icon_position='end'
                        />
                    </Box>
                </If>

                <PromptsAccordion
                    profile={profile}
                    prompts={promptsForCurrentTab}
                    title={formatMessage('label.prompts')}
                    onPromptSelect={onPromptSelect}
                    onPromptDelete={deletePrompt}
                    hasNextPage={hasNextPage}
                    isFetchingNextPage={isFetchingNextPage}
                    onLoadMore={onLoadMore}
                    isLoading={isLoading}
                    currentTab={currentTab}
                    isSelectionMode={isSelectionMode}
                    selectedPrompts={selectedPrompts}
                    onToggleSelectionMode={handleToggleSelectionMode}
                    onToggleSelectPrompt={handleToggleSelectPrompt}
                    onSelectAllPrompts={handleSelectAllPrompts}
                    onDeleteSelectedPrompts={handleDeleteSelectedPrompts}
                    onNewConversationWithPrompt={onNewConversationWithPrompt}
                    isSearchActive={isSearchActive}
                />
            </Box>

            <CreatePromptModal
                open={openCreatePromptModal}
                onClose={() => handleClose()}
                onSave={createPrompt}
                profile={profile}
                initialContent={initialPromptText}
            />

            <DialogGeneric
                open={openModalDeleteSelected}
                onClose={() => setOpenModalDeleteSelected(false)}
                titulo={selectedPrompts.length === 1 ? 'Excluir prompt selecionado' : 'Excluir prompts selecionados'}
                conteudoAsReactNode={
                    <>
                        <Box>
                            {selectedPrompts.length === 1
                                ? 'Tem certeza que deseja excluir o prompt selecionado?'
                                : 'Tem certeza que deseja excluir os ' +
                                  selectedPrompts.length +
                                  ' prompts selecionados?'}
                        </Box>
                        <Box className='dialog__conteudo'>Esta ação não pode ser desfeita.</Box>
                    </>
                }
                icone='icon-trash'
                onCancel={() => setOpenModalDeleteSelected(false)}
                onConfirm={handleConfirmDelete}
                cancelText='Cancelar'
                confirmText='Confirmar'
            />
        </Box>
    )
}

export default PromptsContent
