import React, { useState, useEffect } from 'react'

import { Box, TextField } from '@mui/material'

import { IFile } from '../../shared/interfaces/Folder'
import DialogGeneric from '../dialog-generic/DialogGeneric'

interface EditFileModalProps {
    openModalEditFile: boolean
    file: IFile | null
    handleOpenModal: (openModal: boolean) => void
    handleEditFile: (file: IFile) => Promise<boolean>
}

const EditFileModal: React.FC<EditFileModalProps> = ({ openModalEditFile, file, handleEditFile, handleOpenModal }) => {
    const [isInputChange, setIsInputChange] = useState(false)
    const [editedTitle, setEditedTitle] = useState<string>('')
    const [initialTitle, setInitialTitle] = useState<string>('')

    const handleClose = () => {
        handleOpenModal(false)
    }

    const handleEditTitle = async (file: IFile) => {
        const retorno = await handleEditFile(file)
        if (retorno) {
            setEditedTitle(file.nome)
            setInitialTitle(file.nome)
        } else {
            file.nome = initialTitle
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

    useEffect(() => {
        if (openModalEditFile && file) {
            setEditedTitle(file.nome ?? '')
            setInitialTitle(file.nome ?? '')
        }
    }, [openModalEditFile, file])

    if (!file) {
        return null
    }

    return (
        <DialogGeneric
            open={openModalEditFile}
            onClose={handleClose}
            titulo={' Renomear arquivo'}
            conteudoAsReactNode={
                <Box className='input-textfield'>
                    <TextField
                        fullWidth
                        value={editedTitle}
                        onChange={e => {
                            const newTitle = e.target.value
                            setEditedTitle(newTitle)
                            setIsInputChange(newTitle !== (file ? file.nome : ''))
                        }}
                        onBlur={() => {
                            setEditedTitle(editedTitle ?? '')
                        }}
                    />
                </Box>
            }
            onCancel={handleClose}
            isDisabled={!isInputChange || !isTitleValid(editedTitle ?? '') || !isTitleTrimmedValid(editedTitle ?? '')}
            onConfirm={async () => {
                if (isTitleValid(editedTitle ?? '') && isTitleTrimmedValid(editedTitle ?? '')) {
                    file.nome = editedTitle
                    await handleEditTitle(file)
                }
            }}
            cancelText='Cancelar'
            confirmText='Confirmar'
        />
    )
}

export default EditFileModal
