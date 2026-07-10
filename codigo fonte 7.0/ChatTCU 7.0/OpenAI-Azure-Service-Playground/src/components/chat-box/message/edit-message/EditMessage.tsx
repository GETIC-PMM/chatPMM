import React, { useState, useRef, useEffect, memo } from 'react'
import { TextField, Box } from '@mui/material'
import { ButtonUnio } from 'src/design-system'
import './EditMessage.scss'

interface EditMessageProps {
    initialContent: string
    onSave: (content: string) => void
    onCancel: () => void
}

// Componente MEMO para evitar re-renderizações
const EditMessage: React.FC<EditMessageProps> = memo(({ initialContent, onSave, onCancel }) => {
    const [content, setContent] = useState(initialContent)
    const [hasInteracted, setHasInteracted] = useState(false)
    const textFieldRef = useRef<HTMLInputElement>(null)

    useEffect(() => {
        // Focar no campo quando o componente monta
        if (textFieldRef.current) {
            textFieldRef.current.focus()
            const length = textFieldRef.current.value.length
            textFieldRef.current.setSelectionRange(length, length)
        }
    }, [])

    const handleSave = () => {
        const trimmed = content.trim()
        if (trimmed && hasInteracted) {
            // Chama onCancel PRIMEIRO para fechar imediatamente
            onCancel()

            // Depois chama onSave com um pequeno delay
            setTimeout(() => {
                onSave(trimmed)
            }, 10)
        }
    }

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        setContent(e.target.value)
        if (!hasInteracted) {
            setHasInteracted(true)
        }
    }

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            e.preventDefault()
            handleSave()
        } else if (e.key === 'Escape') {
            e.preventDefault()
            onCancel()
        }
    }

    return (
        <Box className='edit-message'>
            <TextField
                inputRef={textFieldRef}
                fullWidth
                multiline
                minRows={3}
                maxRows={8}
                value={content}
                onChange={handleChange}
                onKeyDown={handleKeyDown}
                placeholder='Edite sua pergunta...'
                variant='outlined'
                size='small'
                className='edit-message__textfield'
            />
            <Box className='edit-message__actions'>
                <Box className='edit-message__buttons'>
                    <ButtonUnio
                        variant='outlined'
                        onClick={onCancel}
                        size='small'>
                        Cancelar
                    </ButtonUnio>
                    <ButtonUnio
                        variant='contained'
                        onClick={handleSave}
                        disabled={!content.trim() || !hasInteracted}
                        size='small'>
                        Enviar
                    </ButtonUnio>
                </Box>
                <Box
                    component='span'
                    className='edit-message__hint'>
                    Esc para cancelar
                </Box>
            </Box>
        </Box>
    )
})

export default EditMessage
