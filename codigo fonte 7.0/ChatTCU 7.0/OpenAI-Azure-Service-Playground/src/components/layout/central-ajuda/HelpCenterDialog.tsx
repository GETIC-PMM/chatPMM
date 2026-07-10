import React from 'react'
import { useAlert } from 'src/context/AlertContext'
import { ButtonUnio } from 'src/design-system'
import { useSolicitacoes } from 'src/hooks/useSolicitacoes'

import { Box, TextField, Radio, FormControlLabel, Typography, IconButton } from '@mui/material'

import { useHelpCenterDialog } from '../../../hooks/useHelpCenterDialog'
import DialogGeneric from '../../dialog-generic/DialogGeneric'

import './HelpCenterDialog.scss'

type HelpCenterType = 'report-problem' | 'make-compliment' | 'suggest-feature'

interface HelpCenterDialogProps {
    open: boolean
    onClose: () => void
}

interface FileError {
    fileName: string
    error: string
}

// removo depois de  4 segundos usando requestAnimationFrame sem setTimeout

const HelpCenterError: React.FC<{
    fileName: string
    error: string
    onRemove: (fileName: string) => void
}> = ({ fileName, error, onRemove }) => {
    React.useEffect(() => {
        const startTime = Date.now()
        const duration = 4000
        let rafId: number

        const checkTime = () => {
            const elapsed = Date.now() - startTime

            if (elapsed >= duration) {
                onRemove(fileName)
            } else {
                rafId = requestAnimationFrame(checkTime)
            }
        }

        rafId = requestAnimationFrame(checkTime)

        return () => {
            if (rafId) {
                cancelAnimationFrame(rafId)
            }
        }
    }, [fileName, onRemove])

    return (
        <Box className='help-center-dialog__error-item'>
            <span className='icon-alert-circle help-center-dialog__error-icon' />
            <Box className='help-center-dialog__error-content'>
                <Typography className='help-center-dialog__error-name'>{fileName}</Typography>
                <Typography className='help-center-dialog__error-msg'>{error}</Typography>
            </Box>
            <IconButton
                size='small'
                onClick={() => onRemove(fileName)}
                className='help-center-dialog__error-close'>
                <span className='icon-x-circle' />
            </IconButton>
        </Box>
    )
}

export const getModalTitle = (type: HelpCenterType | null) => {
    if (!type) {
        return 'Central de ajuda'
    }

    const titles = {
        'report-problem': 'Relatar um problema',
        'make-compliment': 'Fazer um elogio',
        'suggest-feature': 'Sugerir um recurso'
    }
    return titles[type]
}

export const getUploadAreaClass = (dragAccept: boolean, dragReject: boolean, dragActive: boolean): string => {
    if (dragAccept) return 'help-center-dialog__upload-area drag-accept'
    if (dragReject) return 'help-center-dialog__upload-area drag-reject'
    if (dragActive) return 'help-center-dialog__upload-area drag-active'
    return 'help-center-dialog__upload-area'
}

export const getTypeConfig = (type: HelpCenterType | null) => {
    if (!type) {
        return {
            acceptedFormats: '',
            acceptedFormatsDisplay: '',
            allowUpload: false,
            question: 'Selecione um tipo de contato acima',
            placeholder: '',
            successMessage: ''
        }
    }

    const configs = {
        'report-problem': {
            acceptedFormats: 'image/png,image/jpeg,image/jpg',
            acceptedFormatsDisplay: 'PNG, JPEG',
            allowUpload: true,
            question: 'Descreva o problema que você encontrou:',
            placeholder: 'Descreva detalhadamente o problema encontrado, incluindo os passos que levaram ao erro.',
            successMessage: 'Problema reportado com sucesso'
        },
        'make-compliment': {
            acceptedFormats: '',
            acceptedFormatsDisplay: '',
            allowUpload: false,
            question: 'Do que você mais gostou?',
            placeholder:
                'Conte-nos sobre sua experiência positiva com o ChatTCU. Que funcionalidade ou aspecto mais te impressionou?',
            successMessage: 'Elogio enviado com sucesso'
        },
        'suggest-feature': {
            acceptedFormats: 'image/png,image/jpeg,image/jpg',
            acceptedFormatsDisplay: 'PNG, JPEG',
            allowUpload: true,
            question: 'Que nova funcionalidade você sugere para o ChatTCU?',
            placeholder: 'Explique brevemente o que você sugere e como isso ajudaria você',
            successMessage: 'Sugestão enviada com sucesso'
        }
    }
    return configs[type]
}

const HelpCenterDialog: React.FC<HelpCenterDialogProps> = ({ open, onClose }) => {
    const [selectedType, setSelectedType] = React.useState<HelpCenterType | null>('make-compliment')
    const [isSubmitting, setIsSubmitting] = React.useState(false)
    const [fileErrors, setFileErrors] = React.useState<FileError[]>([])

    const { handleAlert } = useAlert()
    const { criarSolicitacao } = useSolicitacoes()

    // reseto o for quando o modal abre
    React.useEffect(() => {
        if (open) {
            setSelectedType('make-compliment')
            setFileErrors([])
        }
    }, [open])

    const {
        description,
        setDescription,
        uploadedFiles,
        dragActive,
        dragAccept,
        dragReject,
        resetForm,
        handleFileSelect: originalHandleFileSelect,
        handleDrag,
        handleDrop: originalHandleDrop,
        removeFile,
        formatFileSize
    } = useHelpCenterDialog()

    // Valida se o arquivo é uma imagem PNG ou JPEG válida
    // Verifica tipo MIME, extensão e tamanho máximo (5MB)

    const validateImageFile = (file: File): { valid: boolean; error?: string } => {
        if (!file.type.startsWith('image/')) {
            return { valid: false, error: 'Apenas imagens são permitidas' }
        }

        const allowedTypes = ['image/png', 'image/jpeg', 'image/jpg']
        if (!allowedTypes.includes(file.type.toLowerCase())) {
            return { valid: false, error: 'Apenas imagens PNG e JPEG são permitidas' }
        }

        const maxSize = 5 * 1024 * 1024
        if (file.size > maxSize) {
            return { valid: false, error: 'A imagem deve ter no máximo 5MB' }
        }

        return { valid: true }
    }

    // Remove um erro específico da lista de erros

    const removeFileError = (fileName: string) => {
        setFileErrors(prev => prev.filter(error => error.fileName !== fileName))
    }

    // Manipula a seleção de arquivos via input
    // Valida cada arquivo e separa em válidos e inválidos

    const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = e.target.files
        if (!files || files.length === 0) return

        const validFiles: File[] = []
        const errors: FileError[] = []

        Array.from(files).forEach(file => {
            const validation = validateImageFile(file)
            if (validation.valid) {
                validFiles.push(file)
            } else {
                errors.push({
                    fileName: file.name,
                    error: validation.error ?? 'Erro desconhecido'
                })
            }
        })

        setFileErrors(errors)

        if (validFiles.length > 0) {
            const dt = new DataTransfer()
            validFiles.forEach(file => dt.items.add(file))

            const event = {
                ...e,
                target: {
                    ...e.target,
                    files: dt.files
                }
            } as React.ChangeEvent<HTMLInputElement>

            originalHandleFileSelect(event)
        }

        e.target.value = ''
    }

    const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault()
        e.stopPropagation()

        const files = e.dataTransfer.files
        if (!files || files.length === 0) return

        const validFiles: File[] = []
        const errors: FileError[] = []

        Array.from(files).forEach(file => {
            const validation = validateImageFile(file)
            if (validation.valid) {
                validFiles.push(file)
            } else {
                errors.push({
                    fileName: file.name,
                    error: validation.error ?? 'Erro desconhecido'
                })
            }
        })

        setFileErrors(errors)

        if (validFiles.length > 0) {
            const dt = new DataTransfer()
            validFiles.forEach(file => dt.items.add(file))

            const mockEvent = {
                preventDefault: e.preventDefault.bind(e),
                stopPropagation: e.stopPropagation.bind(e),
                dataTransfer: {
                    ...e.dataTransfer,
                    files: dt.files
                }
            } as React.DragEvent<HTMLDivElement>

            originalHandleDrop(mockEvent)
        }
    }

    // Envia o formulário para o backend
    //Valida campos obrigatórios antes de enviar

    const handleFormSubmit = async () => {
        if (!selectedType) {
            handleAlert('error', 'Selecione um tipo de contato.')
            return
        }

        if (!description.trim() || description.trim().length < 10) {
            handleAlert('error', 'A descrição deve ter no mínimo 10 caracteres.')
            return
        }

        const typeConfig = getTypeConfig(selectedType)

        try {
            setIsSubmitting(true)

            const tipoMap: Record<HelpCenterType, string> = {
                'report-problem': 'problema',
                'suggest-feature': 'recurso',
                'make-compliment': 'elogio'
            }

            const tipo = tipoMap[selectedType]
            const arquivos = uploadedFiles.map(item => item.file)

            await criarSolicitacao(tipo, description, arquivos)

            handleAlert('success', typeConfig.successMessage)
            resetForm()
            setSelectedType('make-compliment')
            setFileErrors([])
            onClose()
        } catch (error) {
            handleAlert('error', 'Erro ao enviar informação. Tente novamente.')
            console.error('Erro ao enviar formulário:', error)
        } finally {
            setIsSubmitting(false)
        }
    }

    // Cancela e reseta o formulário

    const handleCancel = () => {
        resetForm()
        setSelectedType('make-compliment')
        setFileErrors([])
        onClose()
    }

    const typeConfig = getTypeConfig(selectedType)
    const showUploadSection = typeConfig.allowUpload

    return (
        <DialogGeneric
            data-testid='help-center-modal'
            open={open}
            onClose={onClose}
            titulo={getModalTitle(selectedType)}
            conteudoAsReactNode={
                <Box className='help-center-dialog__container'>
                    {/* Seleção do tipo de contato */}
                    <Box className='help-center-dialog__form'>
                        <FormControlLabel
                            control={
                                <Radio
                                    size='small'
                                    checked={selectedType === 'make-compliment'}
                                    onChange={() => setSelectedType('make-compliment')}
                                    value='make-compliment'
                                />
                            }
                            label='Fazer um elogio'
                        />
                        <FormControlLabel
                            control={
                                <Radio
                                    size='small'
                                    checked={selectedType === 'suggest-feature'}
                                    onChange={() => setSelectedType('suggest-feature')}
                                    value='suggest-feature'
                                />
                            }
                            label='Sugerir um recurso'
                        />
                        <FormControlLabel
                            control={
                                <Radio
                                    size='small'
                                    checked={selectedType === 'report-problem'}
                                    onChange={() => setSelectedType('report-problem')}
                                    value='report-problem'
                                />
                            }
                            label='Relatar um problema'
                        />
                    </Box>

                    <Box className='help-center-dialog__field'>
                        <Typography className='help-center-dialog__question-title'>{typeConfig.question}</Typography>
                        <TextField
                            fullWidth
                            multiline
                            rows={4}
                            placeholder={typeConfig.placeholder}
                            value={description}
                            onChange={e => setDescription(e.target.value)}
                            variant='outlined'
                            className='help-center-dialog__textarea'
                        />
                    </Box>

                    {showUploadSection && (
                        <Box className='help-center-dialog__field'>
                            <Typography className='help-center-dialog__upload-title'>Anexar imagens</Typography>

                            <Box
                                className={getUploadAreaClass(dragAccept, dragReject, dragActive)}
                                onDragEnter={handleDrag}
                                onDragLeave={handleDrag}
                                onDragOver={handleDrag}
                                onDrop={handleDrop}>
                                <input
                                    type='file'
                                    id='file-upload-fale-conosco'
                                    multiple
                                    accept={typeConfig.acceptedFormats}
                                    onChange={handleFileSelect}
                                    style={{ display: 'none' }}
                                />
                                <label htmlFor='file-upload-fale-conosco'>
                                    <Box className='help-center-dialog__upload-icon'>
                                        <span className='icon-upload' />
                                    </Box>
                                    <Typography className='help-center-dialog__upload-text'>
                                        Arraste e solte imagens ({typeConfig.acceptedFormatsDisplay})
                                    </Typography>
                                    <ButtonUnio
                                        size='small'
                                        variant='contained'
                                        component='span'>
                                        Clique para selecionar
                                    </ButtonUnio>
                                </label>
                            </Box>

                            {fileErrors.length > 0 && (
                                <Box className='help-center-dialog__errors-section'>
                                    {fileErrors.map((error, index) => (
                                        <HelpCenterError
                                            key={`help-error-${error.fileName}-${index}`}
                                            fileName={error.fileName}
                                            error={error.error}
                                            onRemove={removeFileError}
                                        />
                                    ))}
                                </Box>
                            )}

                            {uploadedFiles.length > 0 && (
                                <Box className='help-center-dialog__files-section'>
                                    <Typography className='help-center-dialog__files-title'>
                                        Arquivos anexados
                                    </Typography>
                                    {uploadedFiles.map(fileItem => (
                                        <Box
                                            key={fileItem.id}
                                            className='help-center-dialog__file-item'>
                                            <Box className='help-center-dialog__file-info'>
                                                <Typography className='help-center-dialog__file-name'>
                                                    {fileItem.file.name}
                                                </Typography>
                                                <Typography className='help-center-dialog__file-size'>
                                                    {formatFileSize(fileItem.file.size)}
                                                </Typography>
                                            </Box>
                                            <IconButton
                                                size='small'
                                                onClick={() => removeFile(fileItem.id)}
                                                className='icon-x'
                                            />
                                        </Box>
                                    ))}
                                </Box>
                            )}
                        </Box>
                    )}
                </Box>
            }
            onCancel={handleCancel}
            onConfirm={handleFormSubmit}
            cancelText='Cancelar'
            isDisabled={!selectedType || !description.trim() || isSubmitting}
            confirmText={isSubmitting ? 'Enviando...' : 'Enviar'}
        />
    )
}

export default HelpCenterDialog
