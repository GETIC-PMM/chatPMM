import { useState, useEffect } from 'react'
import { useAlert } from 'src/context/AlertContext'
import { TextFieldUnio, ToggleUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, FormControlLabel, Switch, Typography } from '@mui/material'

import { IUserInfo } from '../../../../hooks/useUserInfo'
import DialogGeneric from '../../../dialog-generic/DialogGeneric'

import './CreatePromptModal.scss'

interface CreatePromptModalProps {
    open: boolean
    onClose: () => void
    onSave: (promptData: ICreatePromptData) => void
    profile?: IUserInfo
    initialContent?: string
}

export interface ICreatePromptData {
    title: string
    description: string
    content: string
    isPublic: boolean
    category?: string
    tags?: string[]
}

interface IFormErrors {
    title?: string
    description?: string
    content?: string
}

const CreatePromptModal: React.FC<CreatePromptModalProps> = ({ open, onClose, onSave, initialContent }) => {
    const { handleAlert } = useAlert()

    const [formData, setFormData] = useState<ICreatePromptData>({
        title: '',
        description: '',
        content: '',
        isPublic: false,
        category: 'Geral',
        tags: []
    })

    const [errors, setErrors] = useState<IFormErrors>({})
    const [isSubmitting, setIsSubmitting] = useState(false)

    useEffect(() => {
        if (open) {
            setFormData({
                title: '',
                description: '',
                content: initialContent && initialContent.trim() !== '' ? initialContent : '',
                isPublic: false,
                category: 'Geral',
                tags: []
            })
            setErrors({})
            setIsSubmitting(false)
        }
    }, [open, initialContent])

    const validateForm = (): boolean => {
        const newErrors: IFormErrors = {}

        if (!formData.title.trim()) {
            newErrors.title = formatMessage('label.validacaoTitulo')
        }

        if (!formData.description.trim()) {
            newErrors.description = 'A descrição é obrigatória'
        }

        if (!formData.content.trim()) {
            newErrors.content = formatMessage('label.validacaoConteudo')
        }

        setErrors(newErrors)
        return Object.keys(newErrors).length === 0
    }

    const handleInputChange = (field: keyof ICreatePromptData, value: string | boolean) => {
        setFormData(prev => ({
            ...prev,
            [field]: value
        }))

        if (errors[field as keyof IFormErrors]) {
            setErrors(prev => ({
                ...prev,
                [field]: undefined
            }))
        }
    }

    const handleSave = () => {
        if (!validateForm()) {
            return
        }

        setIsSubmitting(true)

        try {
            if (onSave) {
                onSave(formData)
            }
        } catch (error) {
            console.error('Erro ao salvar prompt:', error)

            const errorMessage =
                error instanceof Error
                    ? `Erro ao salvar prompt: ${error.message}`
                    : 'Erro inesperado ao salvar o prompt. Tente novamente.'

            handleAlert('error', errorMessage)
        } finally {
            setIsSubmitting(false)
        }
    }

    const modalContent = (
        <Box className='create-prompt-modal'>
            <Box className='create-prompt-modal__public-section'>
                <FormControlLabel
                    control={
                        <ToggleUnio
                            size='small'
                            checked={formData.isPublic}
                            onChange={e => handleInputChange('isPublic', e.target.checked)}
                            color='primary'
                        />
                    }
                    label={
                        <Box>
                            <Typography className='create-prompt-modal__title'>Tornar público</Typography>
                            <Typography className='create-prompt-modal__subtitle'>
                                Colegas do TCU poderão usar o prompt.
                            </Typography>
                        </Box>
                    }
                />
            </Box>

            <Box className='create-prompt-modal__field'>
                <Typography className='create-prompt-modal__field-label create-prompt-modal__field-label--required'>
                    {formatMessage('label.tituloPrompt')}
                </Typography>
                <TextFieldUnio
                    fullWidth
                    value={formData.title}
                    onChange={e => handleInputChange('title', e.target.value)}
                    error={!!errors.title}
                    helperText={errors.title}
                    placeholder='Descreva um título para o seu prompt'
                    variant='outlined'
                    size='medium'
                />
            </Box>

            <Box className='create-prompt-modal__field'>
                <Typography className='create-prompt-modal__field-label create-prompt-modal__field-label--required'>
                    Do que se trata o prompt?
                </Typography>
                <TextFieldUnio
                    fullWidth
                    value={formData.description}
                    onChange={e => handleInputChange('description', e.target.value)}
                    error={!!errors.description}
                    helperText={errors.description}
                    placeholder='Breve descrição do contexto'
                    variant='outlined'
                    size='medium'
                />
            </Box>

            <Box className='create-prompt-modal__field'>
                <Typography className='create-prompt-modal__field-label create-prompt-modal__field-label--required'>
                    Conteúdo do prompt
                </Typography>
                <TextFieldUnio
                    fullWidth
                    multiline
                    rows={4}
                    data-testid='content-field'
                    value={formData.content}
                    onChange={e => handleInputChange('content', e.target.value)}
                    error={!!errors.content}
                    helperText={errors.content}
                    placeholder='Descreva a tarefa para o ChatTCU: contexto, objetivo e formato de resposta'
                    variant='outlined'
                />
            </Box>
        </Box>
    )

    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            titulo={formatMessage('label.criarPrompt')}
            conteudoAsReactNode={modalContent}
            onConfirm={handleSave}
            onCancel={onClose}
            confirmText={formatMessage('label.salvar')}
            cancelText={formatMessage('label.cancelar')}
        />
    )
}

export default CreatePromptModal
