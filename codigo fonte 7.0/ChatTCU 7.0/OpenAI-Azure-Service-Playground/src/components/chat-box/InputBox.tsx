import {
    atualizaBasesConhecimentosSelecionadoNoCache,
    getBasesConhecimentosByValue
} from '../sidebar/history/BasesConhecimentosAccordion'
import {
    Box,
    Divider,
    IconButton,
    ListItem,
    ListItemIcon,
    TextField,
    Tooltip,
    Typography,
    Menu,
    MenuItem
} from '@mui/material'
import { useNextStep } from 'nextstepjs'
import React, { useCallback, useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { useAlert } from 'src/context/AlertContext'
import { usePromptContext } from 'src/context/PromptContext'
import { usePromptUIContext } from 'src/context/PromptUIContext'
import { formatMessage } from 'src/locales/intlHelper'

import { useQueryClient } from '@tanstack/react-query'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemText from '@mui/material/ListItemText'

import { IChat, IMessageHistory } from '../../infrastructure/utils/types'
import { isLocalhost } from '../../infrastructure/utils/util'
import { IFolder } from '../../shared/interfaces/Folder'
import { ISelectedFiles } from '../../shared/interfaces/SelectedFiles'
import PromptContent from '../sidebar/prompts/prompt-content/PromptContent'
import { IUserInfo } from '../../hooks/useUserInfo'
import { sendStopChatProcess } from '../../infrastructure/api'
import CounterWords from '../counter-words/CounterWords'
import DialogTemperature from '../dialog-temperature/DialogTemperature'
import GenericDrawer from '../GenericDrawer/GenericDrawer'
import RealtimeWrapper from '../GenericDrawer/RealtimeWrapper'
import UploadWrapper from '../GenericDrawer/UploadWrapper'
import InputImage from '../image_usage/InputImage'
import ThumbnailImageInputBox from '../image_usage/ThumbnailImageInputBox'
import If from '../operator/if'
import SelectModelChat from '../select_model_chat/SelectModelChat'
import SelectKnowledgeBase from '../select-knowledge-base/SelectKnowledgeBase'
import InputFiles from './InputFiles'

import './InputBox.scss'
import { usePreferences } from 'src/hooks/usePreferences'

const getFilesFromMessage = (message: IMessageHistory | undefined, folders: IFolder[] | null): ISelectedFiles[] => {
    const arquivos = message?.arquivos_selecionados_prontos
    const result: ISelectedFiles[] = []
    if (!arquivos || !folders) return result

    for (const arquivo of arquivos) {
        const folder = folders.find(f => f.arquivos.some(file => file.id === arquivo))
        if (!folder) continue
        const fileFound = folder.arquivos.find(file => file.id === arquivo)
        if (!fileFound) continue
        result.push({ folder_name: folder.nome, selected_files: [fileFound] })
    }
    return result
}

const areAllFilesReady = (filesSelected: ISelectedFiles[]): boolean => {
    return filesSelected.every(folder => folder.selected_files.every(file => file.status === 'PRONTO'))
}

export interface IInputBoxProps {
    filesSelected: ISelectedFiles[]
    setFilesSelected: any
    chat: IChat | null
    setChat: React.Dispatch<React.SetStateAction<IChat | null>>
    activeChat: IChat | null
    chatHandler: any
    textareaRef: React.RefObject<HTMLTextAreaElement>
    foldersRef: React.MutableRefObject<IFolder[]>
    submitChatMessage: (manualPrompt?: string, images?: string[]) => Promise<void>
    setUpdatedFoldersFromChipsActions: any
    profile: IUserInfo
    abortStream: any
    selectedAgent: AgentModel | undefined
    setSelectedAgent: (agent: AgentModel | undefined) => void
    isSharedChat?: boolean
    isModelLocked?: boolean
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
    isChatLoading?: boolean
    getSelectedModelFromActiveChat?: () => string | undefined
    toClearImages?: boolean
    toClearLLMSettings?: boolean
    setPromptSistema: React.Dispatch<React.SetStateAction<string | undefined>>
    temperatureChat?: number
    contextualizationChat?: number
    setTemperatureChat?: React.Dispatch<React.SetStateAction<number>>
    setContextualizationChat?: React.Dispatch<React.SetStateAction<number>>
    inputBoxOn?: boolean
    updatedFoldersFromChipsActions?: any[]
    streamRunningGabiLegacy?: boolean
    reasoningEnabled?: boolean
    webSearchEnabled?: boolean
    setReasoningEnabled?: React.Dispatch<React.SetStateAction<boolean>>
    setWebSearchEnabled?: React.Dispatch<React.SetStateAction<boolean>>
}

interface AgentModel {
    labelAgente: string
    valueAgente: string | undefined
    selected: boolean
    quebraGelo: string[]
    autor: string
    descricao: string
    icon: any
}

const InputBox: React.FC<IInputBoxProps> = ({
    activeChat,
    chatHandler,
    filesSelected,
    foldersRef,
    chat,
    setChat,
    setFilesSelected,
    submitChatMessage,
    textareaRef,
    setUpdatedFoldersFromChipsActions,
    profile,
    abortStream,
    selectedAgent,
    isSharedChat,
    isChatLoading,
    getSelectedModelFromActiveChat,
    setSelectedAgent,
    isModelLocked,
    setIsModelLocked,
    toClearImages,
    toClearLLMSettings,
    setPromptSistema,
    temperatureChat,
    contextualizationChat,
    setTemperatureChat,
    setContextualizationChat,
    inputBoxOn,
    updatedFoldersFromChipsActions,
    streamRunningGabiLegacy,
    reasoningEnabled,
    webSearchEnabled,
    setReasoningEnabled,
    setWebSearchEnabled
}) => {
    const { handleAlert } = useAlert()
    const { promptContent } = usePromptContext()
    const { promptLibraryDrawerOpen, setPromptLibraryDrawerOpen } = usePromptUIContext()
    const { isNextStepVisible } = useNextStep()
    const [contadorInput, setContadorInput] = useState(0)
    const [showClearButton, setShowClearButton] = useState(false)
    const [maxWords, setMaxWords] = useState(60000)
    const [promptLibraryAnchor, setPromptLibraryAnchor] = useState<HTMLElement | null>(null)
    const [promptLibraryOpen, setPromptLibraryOpen] = useState(false)
    const [attachMenuAnchor, setAttachMenuAnchor] = useState<HTMLElement | null>(null)
    const [drawerOpen, setDrawerOpen] = useState(false)
    const [drawerType, setDrawerType] = useState<'promptLibrary' | 'upload' | 'realtime' | null>(null)

    const audioControlRef = useRef<any>(null)
    const fileInputRef = useRef<HTMLInputElement>(null)

    const queryClient = useQueryClient()
    const { setPromptContent } = usePromptContext()

    const agentesSemEspecialistaEmPrompt = ['gabi']

    const agentesSemDroplistEspecialista = ['gabi']

    const location = useLocation()
    const isGabiAgent = location.pathname.includes('/gabi') || selectedAgent?.valueAgente === 'gabi'

    const [showOptions, setShowOptions] = useState(false)
    const [mentionText, setMentionText] = useState('')

    const [imagesSelected, setImagesSelected] = useState<File[]>([])
    const [base64Images, setBase64Images] = useState<string[]>([])
    const [imageOnInput, setImageOnInput] = useState(false)
    const [imageOnHistory, setImageOnHistory] = useState(false)
    const [openModalTemperature, setOpenModalTemperature] = useState<boolean>(false)
    const textareaRefTemperature = useRef<HTMLTextAreaElement>(null)
    const [systemPrompt, setSystemPrompt] = useState('')
    const [isImageButtonDisabled, setIsImageButtonDisabled] = useState(false)
    const [isExpanded, setIsExpanded] = useState(false)
    const [hasTextContent, setHasTextContent] = useState(false)
    const isIconsDisabled = contadorInput >= maxWords || chat?.isLoading || chat?.isStreamActive
    const { preferences } = usePreferences()

    useEffect(() => {
        setChat(activeChat)
        chatHandler.set(activeChat!)
        handleChatStorage()
        if (isValidChat(activeChat)) {
            setContadorInput(() => chatHandler.getTokens())
            fileMessage(activeChat)
        } else {
            setContadorInput(0)
            setMaxWords(60000)
            setChat(null)
            setFilesSelected([])
        }

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeChat, activeChat?.mensagens])

    // useEffect para garantir que o contadorInput seja atualizado quando o chat for atualizado
    useEffect(() => {
        if (chat?.mensagens) {
            setContadorInput(() => chatHandler.getTokens())
        }
    }, [chatHandler, chat?.mensagens?.length, inputBoxOn, chat])

    useEffect(() => {
        if (promptContent !== undefined && textareaRef.current) {
            textareaRef.current.value = promptContent
            handleChangePrompt(promptContent)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [promptContent, textareaRef])

    // Fecha tudo quando o tour é iniciado
    useEffect(() => {
        if (isNextStepVisible) {
            setDrawerOpen(false)
            setDrawerType(null)
            setOpenModalTemperature(false)
            setAttachMenuAnchor(null)
            setPromptLibraryDrawerOpen(false)
        }
    }, [isNextStepVisible, setPromptLibraryDrawerOpen])

    const isValidChat = (chat: IChat | null): boolean => {
        return !!(chat && Object.keys(chat).length > 0)
    }

    const fileMessage = (activeChat: IChat | null) => {
        const message = lastMessage(activeChat)
        if (message) {
            setFilesSelected(getFilesFromMessage(message, foldersRef.current))
        }
    }

    const lastMessage = (activeChat: IChat | null) => {
        return activeChat?.mensagens[activeChat?.mensagens.length - 1]
    }

    /* Essa função somente se o enter foi pressionado para enviar a mensagem */
    const handleSendMessage = event => {
        if (event.key !== 'Enter' || event.shiftKey) {
            return
        }

        if (canSendMessage()) {
            event.preventDefault()
            const messageContent = textareaRef.current?.value.trim()
            submitChatMessage(messageContent, base64Images).then(() => {
                clearImages()
                setPromptContent('')
            })
        }
        if (textareaRef.current) {
            textareaRef.current.value = ''
        }
    }

    const clearImages = () => {
        setImagesSelected([])
        setBase64Images([])
    }

    const handleMessageByClick = () => {
        if (!verificaArquivosSelecionadosProntos()) {
            handleAlert('info', 'Não foi possível enviar sua mensagem, um ou mais arquivos não estão prontos')
            return
        }
        const messageContent = textareaRef.current?.value.trim()
        submitChatMessage(messageContent, base64Images).then(() => {
            clearImages()
            setPromptContent('')
        })
    }

    const countPalavras = (textoDigitado: string) => {
        const palavras = textoDigitado.trim().split(/\s+/)
        return textoDigitado.trim().length > 0 ? palavras.length : 0
    }

    const filterOptions = () => {
        const cache: AgentModel[] | undefined = queryClient.getQueryData(['basesConhecimentos'])

        return cache?.filter(option => option.labelAgente.toLowerCase().startsWith(mentionText.toLowerCase()))
    }

    const filteredOptions = filterOptions()

    const shouldStripAtSymbol = (text: string, ignorarChamadaEspecialista: boolean): boolean => {
        const isBusyAndNotIgnored = chat?.isLoading || (chat?.isStreamActive && !ignorarChamadaEspecialista)
        return !!isBusyAndNotIgnored && text.endsWith('@')
    }

    const handleChangePrompt = (text: string) => {
        const tokens: number = countPalavras(text)
        const contadorPalavras: number = chatHandler.getTokens() + tokens

        setContadorInput(contadorPalavras)
        setHasTextContent(text.trim().length > 0)

        if (text.trim().length === 0 && isExpanded && !hasSelectedFiles && base64Images.length === 0) {
            setIsExpanded(false)
        }

        // teste para ignorar a chamada de especialista no prompt. Volta true caso o agente atual esteja na lista.
        const ignorarChamadaEspecialista = agentesSemEspecialistaEmPrompt.includes(selectedAgent?.valueAgente ?? '')

        if (contadorPalavras <= maxWords) {
            const sanitizedText = shouldStripAtSymbol(text, ignorarChamadaEspecialista) ? text.slice(0, -1) : text
            setInputValue(sanitizedText, false)
        }
        const lastIndex = text.lastIndexOf('@')
        if (lastIndex !== -1 && !ignorarChamadaEspecialista) {
            const afterAt = text.slice(lastIndex + 1)
            setMentionText(afterAt)
            setShowOptions(true)
        } else {
            setShowOptions(false)
        }
    }

    const handleOpenDrawer = (type: 'promptLibrary' | 'upload' | 'realtime') => {
        setDrawerType(type)
        setDrawerOpen(true)

        if (type === 'promptLibrary') {
            setPromptLibraryDrawerOpen(true)
        }
    }

    const handleCloseDrawer = () => {
        if (drawerType === 'realtime' && audioControlRef.current) {
            audioControlRef.current.cleanup()
        }

        setDrawerOpen(false)

        if (drawerType === 'promptLibrary') {
            setPromptLibraryDrawerOpen(false)
        }

        setTimeout(() => setDrawerType(null), 300)
    }

    const getDrawerTitle = () => {
        if (drawerType === 'promptLibrary') return 'Biblioteca de Prompts'
        if (drawerType === 'upload') return 'Upload de Arquivos'
        if (drawerType === 'realtime') return 'POC - Assistente Virtual Realtime Áudio TCU'
        return ''
    }

    const handleSelect = async (agent: AgentModel) => {
        setShowOptions(false)
        await atualizaBasesConhecimentosSelecionadoNoCache(queryClient, agent)
        setSelectedAgent(agent)
        const text = textareaRef.current?.value.split('@')
        if (text) {
            setInputValue(text[0], false)
        }
    }

    const handleDelete = () => async () => {
        const agentDefault = getBasesConhecimentosByValue(queryClient, null)
        await atualizaBasesConhecimentosSelecionadoNoCache(queryClient, agentDefault)
        setSelectedAgent(agentDefault)
    }

    const handleChatStorage = () => {
        const chatStorage = localStorage.getItem('chat')
        if (chatStorage) {
            const message = JSON.parse(chatStorage)
            if (isPromptToChatLost(message) && !chat?.isLoading) {
                setInputValue(message.conteudo, false)
            }
        }
    }

    const isPromptToChatLost = (message: IMessageHistory) => {
        return (!activeChat && !message.chat_id) || (activeChat && activeChat.id === message.chat_id)
    }

    const handleModelChange = useCallback((newMaxWords: number) => {
        setMaxWords(prev => {
            if (prev !== newMaxWords) {
                return newMaxWords
            }
            return prev
        })
    }, [])

    const verificaArquivosSelecionadosProntos = () => areAllFilesReady(filesSelected)

    const setInputValue = (text: string, trim: boolean) => {
        if (textareaRef.current) {
            textareaRef.current.value = trim ? text.trim() : text
        }
    }

    const canSendMessage = () => {
        const hasText = textareaRef.current?.value.trim() !== ''
        const hasImages = base64Images.length > 0
        const isNotStreaming = !chatHandler.isStreaming()
        const isNotLoading = !chat?.isLoading
        const isWithinWordLimit = contadorInput <= maxWords

        return (hasText || hasImages) && isNotStreaming && isNotLoading && isWithinWordLimit
    }

    const hasSelectedFiles = filesSelected.find(fS => fS.selected_files.length > 0)

    const disabledButton =
        !imageOnInput &&
        (contadorInput >= maxWords || chat?.isLoading || chat?.isStreamActive || !textareaRef.current?.value)
    const handleStopChatProcess = async () => {
        /**
         *  interage com endpoint de stopChatProcess somente em caso de ambientes com disponibilidade de instância do Redis
         *  remover em caso de testes com PUB/SUB com ambiente desenvolvimento local.
         */

        if (isLocalhost()) {
            abortStream()
        } else {
            const data = await sendStopChatProcess(activeChat?.correlacaoChamadaId)
            if (data?.status === 200) {
                abortStream()
            }
        }
    }

    const handleImageSelection = (event: React.ChangeEvent<HTMLInputElement>) => {
        const files = event.target.files
        if (files) {
            const validImages = Array.from(files).filter(file =>
                ['image/jpeg', 'image/png', 'image/gif'].includes(file.type)
            )

            event.target.value = '' // Reset the input value

            setImagesSelected(validImages) // Update imagesSelected state with selected files
        }
    }

    const handleModalOpenTemperature = () => {
        setOpenModalTemperature(true)
    }

    const handleModalCloseTemperature = () => {
        setOpenModalTemperature(false)
    }

    const handleConfirmTemperature = () => {
        setPromptSistema(textareaRefTemperature.current?.value)
        setOpenModalTemperature(false)
    }

    const handleResetTemperature = () => {
        if (textareaRefTemperature.current) {
            textareaRefTemperature.current.value = ''
        }
        setTemperatureChat?.(preferences?.temperature ?? 0)
        setContextualizationChat?.(preferences?.trechos_contextualizacao ?? 15)
        setSystemPrompt(preferences?.prompt_sistema ?? '')
    }

    const handleRemoveImage = (index: number) => {
        setBase64Images(prev => prev.filter((_, i) => i !== index))
        setImagesSelected(prev => prev.filter((_, i) => i !== index))

        if (imagesSelected.length === 1) {
            setImagesSelected([])
            setBase64Images([])
            clearImages()
        }
    }

    useEffect(() => {
        if (toClearImages) {
            clearImages()
        }
    }, [toClearImages])

    useEffect(() => {
        if (toClearLLMSettings) {
            handleResetTemperature()
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [toClearLLMSettings])

    useEffect(() => {
        const verificaImagensNoActiveChat = (chat: IChat | null): boolean => {
            if (!chat) return false
            return chat.mensagens.some(mensagem => Array.isArray(mensagem.imagens) && mensagem.imagens.length > 0)
        }

        const temImagens = verificaImagensNoActiveChat(activeChat)
        setImageOnInput(temImagens)
        setImageOnHistory(temImagens)
    }, [activeChat, setImageOnInput])

    useEffect(() => {
        imagesSelected.length > 0 ? setImageOnInput(true) : setImageOnInput(false)
    }, [imagesSelected])

    const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
        event.preventDefault()

        const files = event.dataTransfer.files
        if (files) {
            const validImages = Array.from(files).filter(file =>
                ['image/jpeg', 'image/png', 'image/gif'].includes(file.type)
            )

            setImagesSelected(prevImages => [...prevImages, ...validImages])
        }
    }

    const handleDragOver = (event: React.DragEvent<HTMLDivElement>) => {
        event.preventDefault()
    }

    const handlePaste = (event: React.ClipboardEvent<HTMLDivElement>) => {
        const items = event.clipboardData.items
        Array.from(items).forEach(item => {
            if (item.type.startsWith('image/')) {
                const file = item.getAsFile()
                if (file) {
                    setImagesSelected(prevImages => [...prevImages, file])
                }
            }
        })
    }
    useEffect(() => {
        setIsImageButtonDisabled(inputBoxOn === false || contadorInput >= maxWords)
    }, [inputBoxOn, contadorInput, maxWords])

    useEffect(() => {
        if (promptLibraryDrawerOpen) {
            setDrawerType('promptLibrary')
            setDrawerOpen(true)
        }
    }, [promptLibraryDrawerOpen])

    useEffect(() => {
        const hasChips = filesSelected.length > 0 && filesSelected.some(f => f.selected_files.length > 0)
        const hasImages = base64Images.length > 0

        if (isExpanded && !hasTextContent && !hasChips && !hasImages) {
            setIsExpanded(false)
        }
    }, [filesSelected, base64Images, hasTextContent, isExpanded])

    const handlePromptLibraryClose = () => {
        setPromptLibraryAnchor(null)
        setPromptLibraryOpen(false)
    }

    const handleAttachMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
        setAttachMenuAnchor(event.currentTarget)
    }

    const handleAttachMenuClose = () => {
        setAttachMenuAnchor(null)
    }

    const handleUploadFromMenu = () => {
        handleAttachMenuClose()
        handleOpenDrawer('upload')
    }

    const handleImageFromMenu = () => {
        handleAttachMenuClose()
        if (fileInputRef.current) {
            fileInputRef.current.click()
        }
    }

    const handleToggleExpand = () => {
        setIsExpanded(prev => !prev)
    }

    // Determina se deve mostrar o ícone de expandir
    const shouldShowExpandIcon = () => {
        const hasText = textareaRef.current?.value.trim() !== ''
        const hasChips = hasSelectedFiles
        const hasImages = base64Images.length > 0

        // Não mostra se tem apenas imagens sem texto
        if (hasImages && !hasText && !hasChips) {
            return false
        }

        // Mostra se tem texto ou chips
        return hasText || hasChips
    }

    const handleCreatePrompt = () => {
        handlePromptLibraryClose()
    }

    const handlePromptSelect = (prompt: any) => {
        if (prompt?.content && textareaRef.current) {
            textareaRef.current.value = prompt.content
            handleChangePrompt(prompt.content)
        }
        handleCloseDrawer()
    }

    const textFieldClassName = `input-box__custom-text-field ${
        isExpanded ? 'input-box__custom-text-field--expanded' : ''
    }`
    const textFieldMinRows = isExpanded && hasTextContent ? 8 : 1
    const textFieldMaxRows = isExpanded && hasTextContent ? 20 : 3
    const expandIconClass = isExpanded ? 'icon-minimize' : 'icon-maximize'
    const selectedModelName = getSelectedModelFromActiveChat ? getSelectedModelFromActiveChat() : ''
    const sendMessengerClass = `SendMessenger ${canSendMessage() ? 'active-icon' : ''} icon-send`
    const isStreamOrLoading = chat?.isLoading || chat?.isStreamActive || streamRunningGabiLegacy
    const isArchiveCondition = activeChat?.arquivado || isSharedChat || isChatLoading || inputBoxOn === false

    const renderFilesOrEmpty = () => {
        if (hasSelectedFiles) {
            return (
                <InputFiles
                    filesSelected={filesSelected}
                    setFilesSelected={setFilesSelected}
                    foldersRef={foldersRef}
                    showClearButton={showClearButton}
                    setShowClearButton={setShowClearButton}
                    setUpdatedFoldersFromChipsActions={setUpdatedFoldersFromChipsActions}
                    onOpenFiles={() => handleOpenDrawer('upload')}
                    isExpanded={isExpanded}
                />
            )
        }
        return <span aria-label='empty' />
    }

    const renderDrawerContent = () => {
        if (drawerType === 'promptLibrary') {
            return (
                <PromptContent
                    profile={profile}
                    onPromptSelect={handlePromptSelect}
                />
            )
        }
        if (drawerType === 'upload') {
            return (
                <UploadWrapper
                    profile={profile}
                    updatedFoldersFromChipsActions={updatedFoldersFromChipsActions ?? []}
                    filesSelected={filesSelected}
                    setFilesSelected={setFilesSelected}
                    setSelectedAgent={setSelectedAgent}
                    selectedAgent={selectedAgent}
                />
            )
        }
        if (drawerType === 'realtime') {
            return <RealtimeWrapper audioControlRef={audioControlRef} />
        }
        return null
    }

    return (
        <Box className='input-box__bloco-input'>
            <Box className='input-box__bloco-input-agente'>
                {showOptions && filesSelected.length === 0 && (
                    <>
                        {filteredOptions?.map(agent => (
                            <ListItem
                                className='input-box__bloco-input-agente-lista'
                                disablePadding
                                key={`input-box-${agent?.valueAgente}`}>
                                <ListItemButton
                                    selected={agent.selected}
                                    className='input-box__bloco-input-agente-lista-item'
                                    onClick={() => handleSelect(agent)}
                                    divider={false}>
                                    <ListItemIcon className='input-box__bloco-input-agente-lista-item-icone'>
                                        <span className={agent.icon} />
                                    </ListItemIcon>
                                    <ListItemText
                                        className='input-box__bloco-input-agente-lista-item-nome'
                                        primary={agent.labelAgente}
                                    />
                                </ListItemButton>
                                <Divider className='menu-aling-box-divisor' />
                            </ListItem>
                        ))}
                    </>
                )}
            </Box>
            <Box className='input-box__message'>
                <TextField
                    inputRef={textareaRef}
                    fullWidth
                    id='fullWidth'
                    className={textFieldClassName}
                    placeholder='Pergunte algo ou faça uma requisição'
                    onKeyDown={event => handleSendMessage(event)}
                    onChange={e => handleChangePrompt(e.target.value)}
                    onPaste={handlePaste}
                    onDrop={handleDrop}
                    onDragOver={handleDragOver}
                    multiline
                    minRows={textFieldMinRows}
                    maxRows={textFieldMaxRows}
                    disabled={contadorInput >= maxWords}
                    inputProps={{
                        'data-testid': 'chat-input'
                    }}
                    InputProps={{
                        endAdornment: shouldShowExpandIcon() ? (
                            <Box className='input-box__expand-icon-container'>
                                <Tooltip
                                    placement='top'
                                    title={isExpanded ? 'Minimizar' : 'Expandir'}
                                    arrow>
                                    <IconButton
                                        className='input-box__expand-icon-button'
                                        size='small'
                                        onClick={handleToggleExpand}
                                        data-testid='expand-button'>
                                        <span className={expandIconClass} />
                                    </IconButton>
                                </Tooltip>
                            </Box>
                        ) : null,
                        startAdornment: (
                            <Box className='input-box__image-container'>
                                <>
                                    <InputImage
                                        images={imagesSelected}
                                        onImagesConverted={setBase64Images}
                                        setBase64Images={setBase64Images}
                                        disabled={isImageButtonDisabled}
                                    />
                                    {base64Images.length > 0 && (
                                        <ThumbnailImageInputBox
                                            images={base64Images}
                                            onRemoveImage={handleRemoveImage}
                                        />
                                    )}
                                </>
                                {renderFilesOrEmpty()}
                                <Box className='input-box__contador'>
                                    <CounterWords
                                        count={contadorInput}
                                        total={maxWords}
                                        modelName={selectedModelName}
                                        onNewChat={() => {
                                            setContadorInput(0)
                                            setMaxWords(60000)
                                        }}
                                    />
                                </Box>
                                <Box className='input-box__icones'>
                                    <If test={!isGabiAgent}>
                                        <If test={!(chat?.isLoading || chat?.isStreamActive)}>
                                            <Tooltip
                                                placement='top'
                                                title='Carregar arquivos e imagens'
                                                arrow>
                                                <Box className='input-box__icon-file'>
                                                    <IconButton
                                                        onClick={handleAttachMenuOpen}
                                                        disabled={isIconsDisabled}
                                                        data-testid='icon-attach-menu'>
                                                        <span className='icon-plus' />
                                                    </IconButton>
                                                </Box>
                                            </Tooltip>

                                            <Tooltip
                                                placement='top'
                                                title='Biblioteca de prompts'
                                                arrow>
                                                <Box className='input-box__icon-file'>
                                                    <IconButton
                                                        onClick={() => handleOpenDrawer('promptLibrary')}
                                                        data-testid='prompt-library-drawer'
                                                        disabled={isIconsDisabled}>
                                                        <span className='icon-ia-agent-library' />
                                                    </IconButton>
                                                </Box>
                                            </Tooltip>

                                            <Tooltip
                                                placement='top'
                                                title={formatMessage('label.configuracoes')}
                                                arrow>
                                                <Box className='input-box__icon-file'>
                                                    <IconButton
                                                        onClick={handleModalOpenTemperature}
                                                        data-testid='icon-temperatura'
                                                        disabled={isIconsDisabled}>
                                                        <span className='icon-sliders' />
                                                    </IconButton>
                                                </Box>
                                            </Tooltip>
                                        </If>
                                    </If>

                                    {!chat?.isLoading && !chat?.isStreamActive && (
                                        <Tooltip
                                            placement='top'
                                            title={formatMessage('label.enviar')}
                                            arrow>
                                            <span>
                                                <IconButton
                                                    disabled={disabledButton}
                                                    className='input-box__botao-enviar'
                                                    data-testid='botao-enviar'
                                                    aria-label='send'
                                                    onClick={handleMessageByClick}>
                                                    <span className={sendMessengerClass} />
                                                </IconButton>
                                            </span>
                                        </Tooltip>
                                    )}

                                    {isStreamOrLoading && (
                                        <IconButton
                                            disabled={!activeChat?.correlacaoChamadaId}
                                            className='input-box__message__botao-stop'
                                            data-testid='botao-stop'
                                            aria-label='stop'
                                            onClick={handleStopChatProcess}>
                                            <span className='icon-square-filled' />
                                        </IconButton>
                                    )}
                                </Box>
                                <Box className='input-box__modelos-bases'>
                                    <Box className='input-box__model-wrapper'>
                                        <SelectModelChat
                                            profile={profile}
                                            imageOnInput={imageOnInput}
                                            setIsImageButtonDisabled={setIsImageButtonDisabled}
                                            imageOnHistory={imageOnHistory}
                                            setSelectedAgent={setSelectedAgent}
                                            setIsModelLocked={setIsModelLocked}
                                            isArchive={isArchiveCondition}
                                            selectedModel={selectedModelName}
                                            onModelChange={handleModelChange}
                                            contadorInput={contadorInput}
                                            reasoningEnabled={reasoningEnabled}
                                            webSearchEnabled={webSearchEnabled}
                                            onReasoningToggle={enabled => setReasoningEnabled?.(enabled)}
                                            onWebSearchToggle={enabled => setWebSearchEnabled?.(enabled)}
                                        />
                                        <Box className='input-box__hover-label'>Modelos de IA</Box>
                                    </Box>
                                    <If
                                        test={
                                            !isGabiAgent &&
                                            !agentesSemDroplistEspecialista.includes(selectedAgent?.valueAgente ?? '')
                                        }>
                                        <Box className='input-box__model-wrapper'>
                                            <SelectKnowledgeBase
                                                selectedAgent={selectedAgent}
                                                setSelectedAgent={setSelectedAgent}
                                                activeChat={activeChat}
                                                isSharedChat={isSharedChat}
                                                isChatLoading={isChatLoading}
                                                filesSelected={filesSelected}
                                                isModelLocked={isModelLocked}
                                                contadorInput={contadorInput}
                                                profile={profile}
                                                maxWords={maxWords}
                                                chat={chat}
                                                handleDelete={handleDelete}
                                            />
                                            <Box className='input-box__hover-label'>Bases de conhecimento</Box>
                                        </Box>
                                    </If>
                                </Box>
                            </Box>
                        )
                    }}
                />
            </Box>
            <Box className='input-box__mensagem-atencao'>
                <b>Atenção:</b> O ChatTCU pode não ser preciso em todas as respostas. Verifique as informações.
            </Box>
            <input
                ref={fileInputRef}
                type='file'
                accept='image/jpeg, image/png, image/gif'
                multiple
                hidden
                onChange={handleImageSelection}
            />
            <Menu
                anchorEl={attachMenuAnchor}
                open={Boolean(attachMenuAnchor)}
                onClose={handleAttachMenuClose}
                anchorOrigin={{
                    vertical: 'top',
                    horizontal: 'left'
                }}
                transformOrigin={{
                    vertical: 'bottom',
                    horizontal: 'left'
                }}>
                <MenuItem
                    onClick={handleUploadFromMenu}
                    disabled={isIconsDisabled}
                    data-testid='menu-upload-files'>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <span
                            className='icon-paper-clip'
                            style={{ fontSize: '16px' }}
                        />
                        <Typography>{formatMessage('label.utilizarArquivos')}</Typography>
                    </Box>
                </MenuItem>
                <MenuItem
                    onClick={handleImageFromMenu}
                    disabled={isImageButtonDisabled}
                    data-testid='menu-upload-images'>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <span
                            className='icon-image'
                            style={{ fontSize: '16px' }}
                        />
                        <Typography>{formatMessage('label.utilizarImagem')}</Typography>
                    </Box>
                </MenuItem>
            </Menu>
            <DialogTemperature
                open={openModalTemperature}
                onClose={handleModalCloseTemperature}
                textareaRef={textareaRefTemperature}
                onConfirm={handleConfirmTemperature}
                onReset={handleResetTemperature}
                systemPrompt={systemPrompt}
                setSystemPrompt={setSystemPrompt}
                temperatureChat={temperatureChat ?? 0}
                setTemperatureChat={setTemperatureChat ?? (() => {})}
                contextualizationChat={contextualizationChat ?? 15}
                setContextualizationChat={setContextualizationChat ?? (() => {})}
                profile={profile}
            />
            <Menu
                className='prompt-library-menu'
                anchorEl={promptLibraryAnchor}
                keepMounted
                open={promptLibraryOpen}
                onClose={handlePromptLibraryClose}
                anchorOrigin={{
                    vertical: 'top',
                    horizontal: 'left'
                }}
                transformOrigin={{
                    vertical: 'bottom',
                    horizontal: 'left'
                }}>
                <MenuItem
                    onClick={handleCreatePrompt}
                    data-testid='create-prompt-option'
                    className='prompt-library-menu__item'>
                    <Box className='input-box__prompt-library-item-content'>
                        <span className='input-box__prompt-library-item-content-icon icon-plus' />
                        <Typography className='input-box__prompt-library-item-content-text'>Criar prompt</Typography>
                    </Box>
                </MenuItem>
            </Menu>
            <GenericDrawer
                open={drawerOpen}
                onClose={handleCloseDrawer}
                title={getDrawerTitle()}>
                {renderDrawerContent()}
            </GenericDrawer>
        </Box>
    )
}

export default InputBox
