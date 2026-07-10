import React, { useState, useEffect } from 'react'
import removeMd from 'remove-markdown'
import { useAlert } from 'src/context/AlertContext'
import { usePromptContext } from 'src/context/PromptContext'
import { usePromptsLibraryFunctions } from 'src/hooks/usePromptLibraryFunctions'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IPrompt, IUpdatePromptData, IPromptData } from 'src/infrastructure/utils/types'

import { Box, Typography, TextField } from '@mui/material'

import DialogGeneric from '../../../dialog-generic/DialogGeneric'
import EditPromptModal from '../edit-prompt-modal/EditPromptModal'
import PromptActions from './prompt-actions/PromptActions'

import './VisualizarPromptModal.scss'

interface VisualizarPromptModalProps {
    open: boolean
    onClose: () => void
    onCloseDrawer?: () => void
    prompt: IPrompt | null
    profile?: IUserInfo
}

const VisualizarPromptModal: React.FC<VisualizarPromptModalProps> = ({
    open,
    onClose,
    onCloseDrawer,
    prompt,
    profile
}) => {
    const [searchText] = useState<string>('')
    const { editPrompt, toggleFavorite, createPromptFromClone } = usePromptsLibraryFunctions(searchText)
    const { setPromptContent } = usePromptContext()
    const { handleAlert } = useAlert()
    const [isSubmitting, setIsSubmitting] = useState(false)
    const [openEditModal, setOpenEditModal] = useState(false)
    const [localPrompt, setLocalPrompt] = useState<IPrompt | null>(prompt)
    const [isCloning, setIsCloning] = useState(false)

    useEffect(() => {
        if (open) {
            setLocalPrompt(prompt)
        }
    }, [prompt, open])

    const handleEdit = () => {
        setIsCloning(false)
        setOpenEditModal(true)
    }

    const handleClone = () => {
        setIsCloning(true)
        setOpenEditModal(true)
    }

    const handleOnEdit = async (data: IUpdatePromptData) => {
        editPrompt(data)
        setLocalPrompt(prev => (prev ? { ...prev, ...data } : null))
        setOpenEditModal(false)
    }

    const handleOnClone = async (data: IPromptData) => {
        createPromptFromClone(data)
        setOpenEditModal(false)
    }

    const handleToggleFavorite = (targetPrompt: IPrompt | null) => {
        if (targetPrompt) {
            toggleFavorite(targetPrompt.id, targetPrompt.isFavorito)
            setLocalPrompt({ ...targetPrompt, isFavorito: !targetPrompt.isFavorito })
        }
    }

    const handleCopy = () => {
        if (!localPrompt) return

        const textToCopy = removeMd(localPrompt.content)
        navigator.clipboard
            .writeText(textToCopy)
            .then(() => {
                handleAlert('info', 'Copiado para a área de transferência.')
            })
            .catch(error => {
                console.error('Failed to copy:', error)
                handleAlert('error', 'Erro ao copiar para a área de transferência.')
            })
    }

    const handleClose = () => {
        setIsSubmitting(false)
        onClose()
    }

    const handleCloseEditModal = () => {
        setOpenEditModal(false)
        setIsCloning(false)
    }

    const handleUsePrompt = () => {
        if (localPrompt?.content) {
            setPromptContent(localPrompt.content)
            handleClose()

            if (onCloseDrawer) {
                onCloseDrawer()
            }
        }
    }

    const modalContent = (
        <Box className='visualizar-prompt'>
            <Box className='visualizar-prompt__container'>
                <Typography className='visualizar-prompt__container-title'>Prompt</Typography>
                <Box>
                    <PromptActions
                        onEdit={handleEdit}
                        onClone={handleClone}
                        onFavoritar={() => {
                            handleToggleFavorite(localPrompt)
                        }}
                        onCopy={handleCopy}
                        prompt={localPrompt ?? ({} as IPrompt)}
                        profile={profile}
                    />
                </Box>
            </Box>
            <TextField
                multiline
                fullWidth
                disabled
                value={localPrompt?.content ?? ''}
                variant='outlined'
                maxRows={10}
                InputProps={{
                    readOnly: true,
                    sx: {
                        maxHeight: '500px',
                        overflowY: 'auto'
                    }
                }}
            />
        </Box>
    )

    return (
        <>
            <DialogGeneric
                open={open}
                onClose={handleClose}
                titulo={localPrompt?.title}
                subtitulo={
                    <Box className='visualizar-prompt__field'>
                        <Typography className='visualizar-prompt__field-description'>
                            {localPrompt?.description}
                        </Typography>
                        <Box className='visualizar-prompt__field-author'>
                            <span className='icon-user' />
                            {localPrompt?.author}
                            {localPrompt?.author && localPrompt?.createdAt ? ' - ' : ''}
                            {localPrompt?.createdAt ? new Date(localPrompt.createdAt).toLocaleDateString('pt-BR') : ''}
                        </Box>
                    </Box>
                }
                conteudoAsReactNode={modalContent}
                onConfirm={handleUsePrompt}
                confirmText='Usar prompt'
                isDisabled={isSubmitting}
                showCancelButton={false}
                showConfirmButton={true}
                showCustomButton={false}
            />
            <EditPromptModal
                open={openEditModal}
                onClose={handleCloseEditModal}
                prompt={
                    localPrompt
                        ? {
                              id: localPrompt.id,
                              title: localPrompt.title,
                              description: localPrompt.description,
                              content: localPrompt.content,
                              isPublic: localPrompt.isPublic,
                              category: localPrompt.category,
                              tags: localPrompt.tags
                          }
                        : null
                }
                onEdit={handleOnEdit}
                onClone={handleOnClone}
                isCloning={isCloning}
            />
        </>
    )
}

export default VisualizarPromptModal
