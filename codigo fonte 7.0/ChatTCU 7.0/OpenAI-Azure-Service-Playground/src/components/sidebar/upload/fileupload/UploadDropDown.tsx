import { AxiosError } from 'axios'
import React, { useCallback, useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import UploadFileModal from 'src/components/upload-file-modal/UploadFileModal'
import { useUploadModal } from 'src/context/UploadModalContext'
import { ButtonUnio, TextFieldUnio } from 'src/design-system'
import { useFileUploadMutations } from 'src/hooks/useFileUploadMutations'
import { useFolder } from 'src/hooks/useFolder'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { uploadFileToAnalysis } from 'src/infrastructure/api'
import { IUploadedFile } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'
import { IFolder } from 'src/shared/interfaces/Folder'
import { getPrefixoUrl, getTipoURL, TipoUrlEnum } from 'src/utils/enum/TiposUrlEnum'
import { v4 as uuidv4 } from 'uuid'

import { useQueryClient } from '@tanstack/react-query'
import { Box, Divider, Menu, MenuItem, Tooltip, Typography } from '@mui/material'

import UploadStatus from '../upload-status/UploadStatus'

import './FileUpload.scss'
import './UploadDropDown.scss'

const typeLink = 'text/plain'
const MAX_TITLE_LENGTH = 40

interface IUploadDropDownProps {
    uploadedFiles: any[]
    setUploadedFiles: any
    opcaoSelecionada: string
    setOpcaoSelecionada: React.Dispatch<React.SetStateAction<string>>
    updateChips: (updatedFolders: IFolder[]) => void
    handleMessageSuccess: (message: string, show?: boolean) => void
    handleMessageErro: (message: string, show?: boolean) => void
    onSelectFolder: (folders: any[]) => void
    saveNewFolder: (newFolder: any) => void
    profile?: IUserInfo
    trasitionFolderField: boolean
    setTrasitionFolderField: React.Dispatch<React.SetStateAction<boolean>>
    autoOpenUpload?: boolean
    onModalStateChange?: (isOpen: boolean) => void
}

interface ErrorResponse {
    mensagem?: string
    status?: number
    arquivo?: any
}

interface UploadResult {
    success: boolean
    file: IUploadedFile | null
}

const UploadDropDown: React.FC<IUploadDropDownProps> = ({
    uploadedFiles,
    setUploadedFiles,
    opcaoSelecionada,
    setOpcaoSelecionada,
    updateChips,
    handleMessageSuccess,
    handleMessageErro,
    onSelectFolder,
    saveNewFolder,
    profile,
    setTrasitionFolderField,
    autoOpenUpload = false,
    onModalStateChange
}) => {
    const {
        isUploadModalExternalCalled,
        setIsUploadModalExternalCalled,
        filesInUpload,
        setFilesInUpload,
        filesInPreparing,
        setFilesInPreparing,
        filesInError,
        setFilesInError,
        filesInSuccess,
        setFilesInSuccess
    } = useUploadModal()

    const queryClient = useQueryClient()
    const [youtubeLink, setYoutubeLink] = useState<string>('')
    const [isInvalidLink, setIsInvalidLink] = useState<boolean>(false)
    const [desabledUpload, setDesabledUpload] = useState<boolean>(false)
    const [isDownloading, setIsDownloading] = useState<boolean>(false)
    const [anchorElItem, setAnchorElItem] = useState<HTMLElement | null>(null)
    const [isOpenModalCreateFolder, setIsOpenModalCreateFolder] = useState<boolean>(false)
    const [isOpenModalUploadFile, setIsOpenModalUploadFile] = useState<boolean>(false)
    const [folderName, setFolderName] = useState('')
    const [isInputChange, setIsInputChange] = useState(false)
    const [errorMessage, setErrorMessage] = useState<string>('')

    const [isStatusOpen, setIsStatusOpen] = useState(false)
    const [isGabiUpload, setIsGabiUpload] = useState(false)

    const location = useLocation()
    const navigate = useNavigate()
    const processedKey = 'uploadModal_processed'

    const handleModalVisibilityChange = (isOpen: boolean) => {
        setIsOpenModalUploadFile(isOpen)
        onModalStateChange?.(isOpen)
    }

    useEffect(() => {
        if (!isGabiUpload || !isStatusOpen) return

        const hasActiveUploads = filesInUpload.length > 0 || filesInPreparing.length > 0
        const hasCompletedItems = filesInSuccess.length > 0 || filesInError.length > 0

        if (!hasActiveUploads && hasCompletedItems) {
            const timer = setTimeout(() => {
                setIsStatusOpen(false)

                setFilesInSuccess([])
                setFilesInError([])
                setIsGabiUpload(false)
            }, 2000)

            return () => clearTimeout(timer)
        }
    }, [
        filesInUpload,
        filesInPreparing,
        filesInSuccess,
        filesInError,
        isStatusOpen,
        isGabiUpload,
        setFilesInError,
        setFilesInSuccess
    ])

    useEffect(() => {
        const searchParams = new URLSearchParams(location.search)
        const shouldOpenUpload = searchParams.get('openUpload') === 'true'
        if (shouldOpenUpload && !isOpenModalUploadFile && isUploadModalExternalCalled) {
            setTimeout(() => {
                handleModalVisibilityChange(true)
            }, 50)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [location.search, location.pathname, navigate, isOpenModalUploadFile, isUploadModalExternalCalled])

    useEffect(() => {
        if (!isOpenModalUploadFile) {
            if (isUploadModalExternalCalled) {
                setIsUploadModalExternalCalled(false)
            }
        }
    }, [isOpenModalUploadFile, isUploadModalExternalCalled, setIsUploadModalExternalCalled])

    useEffect(() => {
        if (autoOpenUpload && !isOpenModalUploadFile) {
            setTimeout(() => {
                handleModalVisibilityChange(true)
                handleClearLink()
            }, 100)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [autoOpenUpload, isOpenModalUploadFile])

    useEffect(() => {
        const handleOpenGabiModal = () => {
            setIsGabiUpload(true)
            const firstFolder = uploadedFiles.find(f => f.id && f.id !== '-1')
            if (firstFolder) {
                setOpcaoSelecionada(firstFolder.id)
            }
            handleModalVisibilityChange(true)
            handleClearLink()
        }

        window.addEventListener('openGabiUploadModal', handleOpenGabiModal as EventListener)

        return () => {
            window.removeEventListener('openGabiUploadModal', handleOpenGabiModal as EventListener)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [uploadedFiles])

    const isGabiAgent = () => {
        const location = window.location
        return location.pathname.includes('gabi') && location.search.includes('tab=files')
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
            !isTitleValid(folderName ?? '') ||
            !isTitleLengthValid(folderName ?? '') ||
            !isTitleTrimmedValid(folderName ?? '')
        )
    }

    const handleTitleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const nome = e.target.value
        setFolderName(nome)
        if (nome.length === MAX_TITLE_LENGTH) {
            setErrorMessage(`Máximo permitido de ${MAX_TITLE_LENGTH} caracteres.`)
        } else {
            setErrorMessage('')
        }

        setIsInputChange(nome !== (folderName ?? ''))
    }

    const handleCloseItem = event => {
        event.stopPropagation()
        setAnchorElItem(null)
    }

    const { mutateProcessLink } = useFileUploadMutations({
        onSuccess: handleMessageSuccess,
        onError: handleMessageErro
    })
    const { organizeFolders } = useFolder()

    const sortedFiles = useCallback(files => {
        return files.sort((a, b) => {
            if (a.nome < b.nome) return -1
            if (a.nome > b.nome) return 1
            return 0
        })
    }, [])

    const isValidUrl = (url: string): boolean => {
        return getTipoURL(url) !== TipoUrlEnum.INVALID
    }

    const createFileToUpload = (file: File): IUploadedFile => ({
        file,
        id: file.name,
        nome: file.name,
        size: file.size,
        selected: false,
        uploaded: false,
        error: false,
        progress: 0,
        temp_id: uuidv4()
    })

    const createTempFile = (fileName: string) => ({
        arquivos: null,
        data_criacao: null,
        id: null,
        id_pasta_pai: null,
        nome: fileName,
        nome_blob: null,
        progress: 0,
        selected: !isGabiAgent(),
        st_arquivo: null,
        st_removido: null,
        status: null,
        tamanho: null,
        tipo_midia: null,
        uploaded: false,
        usuario: null,
        show: true
    })

    const setUploadInProgress = (folderId: string, status: boolean) => {
        if (!status) {
            const foldersUpdated = uploadedFiles.map(folder => ({
                ...folder,
                upload: folder.id === folderId ? status : folder.upload
            }))
            onSelectFolder(foldersUpdated)
        }
    }

    const handleUploadSuccess = (response: any, fileTemp: any, folderUpdated: any) => {
        const { arquivo } = response.data
        setFilesInPreparing(prev => prev.filter(file => file.nome !== arquivo.nome))

        Object.assign(fileTemp, {
            id: arquivo.id,
            data_criacao: arquivo.data_criacao,
            id_pasta_pai: arquivo.id_pasta_pai,
            nome: arquivo.nome,
            nome_blob: arquivo.nome_blob,
            progress: 100,
            selected: !isGabiAgent(),
            st_arquivo: arquivo.st_arquivo,
            st_removido: arquivo.st_removido,
            status: arquivo.status,
            tamanho: arquivo.tamanho,
            tipo_midia: arquivo.tipo_midia,
            uploaded: true,
            usuario: arquivo.usuario
        })

        folderUpdated.arquivos.push(fileTemp)
        folderUpdated.arquivos = sortedFiles(folderUpdated.arquivos)

        const updatedFolders = uploadedFiles.map(folder =>
            folder.id === folderUpdated.id ? { ...folderUpdated, upload: false, open: true, selected: true } : folder
        )

        updateChips(updatedFolders)
        const orgFolders = organizeFolders(updatedFolders)
        setUploadedFiles(orgFolders)
        setUploadInProgress(folderUpdated.id, false)

        if (isGabiUpload) {
            queryClient.invalidateQueries({ queryKey: ['listFolders'] })
        } else {
            queryClient.setQueryData(['listFolders'], orgFolders)
        }

        return arquivo
    }

    const findAndRemoveErroredFile = (
        prev: IUploadedFile[],
        fileName: string
    ): { erroredFile: IUploadedFile | undefined; remaining: IUploadedFile[] } => {
        const erroredFile = prev.find(file => file.nome === fileName)
        const remaining = prev.filter(file => file.nome !== fileName)
        return { erroredFile, remaining }
    }

    const handleUploadError = async (error: AxiosError<ErrorResponse>, fileName: string): Promise<any> => {
        let erroredFile: any = null

        await new Promise<void>(resolve => {
            setFilesInPreparing(prev => {
                const result = findAndRemoveErroredFile(prev, fileName)
                erroredFile = result.erroredFile
                resolve()
                return result.remaining
            })
        })

        if (erroredFile) {
            if (error.response?.data?.mensagem?.toLowerCase().includes('já existe no destino com o nome')) {
                erroredFile.msgError = 'Já existe um arquivo com esse nome nesta pasta'
            } else if (
                error.response?.data?.mensagem
                    ?.toLowerCase()
                    .includes('erro ao sumarizar o documento: nenhum texto foi encontrado no documento')
            ) {
                erroredFile.msgError = 'Nenhum texto foi encontrado no documento'
            } else {
                erroredFile.msgError = 'Erro ao realizar upload!'
            }
        }

        return erroredFile
    }

    const processUpload = async (fileToUpload: IUploadedFile): Promise<any> => {
        const data = new FormData()
        data.append('arquivo', fileToUpload.file)
        return await uploadFileToAnalysis(opcaoSelecionada, fileToUpload.temp_id!, data, updateFile)
    }

    const handleSingleUpload = async (file: File, folderUpdated: any): Promise<UploadResult> => {
        const fileName = removeParenteses(file.name)
        const updatedFile = new File([file], fileName, { type: file.type })
        const fileToUpload = createFileToUpload(updatedFile)
        const fileTemp = createTempFile(updatedFile.name)

        setFilesInUpload(prev => [...prev, fileToUpload])

        try {
            const response = await processUpload(fileToUpload)
            if (response.data?.status === 1) {
                handleUploadSuccess(response, fileTemp, folderUpdated)
                return { success: true, file: fileToUpload }
            }
        } catch (error) {
            folderUpdated.arquivos = folderUpdated.arquivos.filter(file => file !== fileTemp)
            if (error instanceof AxiosError) {
                const errorFile = await handleUploadError(error, file.name)
                if (errorFile) return { success: false, file: errorFile }
            }
        }
        return { success: false, file: null }
    }

    function removeParenteses(text: string) {
        let result = ''
        let openParens = 0

        for (const char of text) {
            if (char === '(') {
                openParens++
            } else if (char === ')') {
                if (openParens > 0) {
                    openParens--
                }
            } else if (openParens === 0) {
                result += char
            }
        }
        return result.trim()
    }

    const getUploadMessage = (count: number, folderName: string, isError = false): string => {
        if (isError) {
            return 'Não foi possível realizar o carregamento: já existe um arquivo com esse nome nesta pasta. Renomeie-o e tente novamente.'
        }

        return count === 1
            ? `Upload bem sucedido: arquivo foi carregado na pasta ${folderName}`
            : `Upload bem sucedido: ${count} arquivos foram carregados na pasta ${folderName}`
    }

    const updateUploadStates = (successFiles: IUploadedFile[], errorFiles: any[], folderName: string): void => {
        if (successFiles.length) {
            setFilesInSuccess(prev => [...prev, ...successFiles])
            handleMessageSuccess(getUploadMessage(successFiles.length, folderName), true)
            setTimeout(() => handleMessageSuccess('', false), 6000)
        }

        if (errorFiles.length) {
            setFilesInError(prev => [...prev, ...errorFiles])
            handleMessageErro(getUploadMessage(errorFiles.length, folderName, true), true)
        }
    }

    const uploadFileModal = async (files: File[]): Promise<void> => {
        let folderUpdated = uploadedFiles.find(folder => `${folder.id}` === opcaoSelecionada.toString())

        if (!folderUpdated && opcaoSelecionada.toString() === '-1') {
            folderUpdated = { id: '-1', nome: 'Arquivos gerais', arquivos: [] }
        }

        if (!folderUpdated) {
            handleMessageErro('Pasta de destino não encontrada.')
            return
        }

        if (folderUpdated.id !== '-1') {
            folderUpdated.open = true
            folderUpdated.selected = true
        }

        if (isGabiUpload) {
            setFilesInUpload([])
            setFilesInPreparing([])
            setFilesInSuccess([])
            setFilesInError([])

            setIsStatusOpen(true)

            setTimeout(() => handleModalVisibilityChange(false), 100)
        }

        setUploadInProgress(opcaoSelecionada, true)

        const results = await Promise.all(
            files.map(file => {
                if (file.type === typeLink) {
                    const fileConvert = convertFileToIUploadedFile(file)
                    return handleLinkModalSubmit(fileConvert).then(() => ({ success: true, file: fileConvert }))
                } else {
                    return handleSingleUpload(file, folderUpdated)
                }
            })
        )

        const successFiles = results
            .filter(r => r.success && !r.file?.url)
            .map(r => r.file!)
            .filter(Boolean)
        const errorFiles = results.filter(r => !r.success && !r.file?.url).map(r => r.file!)

        updateUploadStates(successFiles, errorFiles, folderUpdated.nome)

        if (!isGabiUpload) {
            handleModalVisibilityChange(false)
        }
    }

    const updateFileProgress = (prev: IUploadedFile[], id: string, data: any) => {
        return prev.map(file => (file.temp_id === id ? { ...file, ...data } : file))
    }

    const filterNewFiles = (completedFiles: IUploadedFile[], existingFiles: IUploadedFile[]) => {
        return completedFiles.filter(file => !existingFiles.some(p => p.temp_id === file.temp_id))
    }

    const separateCompletedFiles = (
        updatedFiles: IUploadedFile[],
        setFilesInPreparing: React.Dispatch<React.SetStateAction<IUploadedFile[]>>
    ) => {
        const completedFiles = updatedFiles.filter(file => file.progress === 100)

        setFilesInPreparing(prev => {
            const newFiles = filterNewFiles(completedFiles, prev)
            return [...prev, ...newFiles]
        })

        return updatedFiles.filter(file => file.progress !== 100)
    }

    const updateFile = (id: string, data: any): void => {
        setFilesInUpload(prev => {
            const updatedFiles = updateFileProgress(prev, id, data)
            return separateCompletedFiles(updatedFiles, setFilesInPreparing)
        })
    }

    const createErrorFilesList = (prev: any[], messageError: { error: string; filesName: string[] }) => {
        const newErrorFiles = messageError.filesName
            .filter(fileName => !prev.some(p => p.nome === fileName))
            .map(fileName => ({ nome: fileName, msgError: messageError.error }))

        return [...prev, ...newErrorFiles]
    }

    const errorFiles = (messageError: { error: string; filesName: string[] }): void => {
        setFilesInError(prev => createErrorFilesList(prev, messageError))
    }

    const errorFilesForModal = (messageError: { error: string; filesName: string[] }): void => {
        if (!isGabiAgent() && !profile?.perfilDev) {
            errorFiles(messageError)
        }
    }

    const handleFolderField = () => {
        setTrasitionFolderField(true)
        setDesabledUpload(true)
    }

    const handleLinkChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        const newValue = event.target.value
        setYoutubeLink(newValue)

        if (newValue.trim()) {
            setIsInvalidLink(!isValidUrl(newValue))
        } else {
            setIsInvalidLink(false)
        }
    }

    const uploadURL = (arquivo: IUploadedFile) => {
        const folderUpdated = uploadedFiles.find(folder => `${folder.id}` === opcaoSelecionada.toString())
        if (folderUpdated) {
            folderUpdated.show = true
            folderUpdated.arquivos.push({
                ...arquivo,
                selected: !isGabiAgent()
            })
            folderUpdated.arquivos = sortedFiles(folderUpdated.arquivos)
            const updatedFolders = uploadedFiles.map(folder =>
                folder.id === folderUpdated.id
                    ? { ...folderUpdated, upload: false, open: true, selected: true }
                    : folder
            )
            updateChips(updatedFolders)
            const orgFolders = organizeFolders(updatedFolders)
            setUploadedFiles(orgFolders)
            if (isGabiUpload) {
                queryClient.invalidateQueries({ queryKey: ['listFolders'] })
            } else {
                queryClient.setQueryData(['listFolders'], orgFolders)
            }
        }
    }

    const convertFileToIUploadedFile = (file: File) => {
        const tempId = `${getPrefixoUrl(file.name)}-${Date.now()}`
        return {
            id: tempId,
            temp_id: tempId,
            nome: `${file.name}`,
            file: new Blob([]),
            size: 0,
            progress: 0,
            uploaded: false,
            error: false,
            selected: false,
            url: file.type === typeLink ? file.name : undefined
        } as IUploadedFile
    }

    const updateLinkProgress = (prev: IUploadedFile[], tempId: string) => {
        return prev.map(file =>
            file.temp_id === tempId ? { ...file, progress: Math.min((file.progress ?? 0) + 10, 100) } : file
        )
    }

    const handleLinkModalSubmit = async (fileUrl: IUploadedFile) => {
        const tempId = fileUrl.temp_id!

        setFilesInUpload(prev => [...prev, fileUrl])

        const progressIntervalParaLink = setInterval(() => {
            setFilesInUpload(prev => updateLinkProgress(prev, tempId))
        }, 250)

        try {
            const rs = await mutateProcessLink.mutateAsync({
                folderId: opcaoSelecionada,
                link: fileUrl.nome
            })

            clearInterval(progressIntervalParaLink)
            setFilesInUpload(prev => prev.filter(f => f.temp_id !== tempId))
            setFilesInPreparing(prev => [...prev, { ...fileUrl, progress: 100 }])
            await new Promise(resolve => setTimeout(resolve, 6000))
            setFilesInPreparing(prev => prev.filter(f => f.temp_id !== tempId))
            setFilesInSuccess(prev => [...prev, { ...fileUrl, uploaded: true }])
            uploadURL(rs.data.arquivo)
            setYoutubeLink('')
            setIsInvalidLink(false)
            setIsDownloading(() => false)
        } catch (error) {
            clearInterval(progressIntervalParaLink)
            setFilesInUpload(prev => prev.filter(f => f.temp_id !== tempId))
            setFilesInPreparing(prev => prev.filter(f => f.temp_id !== tempId))
            setFilesInError(prev => [...prev, { nome: fileUrl.nome, msgError: getErrorMessage(error) }])
            setYoutubeLink('')
            setIsDownloading(() => false)
        }
    }

    const getErrorMessage = (error: unknown): string => {
        if (error instanceof AxiosError) {
            return error.response?.data?.mensagem.replace('Erro ao realizar o processamento da URL: ', '').trim()
        } else {
            return 'Erro ao processar o link'
        }
    }

    const handleClearLink = () => {
        setYoutubeLink('')
        setIsInvalidLink(false)
    }

    const handleCreateAndCloseModal = () => {
        if (
            isTitleValid(folderName ?? '') &&
            isTitleTrimmedValid(folderName ?? '') &&
            isTitleLengthValid(folderName ?? '')
        ) {
            saveNewFolder(folderName)
            setFolderName('')
            setIsInputChange(false)
            setErrorMessage('')
            setIsOpenModalCreateFolder(false)
        }
    }

    const handleCreateFolder = () => {
        if (folderName) {
            saveNewFolder(folderName)
        }
    }

    const handleClickItem = event => {
        event.stopPropagation()
        setAnchorElItem(event.currentTarget)
    }

    const openModalCreateFolder = () => {
        setIsOpenModalCreateFolder(true)
        setFolderName('')
        setIsInputChange(false)
        setErrorMessage('')
        setAnchorElItem(null)
    }

    const handleCloseCreateFolderModal = () => {
        setIsOpenModalCreateFolder(false)
        setFolderName('')
        setIsInputChange(false)
        setErrorMessage('')
    }

    const openModalUploadFile = () => {
        sessionStorage.removeItem(processedKey)
        setIsOpenModalUploadFile(true)
        handleClearLink()
        setAnchorElItem(null)
    }

    return (
        <Box
            className='new-file-upload__box-dropzone'
            data-testid='upload-dropdown'>
            <DialogGeneric
                open={isOpenModalCreateFolder}
                onClose={handleCloseCreateFolderModal}
                onCancel={handleCloseCreateFolderModal}
                onConfirm={handleCreateAndCloseModal}
                titulo={formatMessage('label.criarPasta')}
                conteudoAsReactNode={
                    <TextFieldUnio
                        size='medium'
                        placeholder='Digite o nome da pasta'
                        value={folderName}
                        onChange={handleTitleChange}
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
                                    borderColor: '#E63737',
                                    fontSize: '14px'
                                }
                            }
                        }}
                    />
                }
                confirmText='Confirmar'
                cancelText='Cancelar'
                isDisabled={isButtonDisabled()}
            />

            <UploadFileModal
                openModalUpdateFile={isOpenModalUploadFile}
                handleOpenModal={handleModalVisibilityChange}
                folders={uploadedFiles}
                opcaoSelecionada={opcaoSelecionada}
                setOpcaoSelecionada={setOpcaoSelecionada}
                handleFolderField={handleFolderField}
                desabledUpload={desabledUpload}
                errorFiles={errorFilesForModal}
                uploadFile={uploadFileModal}
                handleLinkChange={handleLinkChange}
                isDownloading={isDownloading}
                youtubeLink={youtubeLink}
                isInvalidLink={isInvalidLink}
                handleClearLink={handleClearLink}
                handleLinkSubmit={handleLinkModalSubmit}
                handleCreateFolder={handleCreateFolder}
                folderName={folderName}
                setFolderName={setFolderName}
                setIsDownloading={setIsDownloading}
                setIsInvalidLink={setIsInvalidLink}
                setYoutubeLink={setYoutubeLink}
                profile={profile}
            />

            <Tooltip
                title={formatMessage('label.novo')}
                placement='right-start'
                arrow>
                <Box className='upload-drop-down__box-button'>
                    <ButtonUnio
                        variant='outlined'
                        size='small'
                        data-testid='criar-carregar'
                        className='upload-drop-down__button-upload'
                        disableElevation
                        disabled={false}
                        onClick={handleClickItem}>
                        <span className={anchorElItem ? 'icon-chevron-up' : 'icon-chevron-down'} />
                        {formatMessage('label.novo')}
                    </ButtonUnio>
                </Box>
            </Tooltip>

            <Menu
                anchorEl={anchorElItem}
                data-testid='menu-button'
                open={Boolean(anchorElItem)}
                onClose={handleCloseItem}
                anchorOrigin={{
                    vertical: 'top',
                    horizontal: 'right'
                }}
                transformOrigin={{
                    vertical: 'top',
                    horizontal: 'left'
                }}>
                <MenuItem
                    onClick={openModalCreateFolder}
                    data-testid={'button-folder'}
                    className='chat-actions__icone-deletar'>
                    <Box className='chat-actions__box-acoes'>
                        <span className='icon-folder' />
                        <Typography className='chat-actions__texto'>{formatMessage('label.criarPasta')}</Typography>
                    </Box>
                </MenuItem>

                <Divider variant='middle' />

                <MenuItem
                    onClick={openModalUploadFile}
                    data-testid={'button-upload'}
                    className='chat-actions__icone-deletar'>
                    <Box className='chat-actions__box-acoes'>
                        <span
                            className='icon-upload'
                            aria-hidden='true'
                        />
                        <Typography className='chat-actions__texto'>{formatMessage('label.uploadArquivos')}</Typography>
                    </Box>
                </MenuItem>
            </Menu>

            {!isGabiUpload && (
                <UploadStatus
                    filesInUpload={filesInUpload}
                    filesInPreparing={filesInPreparing}
                    filesInError={filesInError}
                    filesInSuccess={filesInSuccess}
                    removeErrorMessage={(fileName: string) =>
                        setFilesInError(prev => prev.filter(f => f.nome !== fileName))
                    }
                    removeSuccessMessage={(fileName: string) =>
                        setFilesInSuccess(prev => prev.filter(f => f.nome !== fileName))
                    }
                />
            )}

            <DialogGeneric
                open={isStatusOpen}
                onClose={() => setIsStatusOpen(false)}
                titulo='Status do Upload'
                confirmText='Fechar'
                onConfirm={() => setIsStatusOpen(false)}
                showCancelButton={false}
                conteudoAsReactNode={
                    <UploadStatus
                        filesInUpload={filesInUpload}
                        filesInPreparing={filesInPreparing}
                        filesInError={filesInError}
                        filesInSuccess={filesInSuccess}
                        removeErrorMessage={(fileName: string) =>
                            setFilesInError(prev => prev.filter(f => f.nome !== fileName))
                        }
                        removeSuccessMessage={(fileName: string) =>
                            setFilesInSuccess(prev => prev.filter(f => f.nome !== fileName))
                        }
                    />
                }
            />
        </Box>
    )
}

export default UploadDropDown
