import React, { useState, useEffect } from 'react'
import { TextFieldUnio } from 'src/design-system'

import { Box } from '@mui/material'

import { IChat } from '../../infrastructure/utils/types'
import DialogGeneric from '../dialog-generic/DialogGeneric'

import './EditChatModal.scss'

interface EditChatModalProps {
    openModalEditChat: boolean
    chat: IChat | null
    handleOpenModal: (openModal: boolean) => void
    handleEditChat: (chatToEdit: IChat) => void
}

const EditChatModal: React.FC<EditChatModalProps> = ({ openModalEditChat, chat, handleEditChat, handleOpenModal }) => {
    const [isInputChange, setIsInputChange] = useState(false)
    const [editedTitle, setEditedTitle] = useState<string>('')

    const handleClose = () => {
        handleOpenModal(false)
    }

    const handleEditTitle = (chat: IChat) => {
        handleEditChat(chat)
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
        if (openModalEditChat && chat) {
            setEditedTitle(chat.titulo ?? '')
        }
    }, [openModalEditChat, chat])

    if (!chat) {
        return null
    }

    return (
        <DialogGeneric
            open={openModalEditChat}
            onClose={handleClose}
            titulo={'Renomear chat'}
            // subtitulo={'Digite o novo título do chat'}
            conteudoAsReactNode={
                <Box className='input-textfield'>
                    <TextFieldUnio
                        size='medium'
                        fullWidth
                        value={editedTitle}
                        onChange={e => {
                            const newTitle = e.target.value
                            setEditedTitle(newTitle)
                            setIsInputChange(newTitle !== (chat ? chat.titulo : ''))
                        }}
                    />
                </Box>
            }
            onCancel={handleClose}
            isDisabled={!isTitleValid(editedTitle ?? '') || !isInputChange || !isTitleTrimmedValid(editedTitle ?? '')}
            onConfirm={() => {
                if (isTitleValid(editedTitle ?? '') && isTitleTrimmedValid(editedTitle ?? '')) {
                    chat.titulo = editedTitle
                    handleEditTitle(chat)
                }
            }}
            cancelText='Cancelar'
            confirmText='Confirmar'
        />
    )
}

export default EditChatModal
