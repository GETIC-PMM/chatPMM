import {
    Box,
    // DialogContent,
    // DialogContentText,
    TextField
} from '@mui/material'
import React, { useState, useEffect } from 'react'

import { IFolder } from '../../shared/interfaces/Folder'
import DialogGeneric from '../dialog-generic/DialogGeneric'

import './EditFolderModal.scss'

interface EditFileModalProps {
    openModalEditFolder: boolean
    folder: IFolder | null
    handleOpenModal: (openModal: boolean) => void
    handleEditFolder: (folder: IFolder) => Promise<boolean>
}

const MAX_TITLE_LENGTH = 40

const EditFolderModal: React.FC<EditFileModalProps> = ({
    openModalEditFolder,
    folder,
    handleEditFolder,
    handleOpenModal
}) => {
    const [isInputChange, setIsInputChange] = useState(false)
    const [editedTitle, setEditedTitle] = useState<string>('')
    const [initialTitle, setInitialTitle] = useState<string>('')
    const [errorMessage, setErrorMessage] = useState<string>('')

    const handleClose = () => {
        handleOpenModal(false)
    }

    const handleEditTitle = async (folder: IFolder) => {
        const retorno = await handleEditFolder(folder)
        if (retorno) {
            setEditedTitle(folder.nome)
            setInitialTitle(folder.nome)
        } else {
            folder.nome = initialTitle
            setEditedTitle(initialTitle)
        }
        handleClose()
    }

    const isTitleValid = (title: string) => {
        const trimmedTitle = title.trim()
        return trimmedTitle !== ''
    }

    const isTitleTrimmedValid = (title: string) => {
        const trimmedTitle = title.trim()
        return trimmedTitle === title
    }

    const isTitleLengthValid = (title: string) => {
        return title.length <= MAX_TITLE_LENGTH
    }

    const isButtonDisabled = () => {
        return (
            !isInputChange ||
            !isTitleValid(editedTitle ?? '') ||
            !isTitleLengthValid(editedTitle ?? '') ||
            !isTitleTrimmedValid(editedTitle ?? '') ||
            editedTitle === (folder ? folder.nome : '')
        )
    }

    const handleTitleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const newTitle = e.target.value
        setEditedTitle(newTitle)

        if (newTitle.length === MAX_TITLE_LENGTH) {
            setErrorMessage(`Máximo permitido de ${MAX_TITLE_LENGTH} caracteres.`)
        } else {
            setErrorMessage('')
        }

        setIsInputChange(newTitle !== (folder ? folder.nome : ''))
    }

    useEffect(() => {
        if (openModalEditFolder && folder) {
            setEditedTitle(folder.nome ?? '')
            setInitialTitle(folder.nome ?? '')
        }
    }, [openModalEditFolder, folder])

    if (!folder) {
        return null
    }

    return (
        <DialogGeneric
            open={openModalEditFolder}
            onClose={handleClose}
            titulo={'Renomear Pasta'}
            subtitulo={'Digite o novo nome da pasta'}
            conteudoAsReactNode={
                <Box className='edit-modal__textfield'>
                    <TextField
                        fullWidth
                        value={editedTitle}
                        onChange={handleTitleChange}
                        onBlur={() => setEditedTitle(editedTitle ?? '')}
                        helperText={errorMessage}
                        error={!!errorMessage}
                        inputProps={{
                            maxLength: MAX_TITLE_LENGTH
                        }}
                        sx={{
                            '& .MuiFormHelperText-root': {
                                color: errorMessage ? '#E63737 !important' : 'inherit',
                                margin: '8px 0'
                            },
                            '& .MuiOutlinedInput-root': {
                                '&.Mui-error .MuiOutlinedInput-notchedOutline': {
                                    borderColor: '#E63737'
                                }
                            }
                        }}
                    />
                </Box>
            }
            onCancel={handleClose}
            isDisabled={isButtonDisabled()}
            onConfirm={async () => {
                if (
                    isTitleValid(editedTitle ?? '') &&
                    isTitleTrimmedValid(editedTitle ?? '') &&
                    isTitleLengthValid(editedTitle ?? '')
                ) {
                    folder.nome = editedTitle
                    await handleEditTitle(folder)
                }
            }}
            cancelText='Cancelar'
            confirmText='Confirmar'
        />
    )
}

export default EditFolderModal
