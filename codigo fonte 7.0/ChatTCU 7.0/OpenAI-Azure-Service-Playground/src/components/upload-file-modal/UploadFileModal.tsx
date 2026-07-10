import {
    Backdrop,
    Box,
    DialogContent,
    DialogContentText,
    Fade,
    IconButton,
    InputAdornment,
    Modal,
    Tooltip,
    Typography
} from '@mui/material'
// import { CircleArrowRightIcon } from 'lucide-react'
import React, { useCallback, useEffect, useState } from 'react'
import { DropEvent, FileRejection } from 'react-dropzone'
import CreateFolder from 'src/components/create-folder/CreateFolder'
import If from 'src/components/operator/if'
import SelectFolder from 'src/components/select_folder/SelectFolder'
import { UploadDropZoneList } from 'src/components/sidebar/upload/upload-drope-zone-list/UploadDropeZoneList'
import { UploadFileList } from 'src/components/sidebar/upload/upload-drope-zone-list/UploadFileList'
import UploadError from 'src/components/sidebar/upload/upload-status/upload-error/UploadError'
import { useAgent } from 'src/context/AgentContext'
import { useUploadModal } from 'src/context/UploadModalContext'
import { ButtonUnio, TextFieldUnio } from 'src/design-system'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IUploadedFile } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'
import { MidiasAceitasEnum } from 'src/utils/enum/MidiasAceitasEnum'
import { getTipoURL, TipoUrlEnum } from 'src/utils/enum/TiposUrlEnum'

import './UploadFileModal.scss'

interface UploadFileModalModalProps {
    openModalUpdateFile: boolean
    folderName: string | null
    setFolderName: (folderName: string) => void
    handleOpenModal: (openModal: boolean) => void
    folders: any[]
    opcaoSelecionada: string
    setOpcaoSelecionada: React.Dispatch<React.SetStateAction<string>>
    profile?: IUserInfo
    handleFolderField: () => void
    uploadFile?: <T extends File>(acceptedFiles: T[], fileRejections: FileRejection[], event: DropEvent) => void
    errorFiles: (errorMessage: { error: string; filesName: string[] }) => void
    desabledUpload?: boolean
    handleLinkChange?: (event: React.ChangeEvent<HTMLInputElement>) => void
    isDownloading?: boolean
    setIsDownloading: (dowload: boolean) => void
    youtubeLink?: string
    setYoutubeLink: (link: string) => void
    isInvalidLink?: boolean
    setIsInvalidLink: (link: boolean) => void
    handleClearLink: () => void
    handleLinkSubmit: (file: IUploadedFile) => Promise<void>
    handleCreateFolder: (folderName: string) => void
}

const generateSecureModalId = (): string => {
    if (typeof crypto !== 'undefined' && crypto.randomUUID) {
        return `upload-modal-${crypto.randomUUID()}`
    }

    const array = new Uint32Array(3)
    crypto.getRandomValues(array)
    const randomStr = Array.from(array, num => num.toString(36)).join('')
    return `upload-modal-${Date.now()}-${randomStr}`
}

const UploadFileModal: React.FC<UploadFileModalModalProps> = ({
    openModalUpdateFile,
    folderName,
    setFolderName,
    handleOpenModal,
    folders,
    opcaoSelecionada,
    setOpcaoSelecionada,
    profile,
    handleFolderField,
    uploadFile,
    errorFiles,
    desabledUpload,
    isDownloading,
    setIsDownloading,
    youtubeLink,
    setYoutubeLink,
    handleLinkChange,
    isInvalidLink,
    setIsInvalidLink,
    handleClearLink,
    handleCreateFolder
}) => {
    const { isUploadModalExternalCalled, setIsUploadModalExternalCalled } = useUploadModal()
    const { agentId } = useAgent()

    const isGabiAgent = agentId === 'gabi'

    const [trasitionFolderField, setTrasitionFolderField] = useState<boolean>(false)
    const [files, setFiles] = useState<File[]>([])
    const [rejections, setRejections] = useState<FileRejection[]>([])
    const [event, setEvent] = useState<DropEvent | null>(null)
    const [rejectedFiles, setRejectedFiles] = useState<any[]>([])
    const [modalInstanceId] = useState(() => generateSecureModalId())

    function getIcon(filename: string) {
        const extensao = filename.split('.').pop()?.toUpperCase()
        if (extensao && MidiasAceitasEnum[extensao as keyof typeof MidiasAceitasEnum]) {
            return MidiasAceitasEnum[extensao as keyof typeof MidiasAceitasEnum].icon
        }
        return MidiasAceitasEnum.LINK.icon
    }

    const handleLocalRejection = (rejection: { error: string; filesName: string[] }) => {
        // Adiciona os arquivos rejeitados na lista para exibição no modal
        const newRejections = rejection.filesName.map(name => ({
            nome: name,
            msgError: rejection.error
        }))
        setRejectedFiles(prev => [...prev, ...newRejections])

        if (!isGabiAgent && !profile?.perfilDev) {
            errorFiles(rejection)
        }
    }

    const removeRejectedFile = (fileName: string) => {
        setRejectedFiles(prev => prev.filter(f => f.nome !== fileName))
    }

    const handleClose = useCallback(() => {
        setFiles([])
        setRejections([])
        setEvent(null)
        setRejectedFiles([])
        handleOpenModal(false)
    }, [handleOpenModal])

    const handleTrasitionField = () => {
        setTrasitionFolderField(prev => !prev)
    }

    const handleUploadFiles = () => {
        if (files.length === 0) return
        try {
            const formData = new FormData()
            files.forEach(file => formData.append('files', file))

            if (!uploadFile) {
                alert('Não foi possível enviar os arquivos. Função de upload ausente.')
                return
            }
            if (!event) {
                console.warn('Nenhum DropEvent encontrado. Enviando arquivos mesmo assim.')
            }
            handleClose()
            uploadFile(files, rejections, event ?? ({} as DropEvent))
        } catch (error) {
            console.error('Erro no upload:', error)
            alert('Falha ao enviar arquivos. Tente novamente.')
        }
    }

    const isValidUrl = (url: string): boolean => {
        const tipoUrl = getTipoURL(url)

        if (isGabiAgent) {
            return tipoUrl === TipoUrlEnum.YOUTUBE
        }

        return tipoUrl !== TipoUrlEnum.INVALID
    }

    const handleLinkConvertToFile = async () => {
        const trimmedLink = youtubeLink?.trim()
        if (!trimmedLink || !isValidUrl(trimmedLink)) {
            setIsInvalidLink(true)
            setIsDownloading(false)
            setYoutubeLink('')
            return
        }

        if (isGabiAgent && files.length > 0) {
            const newRejection = {
                nome: trimmedLink,
                msgError: 'No Gabi, você pode carregar apenas 1 arquivo por vez'
            }
            setRejectedFiles(prev => [...prev, newRejection])
            setYoutubeLink('')
            return
        }

        const linkFile = new File([new Blob([])], `${trimmedLink}`, { type: 'text/plain' })
        setYoutubeLink('')
        setFiles(prev => [linkFile, ...prev])
    }

    const handleRemoveFile = (index: number) => {
        setFiles(prev => prev.filter((_, i) => i !== index))
    }

    const getHelperText = () => {
        if (!isInvalidLink) return ''

        if (isGabiAgent) {
            return 'Apenas links do YouTube são permitidos'
        }

        return 'Apenas links e URL válidos (as) são permitidos'
    }

    const isLinkSubmitDisabled = !youtubeLink?.trim() || Boolean(isInvalidLink) || Boolean(isDownloading)

    const handleLinkInputKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
        if (event.key !== 'Enter' || isLinkSubmitDisabled) return

        event.preventDefault()
        handleLinkConvertToFile()
    }

    useEffect(() => {
        if (isUploadModalExternalCalled && !openModalUpdateFile) {
            setIsUploadModalExternalCalled(false)
        }
    }, [isUploadModalExternalCalled, openModalUpdateFile, setIsUploadModalExternalCalled])

    useEffect(() => {
        const handleCloseOtherModals = (event: CustomEvent) => {
            const { instanceId } = event.detail
            if (instanceId !== modalInstanceId && openModalUpdateFile) {
                handleClose()
            }
        }

        window.addEventListener('uploadModalOpened', handleCloseOtherModals as EventListener)

        if (openModalUpdateFile) {
            const event = new CustomEvent('uploadModalOpened', {
                detail: { instanceId: modalInstanceId }
            })
            window.dispatchEvent(event)
        }

        return () => {
            window.removeEventListener('uploadModalOpened', handleCloseOtherModals as EventListener)
        }
    }, [openModalUpdateFile, modalInstanceId, handleClose])

    return (
        <Box>
            <Modal
                open={openModalUpdateFile}
                className='upload-file-modal-box'
                onClose={handleClose}
                closeAfterTransition
                slots={{ backdrop: Backdrop }}
                slotProps={{
                    backdrop: { timeout: 500 }
                }}>
                <Fade in={openModalUpdateFile}>
                    <Box className='upload-file-modal'>
                        <Box className='upload-file-modal__header-box'>
                            <Box className='upload-file-modal__header'>
                                <Box className='upload-file-modal__titulo'>
                                    {formatMessage('label.carregarArquivosOuLinks')}
                                </Box>
                                <IconButton
                                    aria-label='Fechar'
                                    onClick={handleClose}
                                    className='upload-file-modal__close-button'>
                                    <span className='icon-x' />
                                </IconButton>
                            </Box>

                            <DialogContent className='upload-file-modal__box'>
                                <DialogContentText
                                    id='alert-dialog-description'
                                    className='upload-file-modal__descricao'>
                                    {isGabiAgent
                                        ? 'Carregue mídias de vídeo, áudio ou links do YouTube'
                                        : 'Carregue arquivos ou cole links do YouTube ou de páginas da web'}
                                </DialogContentText>
                            </DialogContent>
                        </Box>
                        <Box className='upload-file-modal__box-pasta'>
                            <Box className='upload-file-modal__box-criar-pasta'>
                                <Box className='upload-file-modal__bloco-text'>
                                    <Box className='upload-file-modal__text'>
                                        <If test={!trasitionFolderField}>{formatMessage('label.pastaDestino')}</If>
                                        <If test={trasitionFolderField}>{formatMessage('label.novaPasta')}</If>
                                    </Box>

                                    <Box>
                                        <If test={!trasitionFolderField}>
                                            <Box className='upload-file-modal__box-select-folder'>
                                                <SelectFolder
                                                    folders={folders}
                                                    opcaoSelecionada={opcaoSelecionada}
                                                    setOpcaoSelecionada={setOpcaoSelecionada}
                                                    profile={profile}
                                                    handleFolderField={handleFolderField}
                                                />
                                                <ButtonUnio
                                                    variant='outlined'
                                                    size='medium'
                                                    disableElevation
                                                    onClick={handleTrasitionField}>
                                                    Criar pasta
                                                </ButtonUnio>
                                            </Box>
                                        </If>

                                        <If test={trasitionFolderField}>
                                            <Box width='100%'>
                                                <CreateFolder
                                                    folderName={folderName}
                                                    setFolderName={setFolderName}
                                                    handleCreateFolder={handleCreateFolder}
                                                    handleTrasitionField={handleTrasitionField}
                                                />
                                            </Box>
                                        </If>
                                    </Box>
                                </Box>
                            </Box>

                            <Box className='upload-file-modal__box-select-file'>
                                <Box>
                                    <UploadDropZoneList
                                        handleMessageErro={handleLocalRejection}
                                        profile={profile}
                                        desabledUpload={desabledUpload}
                                        onFilesSelected={setFiles}
                                        isGabiAgent={isGabiAgent}
                                        currentFilesCount={files.length}
                                    />
                                </Box>

                                <Typography className='upload-file-modal__divisor'>ou</Typography>

                                <Box className='upload-file-modal__box-link'>
                                    <Box className='upload-file-modal__texto-link'>
                                        <Box className='upload-file-modal__texto-link--titulo'>
                                            {isGabiAgent
                                                ? 'Link de vídeo do YouTube'
                                                : formatMessage('label.linkVideoOuPaginaWeb')}
                                        </Box>
                                    </Box>
                                    <Tooltip
                                        title={
                                            <React.Fragment>
                                                {isGabiAgent ? (
                                                    <strong>Vídeos ao vivo do YouTube não são suportados.</strong>
                                                ) : (
                                                    <>
                                                        <strong>Vídeos ao vivo do YouTube não são suportados.</strong>
                                                    </>
                                                )}
                                            </React.Fragment>
                                        }
                                        placement='right'
                                        arrow>
                                        <Box
                                            className='upload-file-modal__link-upload'
                                            data-testid='link-upload-imput'>
                                            <TextFieldUnio
                                                size='medium'
                                                fullWidth
                                                id='outlined-basic'
                                                placeholder={formatMessage('label.coleLink')}
                                                variant='outlined'
                                                value={youtubeLink}
                                                disabled={isDownloading}
                                                onChange={handleLinkChange}
                                                onKeyDown={handleLinkInputKeyDown}
                                                error={isInvalidLink}
                                                helperText={getHelperText()}
                                                InputProps={{
                                                    endAdornment: (
                                                        <InputAdornment position='end'>
                                                            {youtubeLink?.trim() && !isDownloading && (
                                                                <IconButton
                                                                    size='small'
                                                                    data-testid='clear-button'
                                                                    onClick={handleClearLink}
                                                                    disabled={isDownloading}>
                                                                    <span className='icon-x' />
                                                                </IconButton>
                                                            )}
                                                            <IconButton
                                                                size='small'
                                                                className='upload-file-modal__button-save'
                                                                data-testid='submit-button'
                                                                onClick={handleLinkConvertToFile}
                                                                disabled={isLinkSubmitDisabled}>
                                                                <span className='icon-plus' />
                                                            </IconButton>
                                                        </InputAdornment>
                                                    )
                                                }}
                                            />
                                        </Box>
                                    </Tooltip>
                                </Box>
                            </Box>
                            {rejectedFiles.length > 0 && (
                                <Box className='upload-file-modal__rejected-files'>
                                    {rejectedFiles.map(file => (
                                        <UploadError
                                            key={`modal-error-${file.nome}`}
                                            name={file.nome}
                                            msgError={file.msgError}
                                            removeErrorMessage={removeRejectedFile}
                                            icon={getIcon(file.nome)}
                                        />
                                    ))}
                                </Box>
                            )}
                        </Box>
                        <Box>
                            <UploadFileList
                                files={files}
                                onSend={handleUploadFiles}
                                onRemoveFile={handleRemoveFile}
                                onCloseModal={handleClose}
                            />
                        </Box>
                    </Box>
                </Fade>
            </Modal>
        </Box>
    )
}

export default UploadFileModal
