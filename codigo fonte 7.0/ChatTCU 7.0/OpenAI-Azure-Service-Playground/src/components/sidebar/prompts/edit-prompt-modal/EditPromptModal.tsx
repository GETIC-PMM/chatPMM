import { useState, useEffect } from 'react'
import { useAlert } from 'src/context/AlertContext'
import { TextFieldUnio } from 'src/design-system'
import { IUpdatePromptData, IPromptData } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, FormControlLabel, Switch, Typography } from '@mui/material'

import DialogGeneric from '../../../dialog-generic/DialogGeneric'

import './EditPromptModal.scss'

interface EditPromptModalProps {
    open: boolean
    onClose: () => void
    prompt: IUpdatePromptData | null
    onEdit: (promptData: IUpdatePromptData) => void | Promise<void>
    onClone?: (promptData: IPromptData) => void | Promise<void>
    isCloning?: boolean
}

interface IFormErrors {
    title?: string
    description?: string
    content?: string
}

const EditPromptModal: React.FC<EditPromptModalProps> = ({
    open,
    onClose,
    onEdit,
    onClone,
    prompt,
    isCloning = false
}) => {
    const { handleAlert } = useAlert()

    const [formData, setFormData] = useState<IUpdatePromptData>({
        id: '',
        title: '',
        description: '',
        content: '',
        isPublic: true,
        category: 'Geral',
        tags: []
    })

    const [errors, setErrors] = useState<IFormErrors>({})
    const [isSubmitting, setIsSubmitting] = useState(false)

    useEffect(() => {
        if (open && prompt) {
            setFormData({
                id: isCloning ? '' : prompt.id ?? '',
                title: isCloning ? `Cópia - ${prompt.title}` : prompt.title ?? '',
                description: prompt.description ?? '',
                content: prompt.content ?? '',
                isPublic: prompt.isPublic ?? true,
                category: prompt.category ?? 'Geral',
                tags: prompt.tags ?? []
            })
            setErrors({})
        }
    }, [open, prompt, isCloning])

    const validateForm = (): boolean => {
        const newErrors: IFormErrors = {}
        if (!formData.title?.trim()) newErrors.title = formatMessage('label.validacaoTitulo')
        if (!formData.description?.trim()) newErrors.description = 'A descrição é obrigatória'
        if (!formData.content?.trim()) newErrors.content = formatMessage('label.validacaoConteudo')

        setErrors(newErrors)
        return Object.keys(newErrors).length === 0
    }

    const handleInputChange = (field: keyof IUpdatePromptData, value: string | boolean) => {
        setFormData(prev => ({ ...prev, [field]: value }))
        if (errors[field as keyof IFormErrors]) {
            setErrors(prev => ({ ...prev, [field]: undefined }))
        }
    }

    const handleSubmit = async () => {
        if (!validateForm()) return

        setIsSubmitting(true)

        try {
            if (isCloning && onClone) {
                const cloneData: IPromptData = {
                    title: formData.title ?? '',
                    description: formData.description ?? '',
                    content: formData.content ?? '',
                    isPublic: formData.isPublic ?? true,
                    category: formData.category,
                    tags: formData.tags
                }
                await onClone(cloneData)
            } else {
                await onEdit(formData)
            }

            onClose()
        } catch (error) {
            console.error('Erro ao processar prompt:', error)
            handleAlert('error', 'Erro ao salvar as alterações.')
        } finally {
            setIsSubmitting(false)
        }
    }

    const modalContent = (
        <Box className='edit-prompt-modal'>
            <Box className='edit-prompt-modal__public-section'>
                <FormControlLabel
                    control={
                        <Switch
                            checked={formData.isPublic}
                            onChange={e => handleInputChange('isPublic', e.target.checked)}
                            color='primary'
                        />
                    }
                    label={
                        <Box>
                            <Typography className='edit-prompt-modal__title'>Tornar público</Typography>
                            <Typography className='edit-prompt-modal__subtitle'>
                                Colegas do TCU poderão usar o prompt.
                            </Typography>
                        </Box>
                    }
                />
            </Box>

            <Box className='edit-prompt-modal__field'>
                <Typography className='edit-prompt-modal__field-label edit-prompt-modal__field-label--required'>
                    {formatMessage('label.tituloPrompt')}
                </Typography>
                <TextFieldUnio
                    fullWidth
                    value={formData.title}
                    onChange={e => handleInputChange('title', e.target.value)}
                    error={!!errors.title}
                    helperText={errors.title}
                    variant='outlined'
                />
            </Box>

            <Box className='edit-prompt-modal__field'>
                <Typography className='edit-prompt-modal__field-label edit-prompt-modal__field-label--required'>
                    Do que se trata o prompt?
                </Typography>
                <TextFieldUnio
                    fullWidth
                    value={formData.description}
                    onChange={e => handleInputChange('description', e.target.value)}
                    error={!!errors.description}
                    helperText={errors.description}
                    variant='outlined'
                />
            </Box>

            <Box className='edit-prompt-modal__field'>
                <Typography className='edit-prompt-modal__field-label edit-prompt-modal__field-label--required'>
                    Conteúdo do prompt
                </Typography>
                <TextFieldUnio
                    fullWidth
                    multiline
                    rows={4}
                    value={formData.content}
                    onChange={e => handleInputChange('content', e.target.value)}
                    error={!!errors.content}
                    helperText={errors.content}
                    variant='outlined'
                />
            </Box>
        </Box>
    )

    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            titulo={isCloning ? 'Clonar Prompt' : formatMessage('label.editarPrompt')}
            conteudoAsReactNode={modalContent}
            onConfirm={handleSubmit}
            onCancel={onClose}
            confirmText={isCloning ? 'Clonar' : formatMessage('label.salvar')}
            cancelText={formatMessage('label.cancelar')}
            isDisabled={isSubmitting}
            colorConfirm='primary'
            colorCancel='secondary'
            sizeConfirm='large'
            sizeCancel='large'
        />
    )
}

export default EditPromptModal
