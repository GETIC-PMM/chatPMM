import { useState, useEffect, useRef, useCallback } from 'react'
import { v4 as uuidv4 } from 'uuid'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'

import { IGabiState, IGabiActions, IMessage, IAudioVideoFile, IFile } from '../types/GabiTypes'
import { IChat } from '../../../../infrastructure/utils/types'
import { AgentModel } from '../../../../shared/interfaces/AgentModel'
import { ISelectedFiles } from '../../../../shared/interfaces/SelectedFiles'
import { IFolder } from '../../../../shared/interfaces/Folder'
import { useUpload } from '../../../../hooks/useUpload'
import { useFileDownload } from '../../../../hooks/useFileDownload'
import { useScrollUtil } from '../../utils/scroll_util'
import useChat from '../../../../hooks/useChat'
import { isAudioOrVideoFile, groupFilesByFolder } from '../utils/GabiUtils'
import { listFilesByIds } from '../../../../infrastructure/api'
import { GabiService } from '../services/GabiService'
import { GabiProcessor } from '../processors/ProcessGabi'
import { useAlert } from '../../../../context/AlertContext'

export const useGabiState = (
    activeChat: IChat | null,
    onInitNewChat: (newChat: IChat) => void,
    updateChatStream?: (chat: IChat) => void
) => {
    const navigate = useNavigate()
    const queryClient = useQueryClient()
    const { uploadedFiles } = useUpload()
    const { alerts, handleAlert } = useAlert()
    const alerta = alerts[0]
    const { downloadSingleFile } = useFileDownload()
    const chatHandler = useChat()

    // Estados principais
    const [messages, setMessages] = useState<IMessage[]>([])
    const [fileType, setFileType] = useState<string>('')
    const [selectedFile, setSelectedFile] = useState<IAudioVideoFile | null>(null)
    const [inputBoxOn, setInputBoxOnInternal] = useState<boolean>(false)
    const [selectedAgent, setSelectedAgent] = useState<AgentModel>({
        labelAgente: 'Agente',
        valueAgente: 'gabi',
        selected: true,
        disabled: false,
        quebraGelo: [],
        autor: 'Sistema',
        descricao: '',
        icon: 'icon-AgentesIA',
        instrucoes: ''
    })
    const [availableFiles, setAvailableFiles] = useState<IAudioVideoFile[]>([])
    const [groupedFiles, setGroupedFiles] = useState<{ [key: string]: IAudioVideoFile[] }>({})
    const [filesSelected, setFilesSelected] = useState<ISelectedFiles[]>([])
    const [chatId, setChatId] = useState<string | undefined>(undefined)
    const [chat, setChat] = useState<IChat | null>(null)
    const [isModelLocked, setIsModelLocked] = useState(false)
    const [titleAlertModal, setTitleAlertModal] = useState<string>('')
    const [messageAlertModal, setMessageAlertModal] = useState<string>('')
    const [openAlertModal, setOpenAlertModal] = useState<boolean>(false)
    const [controller, setController] = useState<AbortController | null>(null)
    const [responseMap, setResponseMap] = useState<{ [key: string]: any[] }>({})
    const [streamRunning, setStreamRunningInternal] = useState<boolean | null>(null)
    const [isDownloading, setIsDownloading] = useState<boolean>(false)
    const [isSelectedFileDisabled, setIsSelectedFileDisabled] = useState<boolean>(false)
    const [pendingFileIds, setPendingFileIds] = useState<string[]>([])
    const [promptSistema, setPromptSistema] = useState<string | undefined>(undefined)
    const [temperatureChat, setTemperatureChat] = useState<number>(0)
    const [contextualizationChat, setContextualizationChat] = useState<number>(15)

    const textareaRef = useRef<HTMLTextAreaElement>(null)
    const foldersRef = useRef<IFolder[]>([])
    const scrollArea = useRef<HTMLDivElement>(null)
    const hasScrolledUpOnce = useRef(false)
    const previousFileIdsRef = useRef<Set<string>>(new Set())
    const isInitialLoadRef = useRef<boolean>(true)

    const [resetKey] = useState(uuidv4())

    const { shouldScrollToBottom, handleScroll, handleArrow, botaoSetaRef, dividerRef } = useScrollUtil(
        scrollArea,
        hasScrolledUpOnce
    )

    const gabiService = new GabiService(queryClient)

    const setInputBoxOn = useCallback((value: React.SetStateAction<boolean>) => {
        setInputBoxOnInternal(value)
    }, [])

    const setStreamRunning = useCallback((value: React.SetStateAction<boolean | null>) => {
        setStreamRunningInternal(value)
    }, [])

    const state: IGabiState = {
        messages,
        fileType,
        selectedFile,
        inputBoxOn,
        selectedAgent,
        availableFiles,
        groupedFiles,
        filesSelected,
        chatId,
        chat,
        isModelLocked,
        titleAlertModal,
        messageAlertModal,
        openAlertModal,
        controller,
        responseMap,
        streamRunning,
        isDownloading,
        isSelectedFileDisabled,
        promptSistema,
        temperatureChat,
        contextualizationChat
    }

    const actions: IGabiActions = {
        setMessages,
        setFileType,
        setSelectedFile,
        setInputBoxOn,
        setSelectedAgent,
        setAvailableFiles,
        setGroupedFiles,
        setFilesSelected,
        setChatId,
        setChat,
        setIsModelLocked,
        setTitleAlertModal,
        setMessageAlertModal,
        setOpenAlertModal,
        setController,
        setResponseMap,
        setStreamRunning,
        setIsDownloading,
        setIsSelectedFileDisabled,
        setPromptSistema,
        setTemperatureChat,
        setContextualizationChat
    }

    const handleAlertForProcessor = (type?: string, message?: string) => {
        if (type && message) {
            handleAlert(type as any, message)
        }
    }

    const gabiProcessor = new GabiProcessor(
        state,
        actions,
        updateChatStream,
        shouldScrollToBottom,
        handleAlertForProcessor,
        onInitNewChat
    )

    const handleMessageErro = (message: string) => handleAlert('error', message)

    useEffect(() => {
        if (!activeChat && messages.length === 0) {
            isInitialLoadRef.current = true
        }
    }, [activeChat, messages.length])

    useEffect(() => {
        const audioVideoFiles: IAudioVideoFile[] = []
        const newPendingIds: string[] = []

        if (uploadedFiles && uploadedFiles.length > 0) {
            uploadedFiles.forEach((folder: IFolder) => {
                if (folder.arquivos && folder.arquivos.length > 0) {
                    folder.arquivos.forEach((file: IFile) => {
                        const isAudioVideo = isAudioOrVideoFile(file)

                        if (isAudioVideo) {
                            if (!file.status || file.status === 'PRONTO') {
                                audioVideoFiles.push({
                                    id: file.id ?? `temp-${uuidv4()}`,
                                    name: file.nome ?? '',
                                    folder: folder.nome,
                                    folderId: folder.id,
                                    file: file
                                })
                            } else if (file.id) {
                                newPendingIds.push(file.id)
                            }
                        }
                    })
                }
            })
        }

        setPendingFileIds(newPendingIds)

        const currentFileIds = new Set(audioVideoFiles.map(f => f.id))
        const newFiles = audioVideoFiles.filter(file => !previousFileIdsRef.current.has(file.id))

        if (isInitialLoadRef.current) {
            if ((previousFileIdsRef.current.size > 0 && newFiles.length > 0) || messages.length > 0) {
                isInitialLoadRef.current = false
            }
        }

        if (newFiles.length > 0 && !selectedFile && !isInitialLoadRef.current) {
            const newFile = newFiles[0]
            if (newFile) {
                setSelectedFile(newFile)
            }
        }

        previousFileIdsRef.current = currentFileIds

        setAvailableFiles(audioVideoFiles)
        setGroupedFiles(groupFilesByFolder(audioVideoFiles))
    }, [uploadedFiles, availableFiles.length, selectedFile, messages.length])

    useEffect(() => {
        const testeExistenciaAta = chat?.mensagens?.some(msg => msg.codigo?.endsWith('_ata'))

        let constTesteFluxo: boolean | null = null
        const testeFluxoReuniao = chat?.mensagens?.some(msg => msg.conteudo.includes('Reunião'))

        if (testeFluxoReuniao) {
            constTesteFluxo = testeExistenciaAta ? chat && !streamRunning : false
        } else {
            constTesteFluxo = !!(chat?.id && !streamRunning)
        }

        if (constTesteFluxo) {
            setInputBoxOn(() => true)
        }
    }, [activeChat, activeChat?.mensagens, chat, chat?.mensagens, streamRunning, responseMap, alerta, setInputBoxOn])

    useEffect(() => {
        if ((!activeChat?.id && !chat?.id) || streamRunning) {
            setInputBoxOn(() => false)
        }
    }, [activeChat?.id, chat?.id, setInputBoxOn, streamRunning])

    useEffect(() => {
        if (activeChat?.id && activeChat.mensagens.length > 0) {
            if (!chatId || chatId !== activeChat.id) {
                const mensagensFiltradas = activeChat.mensagens.filter(msg => msg.papel !== 'SYSTEM')
                const novoFileTypeValue = activeChat.mensagens[1]?.conteudo
                const fileIdFromChat = activeChat.mensagens[1]?.arquivos_selecionados_prontos![0] ?? ''

                const fileFromAvailableFiles = availableFiles.find(f => f.id === fileIdFromChat)

                if (fileFromAvailableFiles) {
                    setSelectedFile(() => fileFromAvailableFiles)
                } else {
                    setSelectedFile(
                        () =>
                            ({
                                id: fileIdFromChat,
                                name: '',
                                folder: '',
                                folderId: '',
                                file: {
                                    id: fileIdFromChat
                                } as IFile
                            } as IAudioVideoFile)
                    )
                }

                setChatId(() => activeChat.id)
                setChat(() => ({ ...activeChat, mensagens: mensagensFiltradas }))
                setMessages(() => mensagensFiltradas)
                setFileType(() => novoFileTypeValue)
            } else if (!streamRunning && messages.length === 0) {
                setFileType('')
                setInputBoxOn(() => false)
                setSelectedFile(null)
            }
        }
    }, [activeChat, chatId, messages.length, setInputBoxOn, streamRunning, availableFiles])

    useQuery({
        queryKey: ['gabi-pending-files', pendingFileIds],
        queryFn: () => listFilesByIds(pendingFileIds),
        enabled: pendingFileIds.length > 0,
        refetchInterval: 5000,
        onSuccess: (data: any) => {
            const hasPronto = data?.arquivos?.some((arq: any) => arq.status === 'PRONTO')
            if (hasPronto) {
                queryClient.invalidateQueries({ queryKey: ['listFolders'] })
            }
        }
    })

    return {
        state,
        actions,
        textareaRef,
        foldersRef,
        scrollArea,
        hasScrolledUpOnce,
        resetKey,
        shouldScrollToBottom,
        handleScroll,
        handleArrow,
        botaoSetaRef,
        dividerRef,
        gabiService,
        gabiProcessor,
        handleMessageErro,
        chatHandler,
        downloadSingleFile,
        navigate,
        alerta,
        handleAlert
    }
}
