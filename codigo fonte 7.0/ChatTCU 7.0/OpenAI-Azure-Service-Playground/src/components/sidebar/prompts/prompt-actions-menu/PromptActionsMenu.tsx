import React, { useState } from 'react'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import EditPromptModal from 'src/components/sidebar/prompts/edit-prompt-modal/EditPromptModal'
import VisualizarPromptModal from 'src/components/sidebar/prompts/visualizar-prompt-modal/VisualizarPromptModal'
import { usePromptsLibraryFunctions } from 'src/hooks/usePromptLibraryFunctions'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IPrompt } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, DialogContentText, Divider, Menu, MenuItem, Typography } from '@mui/material'

import './PromptActionsMenu.scss'

interface PromptActionMenuProps {
    prompt: IPrompt | null
    anchorEl: HTMLElement | null
    setAnchorEl: (element: HTMLElement | null) => void
    open: boolean
    onClose: () => void
    handleEditPrompt: (prompt: IPrompt) => void
    handleFavoritarPrompt: (prompt: IPrompt) => void
    handleVisualizarrPrompt: (prompt: IPrompt) => void
    handleClonePrompt?: (prompt: IPrompt) => void
    profile?: IUserInfo
    onNewConversationWithPrompt?: (promptContent: string) => void
    onCloseDrawer?: () => void
}

const PromptActionsMenu: React.FC<PromptActionMenuProps> = ({
    prompt,
    anchorEl,
    setAnchorEl,
    open,
    onClose,
    profile,
    onCloseDrawer
}) => {
    const [searchText] = useState<string>('')
    const [isOpenModalDeletePrompt, setIsOpenModalDeletePrompt] = useState<boolean>(false)
    const {
        openModalEditPrompt,
        setOpenModalEditPrompt,
        openModalVisualizarPrompt,
        setOpenModalVisualizarPrompt,
        handleOpenEditModal,
        handleOpenVisualizartModal,
        editPrompt,
        deletePrompt,
        toggleFavorite,
        isFavoriting
    } = usePromptsLibraryFunctions(searchText)

    const handleToggleFavorite = (prompt: IPrompt) => {
        if (prompt) {
            toggleFavorite(prompt.id, prompt.isFavorito)
            setAnchorEl(null)
        }
    }

    const handleDeleteAndCloseModal = () => {
        if (prompt) {
            deletePrompt(prompt.id)
            setIsOpenModalDeletePrompt(false)
        }
    }
    const openModalDeletePrompt = () => {
        setIsOpenModalDeletePrompt(true)
        setAnchorEl(null)
    }

    if (!prompt || !profile) {
        return null
    }

    const isAuthor = prompt.authorId?.toLowerCase() === profile?.login.split('@')[0].toLowerCase()

    return (
        <>
            <Box className='prompt-actions'>
                <DialogGeneric
                    open={isOpenModalDeletePrompt}
                    onClose={() => setIsOpenModalDeletePrompt(false)}
                    onCancel={() => setIsOpenModalDeletePrompt(false)}
                    onConfirm={handleDeleteAndCloseModal}
                    titulo={formatMessage('label.excluirPrompt')}
                    conteudoAsReactNode={
                        <DialogContentText
                            id='alert-dialog-description'
                            className='delete-modal__box--text'>
                            <p className='dialog__conteudo'>
                                {formatMessage('label.excluirPromptConfirm')} <b>&apos;{prompt?.description}&apos;</b>?
                            </p>
                            <p className='dialog__conteudo'>{formatMessage('label.aposExclusaoPrompt')}</p>
                        </DialogContentText>
                    }
                    confirmText={formatMessage('label.confirmar')}
                    cancelText={formatMessage('label.cancelar')}
                />
                <Menu
                    className='prompt-actions__menu'
                    id={`menu-${prompt}`}
                    anchorEl={anchorEl}
                    keepMounted
                    open={open}
                    onClose={onClose}>
                    <Box>
                        <MenuItem
                            onClick={() => handleToggleFavorite(prompt)}
                            data-testid={`favorite-button-${prompt.id}`}
                            className='prompt-actions__icone-share-chat'
                            disabled={isFavoriting}>
                            <Box className='prompt-actions__limpar-conversa'>
                                <span className={prompt.isFavorito ? 'icon-star-filled' : 'icon-star'} />
                                <Typography className='prompt-actions__texto'>
                                    {prompt.isFavorito
                                        ? formatMessage('label.desfavoritar')
                                        : formatMessage('label.favoritarPrompt')}
                                </Typography>
                            </Box>
                        </MenuItem>
                        <Divider variant='middle' />
                    </Box>

                    <Box>
                        <MenuItem
                            onClick={() => {
                                handleOpenVisualizartModal()
                                setAnchorEl(null)
                            }}
                            data-testid={`move-button-${prompt}`}
                            className='prompt-actions__icone-share-chat'>
                            <Box className='prompt-actions__limpar-conversa'>
                                <span className='icon-eye' />
                                <Typography className='prompt-actions__texto'>
                                    {formatMessage('label.visualizarPrompt')}
                                </Typography>
                            </Box>
                        </MenuItem>
                        <Divider
                            variant='middle'
                            className={`prompt-actions__divider ${!isAuthor ? 'prompt-actions__divider--hidden' : ''}`}
                        />
                    </Box>
                    <Box />
                    {isAuthor && (
                        <Box>
                            <MenuItem
                                onClick={() => {
                                    handleOpenEditModal()
                                    setAnchorEl(null)
                                }}
                                data-testid={`edit-button--${prompt}`}
                                className='prompt-actions__icone-share-chat'>
                                <Box className='prompt-actions__limpar-conversa'>
                                    <span className='icon-edit' />
                                    <Typography className='prompt-actions__texto'>
                                        {formatMessage('label.editar')}
                                    </Typography>
                                </Box>
                            </MenuItem>
                            <Divider variant='middle' />
                            <MenuItem
                                onClick={() => openModalDeletePrompt()}
                                data-testid={`file-delete-button-${prompt.id}`}
                                className='file-actions__icone-deletar'>
                                <Box className='file-actions__limpar-conversa'>
                                    <span
                                        className='icon-trash'
                                        aria-hidden='true'
                                    />
                                    <Typography className='file-actions__texto'>
                                        {formatMessage('label.excluir')}
                                    </Typography>
                                </Box>
                            </MenuItem>
                        </Box>
                    )}
                </Menu>
            </Box>
            <EditPromptModal
                open={openModalEditPrompt}
                onClose={() => setOpenModalEditPrompt(false)}
                onEdit={editPrompt}
                prompt={
                    prompt
                        ? {
                              id: prompt.id,
                              title: prompt.title,
                              description: prompt.description,
                              content: prompt.content,
                              isPublic: prompt.isPublic,
                              category: prompt.category,
                              tags: prompt.tags
                          }
                        : null
                }
            />
            <VisualizarPromptModal
                open={openModalVisualizarPrompt}
                onClose={() => setOpenModalVisualizarPrompt(false)}
                prompt={prompt}
                profile={profile}
                onCloseDrawer={onCloseDrawer}
            />
            <DialogGeneric
                open={isOpenModalDeletePrompt}
                onClose={() => setIsOpenModalDeletePrompt(false)}
                onCancel={() => setIsOpenModalDeletePrompt(false)}
                onConfirm={handleDeleteAndCloseModal}
                titulo={formatMessage('label.excluirPrompt')}
                conteudoAsReactNode={
                    <DialogContentText
                        id='alert-dialog-description'
                        className='delete-modal__box--text'>
                        <p className='dialog__conteudo'>
                            {formatMessage('label.excluirPromptConfirm')} <b>&apos;{prompt?.title}&apos;</b>?
                        </p>
                        <p className='dialog__conteudo'>{formatMessage('label.aposExclusaoPrompt')}</p>
                    </DialogContentText>
                }
                confirmText={formatMessage('label.confirmar')}
                cancelText={formatMessage('label.cancelar')}
            />
        </>
    )
}

export default PromptActionsMenu
