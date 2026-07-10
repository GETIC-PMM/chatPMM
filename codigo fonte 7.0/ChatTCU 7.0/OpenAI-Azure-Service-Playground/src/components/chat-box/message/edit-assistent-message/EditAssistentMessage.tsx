import React, { useState, useRef, useEffect } from 'react'
import { ButtonUnio } from 'src/design-system'

import { Box, IconButton } from '@mui/material'

import './EditAssistentMessage.scss'

interface EditAssistantMessageProps {
    initialContent: string
    onSave: (editedContent: string) => Promise<void>
    onCancel: () => void
    chatTitle?: string
}

const EditAssistantMessage: React.FC<EditAssistantMessageProps> = ({ initialContent, onSave, onCancel, chatTitle }) => {
    const [editedContent, setEditedContent] = useState(initialContent)
    const [isSaving, setIsSaving] = useState(false)
    const textareaRef = useRef<HTMLTextAreaElement>(null)

    useEffect(() => {
        // Auto-focus e ajustar altura do textarea
        if (textareaRef.current) {
            textareaRef.current.focus()
            adjustTextareaHeight()
        }
    }, [])

    const adjustTextareaHeight = () => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto'
            textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`
        }
    }

    const handleContentChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
        setEditedContent(e.target.value)
        adjustTextareaHeight()
    }

    const handleSave = async () => {
        if (editedContent.trim() === '') {
            return
        }

        setIsSaving(true)
        try {
            await onSave(editedContent)
        } catch (error) {
            console.error('Erro ao salvar edição:', error)
        } finally {
            setIsSaving(false)
        }
    }

    const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
        // Ctrl/Cmd + Enter para salvar
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            e.preventDefault()
            handleSave()
        }
        // Esc para cancelar
        if (e.key === 'Escape') {
            e.preventDefault()
            onCancel()
        }
    }

    const isContentChanged = editedContent.trim() !== initialContent.trim()
    const canSave = editedContent.trim() !== '' && isContentChanged

    return (
        <Box className='edit-assistant-message'>
            <Box className='edit-assistant-message__top-bar'>
                <Box className='edit-assistant-message__buttons'>
                    <Box>
                        <IconButton
                            onClick={onCancel}
                            aria-label='Fechar modal'
                            size='small'
                            disabled={isSaving}>
                            <span className='icon-x' />
                        </IconButton>

                        <span className='edit-assistant-message__shortcut-hint'>{chatTitle ?? 'Título do chat'}</span>
                    </Box>

                    <ButtonUnio
                        variant='outlined'
                        size='small'
                        onClick={handleSave}
                        disabled={!canSave || isSaving}
                        className='edit-assistant-message__button-save'
                        endIcon={isSaving ? undefined : <span className='icon-save' />}>
                        {isSaving ? 'Salvando...' : 'Salvar'}
                    </ButtonUnio>
                </Box>
            </Box>

            <Box className='edit-assistant-message__container'>
                <textarea
                    ref={textareaRef}
                    className='edit-assistant-message__textarea'
                    value={editedContent}
                    onChange={handleContentChange}
                    onKeyDown={handleKeyDown}
                    placeholder='Edite a resposta...'
                    disabled={isSaving}
                />
            </Box>
        </Box>
    )
}

export default EditAssistantMessage
