import {
    Box,
    Button,
    Chip,
    Divider,
    Fab,
    ListSubheader,
    MenuItem,
    Select,
    SelectChangeEvent,
    Toolbar,
    Typography
} from '@mui/material'
import React, { useCallback, useContext, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ButtonUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'
import { v4 as uuidv4 } from 'uuid'

import { useQueryClient } from '@tanstack/react-query'
// import AddIcon from '@mui/icons-material/Add'
import KeyboardArrowDownRoundedIcon from '@mui/icons-material/KeyboardArrowDownRounded'

import Message from '../../../components/chat-box/message/Message'
import MessageHeader from '../../../components/chat-box/message/MessageHeader'
import InputBox from '../../../components/chat-box/InputBox'
import If from '../../../components/operator/if'
import StepStatus from '../../../components/step-status/StepStatus'
import { createFetchRequest } from 'src/infrastructure/api/fetch'
import { IChat, IMessageHistory } from 'src/infrastructure/utils/types'
import { EChunkResponseType } from 'src/shared/enums/AgentPageEnums'
import { AgentModel } from 'src/shared/interfaces/AgentModel'
import { IChunkResponse } from 'src/shared/interfaces/AgentPageInterfaces'
import { IFolder } from 'src/shared/interfaces/Folder'
import { ModelChat } from 'src/shared/interfaces/ModelChat'
import { ISelectedFiles } from 'src/shared/interfaces/SelectedFiles'
import ImagemGabi from '../../../assets/imagens/logo-agente-32x32.svg'
import { useAlert } from 'src/context/AlertContext'
import { Environment, EnvironmentContext } from 'src/context/AppContext'
import useChat from '../../../hooks/useChat'
import { useFileDownload } from 'src/hooks/useFileDownload'
import { useUpload } from 'src/hooks/useUpload'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { agruparChuncksPorTipo } from '../agente-voto/VotoService'
import { useScrollUtil } from '../utils/scroll_util'

import './AgenteGabi.scss'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { LOCALES, messages } from 'src/locales'
import { setInitialTitle } from 'src/shared/utils/Chat'

const ID_AGENTE_GABI = 'GABI'

const bodyContructor = (
    conteudo: string,
    arquivo_selecionado: string,
    modelo_selecionado: ModelChat | undefined,
    temperatura: number,
    top_documentos: number,
    prompt_sistema?: string
) => {
    return {
        stream: true,
        prompt_usuario: conteudo,
        prompt_sistema: prompt_sistema ?? '',
        arquivos_selecionados: [arquivo_selecionado],
        arquivos_selecionados_prontos: [arquivo_selecionado],
        temperature: temperatura,
        top_documento: top_documentos,
        parametro_modelo_llm: modelo_selecionado?.name
    }
}

const GabiSelectIcon: React.FC = () => (
    <Box
        component='span'
        className='agente-gabi__select-icon'>
        <KeyboardArrowDownRoundedIcon />
    </Box>
)

// Componente personalizado para o cabeçalho da pasta com estilo customizado
const StyledListSubheader = props => {
    return (
        <ListSubheader
            className='agente-gabi__folder-header'
            {...props}
            style={{
                backgroundColor: '#f0f7ff',
                fontWeight: 700,
                fontSize: '14px',
                fontFamily: 'Roboto, sans-serif',
                color: '#2563eb',
                padding: '8px 16px',
                letterSpacing: '0.5px',
                borderBottom: '1px solid rgba(37, 99, 235, 0.1)',
                position: 'sticky',
                top: 0,
                zIndex: 1,
                pointerEvents: 'none'
            }}>
            {props.children}
        </ListSubheader>
    )
}

// Componente personalizado para o item de arquivo com estilo customizado
const StyledMenuItem = props => {
    return (
        <MenuItem
            className='agente-gabi__file-item'
            {...props}
            style={{
                paddingLeft: '24px',
                fontSize: '12px',
                fontFamily: 'Roboto, sans-serif',
                fontWeight: 400,
                color: '#333'
            }}>
            {props.children}
        </MenuItem>
    )
}

// Interface para os arquivos
interface IFile {
    id?: string
    nome?: string
    tipo_midia?: string
    [key: string]: any
}

// Interface para mensagens
interface IMessage extends IMessageHistory {
    node_name?: string
}

// Interface para arquivos disponíveis para transcrição
interface IAudioVideoFile {
    id: string
    name: string
    folder: string
    folderId: string
    file: IFile
}

const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

interface IAgenteGabiProps {
    profile: IUserInfo
    isShow: boolean
    isMobile: boolean
    handleStartShareChat?: (data: any) => void
    onReset?: () => void
    activeChat: IChat | null
    onInitNewChat: (newChat: IChat) => void
    updateChatStream?: (updatedChat: IChat) => void
    onUnArchiveChat: (chat: IChat | null) => void
    isSharedChat: boolean
    shareId: string | null | undefined
    onGoToOriginalChat: (chat: IChat | null) => void
    onContinueConversation: (shareId: string | null | undefined) => void
}

const AgenteGabi: React.FC<IAgenteGabiProps> = ({
    profile,
    //handleStartShareChat,
    // onReset,
    activeChat,
    onInitNewChat,
    updateChatStream,
    onUnArchiveChat,
    isSharedChat,
    shareId,
    onGoToOriginalChat,
    onContinueConversation
}) => {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams ? true : false
    const navigate = useNavigate()

    // // const [buttonNone, setButtonNone] = useState<boolean>(true)
    const [messages, setMessages] = useState<IMessage[]>([])
    const [fileType, setFileType] = useState<string>('')
    const [selectedFile, setSelectedFile] = useState<IAudioVideoFile | null>(null)
    const [inputBoxOn, setInputBoxOn] = useState<boolean>(false)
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
    // Agrupar arquivos por pasta
    const [groupedFiles, setGroupedFiles] = useState<{ [key: string]: IAudioVideoFile[] }>({})
    const [filesSelected, setFilesSelected] = useState<ISelectedFiles[]>([])
    const [chatId, setChatId] = useState<string | undefined>(undefined)
    const [chat, setChat] = useState<IChat | null>(null)
    const [isModelLocked, setIsModelLocked] = useState(false)
    // Estado para salvar uma resetKey para renderizar o componente novamente
    const [resetKey] = useState(uuidv4())
    const [controller, setController] = useState<AbortController | null>(null)
    const [responseMap, setResponseMap] = useState<{ [key: string]: any[] }>({})
    const [streamRunning, setStreamRunning] = useState<boolean | null>(null)
    // const [codMsg, setCodMsg] = useState<string>('')
    // const [isDownloading, setIsDownloading] = useState<boolean>(false)
    const [isSelectedFileDisabled, setIsSelectedFileDisabled] = useState<boolean>(false)

    /** controles para o inputbox */
    const [promptSistema, setPromptSistema] = useState<string | undefined>(undefined)
    const [temperatureChat, setTemperatureChat] = useState<number>(0)
    const [contextualizationChat, setContextualizationChat] = useState<number>(15)

    // Novos estados necessários para o InputBox
    const textareaRef = useRef<HTMLTextAreaElement>(null)
    const foldersRef = useRef<IFolder[]>([])
    const scrollArea = useRef<HTMLDivElement>(null)
    const hasScrolledUpOnce = useRef(false)

    // Usar o hook useUpload para acessar os arquivos carregados
    const { uploadedFiles } = useUpload()
    const { alerts: alerta, handleAlert } = useAlert()
    const { downloadSingleFile } = useFileDownload()

    const handleMessageErro = (message: string) => handleAlert('error', message)
    // const { shouldScrollToBottom } = useScrollUtil(scrollArea, hasScrolledUpOnce)

    const isDisabled = !selectedFile || messages.length >= 1

    const chatHandler = useChat()

    const [openShareModal, setOpenShareModal] = useState<boolean>(false)

    const isChatOwner = activeChat?.usuario?.toLowerCase() === profile?.login.split('@')[0].toLowerCase()

    // Estados atualizados para gerenciar múltiplos erros
    //const [apiErrorMessages, setApiErrorMessages] = useState<IErrorMessage[]>([])

    // Função atualizada para adicionar erros com ID consistente
    // const addApiError = useCallback((errorMessage: string) => {
    // const errorId = createErrorId(errorMessage)
    // Verificar se este erro específico já existe
    // setApiErrorMessages(prev => {
    //     if (prev.some(err => err.id === errorId)) {
    //         return prev
    //     }
    //     const newError: IErrorMessage = {
    //         id: errorId,
    //         erro: errorMessage,
    //         timestamp: Date.now()
    //     }
    //     return [...prev, newError]
    // })
    // }, [])

    // Callback para quando todos os erros de API foram removidos
    // const handleAllApiErrorsCleared = useCallback(() => {
    //     // Removido console.log('Todos os erros de API foram removidos, limpando array')
    //     setApiErrorMessages([])
    // }, [])

    useEffect(() => {
        if (activeChat?.id && activeChat.mensagens.length > 0) {
            // Atualiza todos os estados de uma vez
            if (!chatId || chatId !== activeChat.id) {
                // resgata a seleção do tipo através do que foi enviado como prompt
                // já que o valor do tipo é o prompt enviado
                const mensagensFiltradas = activeChat.mensagens.filter(msg => msg.papel !== 'SYSTEM')
                const novoFileTypeValue = activeChat.mensagens[1]?.conteudo

                setChatId(() => activeChat.id)
                setChat(() => ({ ...activeChat, mensagens: mensagensFiltradas }))
                setMessages(() => mensagensFiltradas)
                setFileType(() => novoFileTypeValue)
                setSelectedFile(
                    () =>
                        ({
                            id: activeChat.mensagens[1].arquivos_selecionados_prontos![0] ?? '',
                            name: '',
                            folder: '',
                            folderId: '',
                            file: {
                                id: activeChat.mensagens[1].arquivos_selecionados_prontos![0] ?? ''
                            } as IFile
                        } as IAudioVideoFile)
                )
            } else if (!streamRunning && messages.length === 0) {
                // Limpando estados quando NÃO há mensagens locais
                // Isso evita limpar quando stream termina mas há mensagens ativas
                // setApiErrorMessages(() => [])
                setFileType('')
                setInputBoxOn(() => false)
                setSelectedFile(null)
            } else {
                // Chat já carregado com mensagens - apenas limpar erros
                //setApiErrorMessages(() => [])
            }
        } else if (!activeChat?.id) {
            //  setApiErrorMessages(() => [])
        }

        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeChat])

    // useEffect para limpar erros quando um novo chat é iniciado (sem mensagens)
    useEffect(() => {
        // Limpar erros apenas quando um novo chat é iniciado (chatId existe mas não há mensagens)
        if (chatId && (!activeChat?.mensagens || activeChat.mensagens.length === 0)) {
            //setApiErrorMessages(() => [])
        }
    }, [chatId, activeChat?.mensagens])

    useEffect(() => {
        const testeExistenciaAta = activeChat?.mensagens.some(msg => msg.codigo?.endsWith('_ata'))
        let constTesteFluxo: boolean | null = null

        const testeFluxoReuniao = activeChat?.mensagens.some(msg => msg.conteudo.includes('Reunião'))
        if (testeFluxoReuniao) {
            constTesteFluxo = testeExistenciaAta ? activeChat && !streamRunning : false
        } else {
            constTesteFluxo = !!(activeChat?.id && !streamRunning)
        }

        if (constTesteFluxo) {
            setInputBoxOn(() => true)
        }
    }, [activeChat, activeChat?.mensagens, streamRunning, responseMap, alerta])

    // useEffect separado para controlar quando o inputBox deve ser desabilitado
    useEffect(() => {
        // Desabilitar inputBox quando não há chat ativo ou quando há stream rodando
        if (!activeChat?.id || streamRunning) {
            setInputBoxOn(() => false)
        }
    }, [activeChat?.id, streamRunning])

    // Filtrar os arquivos de áudio e vídeo das pastas
    useEffect(() => {
        const audioVideoFiles: IAudioVideoFile[] = []

        if (uploadedFiles && uploadedFiles.length > 0) {
            uploadedFiles.forEach((folder: IFolder) => {
                if (folder.arquivos && folder.arquivos.length > 0) {
                    folder.arquivos.forEach((file: IFile) => {
                        // Verificar se é arquivo de áudio ou vídeo baseado na extensão ou tipo_midia
                        const isAudioVideo = isAudioOrVideoFile(file)

                        if (isAudioVideo) {
                            audioVideoFiles.push({
                                id: file.id ?? `temp-${uuidv4()}`,
                                name: file.nome ?? '',
                                folder: folder.nome,
                                folderId: folder.id,
                                file: file
                            })
                        }
                    })
                }
            })
        }

        setAvailableFiles(audioVideoFiles)

        // Agrupar arquivos por pasta
        const grouped = audioVideoFiles.reduce((acc, file) => {
            if (!acc[file.folder]) {
                acc[file.folder] = []
            }
            acc[file.folder].push(file)
            return acc
        }, {} as { [key: string]: IAudioVideoFile[] })

        setGroupedFiles(grouped)
    }, [uploadedFiles])

    const handleStopChat = () => {
        if (controller) {
            try {
                if (activeChat?.isLoading) {
                    activeChat.isLoading = false
                }
                controller.abort()
                setController(new AbortController())
            } catch (error) {
                // eslint-disable-next-line @typescript-eslint/ban-ts-comment
                // @ts-ignore
                if (error.name === 'AbortError') {
                    // Removido console.log('Fetch aborted')
                } else {
                    console.error('Fetch error:', error)
                }
            }
        }
    }

    // Função auxiliar para verificar se é arquivo de áudio ou vídeo
    const isAudioOrVideoFile = (file: IFile): boolean => {
        // Verificar pelo tipo_midia (se disponível)
        if (file.tipo_midia) {
            return file.tipo_midia.toLowerCase().includes('audio') || file.tipo_midia.toLowerCase().includes('video')
        }

        // Verificar pela extensão do nome do arquivo
        const audioExtensions = ['.mp3', '.wav', '.ogg', '.m4a', '.aac', '.flac']
        const videoExtensions = ['.mp4', '.avi', '.mov', '.wmv', '.mkv', '.webm']
        const extensions = [...audioExtensions, ...videoExtensions]

        if (file.nome) {
            const lowerName = file.nome.toLowerCase()
            return extensions.some(ext => lowerName.endsWith(ext))
        }

        return false
    }

    const { shouldScrollToBottom, handleScroll, handleArrow, botaoSetaRef, dividerRef } = useScrollUtil(
        scrollArea,
        hasScrolledUpOnce
    )

    const handleFileSelect = (event: SelectChangeEvent<string>) => {
        const fileId = event.target.value
        if (fileId) {
            const file = availableFiles.find(f => f.id === fileId)
            if (file) {
                setSelectedFile(file)
                // Removido console.log('Arquivo definido no estado:', file)
            }
        }
    }

    const handleFileTypeSelect = async (type: string) => {
        setFileType(type)

        if (!selectedFile?.id) {
            console.error('ERRO: Tentando processar sem arquivo selecionado!')
            return
        }

        await handleRequestAndStreamData(type, selectedFile.id)
    }

    const acionaGabi = async (body: any, chat_id?: string) => {
        const url = chat_id
            ? `/api/v2/agent/${ID_AGENTE_GABI}/${chat_id}/${chat_id}`
            : `/api/v2/agent/${ID_AGENTE_GABI}`

        const controller = new AbortController()
        setController(controller)

        const response = await createFetchRequest(body, url, controller.signal)

        if (!response.body) {
            throw new Error('ReadableStream not yet supported in this browser.')
        }

        return response.body
    }

    /** buffers para o parse da string */
    let buffer = ''
    const bufferItens: IChunkResponse[] = []
    const onParsed = (item: IChunkResponse) => {
        //console.log('Item JSON recebido:', item)

        if (item) {
            bufferItens.push(item)
        }

        if (bufferItens.length > 0) {
            agruparChuncksPorTipo(
                bufferItens,
                setResponseMap,
                adicionarMensagensChatContent,
                extrairMetadata,
                handleAlert
            )
            bufferItens.length = 0
        }
    }

    const processStreamDataNew = (chunk: string, onParsed: (item: IChunkResponse) => void) => {
        buffer += chunk

        const parts = buffer.split('\n\n')
        buffer = parts.pop() ?? ''

        for (const part of parts) {
            const jsonStr = part.replace(/^data:\s*/, '').trim()

            if (!jsonStr) continue

            try {
                const parsed = JSON.parse(jsonStr) as IChunkResponse
                onParsed(parsed)
            } catch (error) {
                console.error('Erro ao fazer parse de JSON:', jsonStr, error)
            }
        }
    }

    const getSelectedModelFromActiveChat = useCallback(() => {
        if (activeChat?.mensagens && activeChat?.mensagens.length > 0) {
            return activeChat?.mensagens[activeChat.mensagens.length - 1].parametro_modelo_llm
        }

        return undefined
    }, [activeChat])

    const queryClient = useQueryClient()

    const getSelectedModel = useCallback(async () => {
        const modelList: ModelChat[] | undefined = await queryClient.getQueryData(['modelChats'])
        return modelList?.find(model => model.selected)
    }, [queryClient])

    const handleRequestAndStreamData = async (prompt: string, arquivo_selecionado: string) => {
        try {
            addMessage({
                codigo: uuidv4(),
                conteudo: `${prompt}`,
                papel: 'USER',
                data_envio: new Date()
            })

            setStreamRunning(true)

            const selectedModel = await getSelectedModel()
            const requestBody = bodyContructor(
                prompt,
                arquivo_selecionado,
                selectedModel,
                temperatureChat,
                contextualizationChat,
                promptSistema
            )

            const stream = await acionaGabi(requestBody, chatId)
            const reader = stream.getReader()

            const decoder = new TextDecoder('utf-8')
            let done = false

            while (!done) {
                const { done: streamRunning, value } = await reader.read()
                done = streamRunning
                if (value) {
                    const chunk = decoder.decode(value, { stream: true })
                    processStreamDataNew(chunk, onParsed)
                }
            }

            hasScrolledUpOnce.current = false
        } catch (error) {
            console.error('Erro durante stream:', error)
        } finally {
            setStreamRunning(false)
        }
    }

    /** buffer para renderização da msg completa em tela */
    let bufferContentMsg = ''
    let bufferRaciocinioMsg = ''
    // Helper to update chat messages
    const updateChatMessages = (updatedMessages: IMessage[]) => {
        setTimeout(() => {
            setChat(prev => {
                if (prev) {
                    return {
                        ...prev,
                        mensagens: [...updatedMessages]
                    }
                }
                return prev
            })
        }, 0)
        return updatedMessages
    }

    const adicionarMensagensChatContent = (parsedResponse: any) => {
        const chatContentMessages = parsedResponse[EChunkResponseType.CHAT_CONTENT]
        const isLastChunkChatContent = Object.keys(parsedResponse).pop() === EChunkResponseType.CHAT_CONTENT

        const chatReasoningMessages = parsedResponse[EChunkResponseType.CHAT_REASONING]
        const isLastChunkChatReasoning = Object.keys(parsedResponse).pop() === EChunkResponseType.CHAT_REASONING

        let msg = ''
        let node = ''

        // reasoning
        if (chatReasoningMessages && isLastChunkChatReasoning) {
            chatReasoningMessages.forEach((messageReasoning: any) => {
                // console.log('messageReasoning', messageReasoning.content)
                bufferRaciocinioMsg += messageReasoning.content
            })
        }

        // chat content
        if (chatContentMessages && isLastChunkChatContent) {
            chatContentMessages.forEach((message: any) => {
                msg = msg + message.content
                node = message.node_name
                bufferContentMsg += message.content
            })

            setMessages(prevMessages => {
                // Criar novo array de mensagens atualizado
                let updatedMessages

                if (prevMessages.length > 0 && prevMessages[prevMessages.length - 1].papel === 'ASSISTANT') {
                    updatedMessages = [...prevMessages]
                    const lastMessage = updatedMessages[updatedMessages.length - 1]
                    lastMessage.conteudo = bufferContentMsg
                    lastMessage.arquivos_busca = 'Agente'
                    lastMessage.node_name = node
                    lastMessage.raciocinio = bufferRaciocinioMsg
                } else {
                    updatedMessages = [
                        ...prevMessages,
                        {
                            codigo: uuidv4(),
                            conteudo: msg,
                            papel: 'ASSISTANT',
                            arquivos_busca: 'Agente',
                            node_name: node,
                            raciocinio: bufferRaciocinioMsg
                        }
                    ]
                }

                return updateChatMessages(updatedMessages)
            })

            if (updateChatStream && chat) {
                updateChatStream(chat)
            }

            shouldScrollToBottom(true)
        }
    }

    const extrairMetadata = (parsedResponse: any) => {
        const metadataMessages = parsedResponse.METADATA ?? []

        metadataMessages.forEach((message: any) => {
            const content = JSON.parse(message.content)

            if (content.codigo_response) {
                // console.log('recebi o codigo response')
                // console.log(messages)

                setMessages(prev => {
                    const updatedMessages = [...prev]

                    if (
                        updatedMessages &&
                        updatedMessages.length > 0 &&
                        updatedMessages[updatedMessages.length - 1].papel === 'ASSISTANT'
                    ) {
                        // console.log('alterando o codigo response', updatedMessages)
                        updatedMessages[updatedMessages.length - 2].codigo = content.codigo_prompt
                        updatedMessages[updatedMessages.length - 1].codigo = content.codigo_response
                    }

                    return updatedMessages
                })

                // return
            }

            if (content.chat_id) {
                const newChat: IChat = {
                    id: content.chat_id,
                    titulo: content.titulo,
                    mensagens: messages,
                    data_ultima_iteracao: new Date(),
                    isStreamActive: false,
                    isLoading: false
                }

                setChatId(content.chat_id)
                onInitNewChat(newChat)
                setChat(() => newChat)
                setIsSelectedFileDisabled(false)
            }

            if (content.trechos_utilizados) {
                setMessages(prev => {
                    const updatedMessages = [...prev]

                    if (
                        updatedMessages &&
                        updatedMessages.length > 0 &&
                        updatedMessages[updatedMessages.length - 1].papel === 'ASSISTANT'
                    ) {
                        updatedMessages[updatedMessages.length - 1].trechos = content.trechos_utilizados
                    }

                    return updatedMessages
                })
            }

            if (content.report_filename && content.message_with_report) {
                setInputBoxOn(() => true)
            }

            // Usar o estado mais recente das mensagens
            setMessages(currentMessages => {
                handleUpdateChatStream(currentMessages, chat, updateChatStream, setChat)
                return currentMessages
            })
            setIsSelectedFileDisabled(true)
        })
    }

    const addMessage = (message: IMessage) => {
        setMessages(prev => {
            const updatedMessages = [...prev, message]
            handleAddMessageUpdateChat(updatedMessages, setChat)
            return updatedMessages
        })
    }

    const handleSetSelectedAgent = (agent: AgentModel | undefined) => {
        if (agent) {
            setSelectedAgent(agent)
        }
    }

    const handleDownloadFile = async (file: any, transcricao?: boolean, ata?: boolean) => {
        try {
            if (chatId) {
                await downloadSingleFile(
                    {
                        id: file.id,
                        nome: file.nome
                    },
                    transcricao,
                    ata,
                    chatId
                )
            }
        } catch (error) {
            handleMessageErro('Erro ao baixar o arquivo')
        }
    }

    const renderizarComposicaoAssistente = (mensagem: IMessage) => {
        if (!mensagem.codigo?.endsWith('_ata')) {
            return <></>
        }
        return renderMessageFilesDownload()
    }

    const renderMessageFilesDownload = () => {
        return (
            <Box className='agente-gabi__download-buttons'>
                <Button
                    className='agente-gabi__download-button'
                    variant='outlined'
                    onClick={() => handleDownloadFile({ id: selectedFile!.id, nome: selectedFile!.name }, false, true)}>
                    Baixar ata
                </Button>
                <Button
                    className='agente-gabi__download-button'
                    variant='outlined'
                    onClick={() => handleDownloadFile({ id: selectedFile!.id, nome: selectedFile!.name }, true, false)}>
                    Baixar transcrição
                </Button>
            </Box>
        )
    }

    // Função para renderizar o menu do select com estilos inline para garantir
    const renderMenuItems = () => {
        if (Object.keys(groupedFiles).length === 0) {
            return (
                <MenuItem
                    value=''
                    disabled
                    style={{
                        opacity: 0.7,
                        color: '#757575',
                        fontSize: '12px'
                    }}>
                    <em>Nenhum arquivo com transcrição disponível</em>
                </MenuItem>
            )
        }

        return Object.entries(groupedFiles)
            .map(([folderName, files]) => [
                // Cabeçalho do grupo (nome da pasta) com estilo inline
                <StyledListSubheader key={`header-${folderName}`}>{folderName}</StyledListSubheader>,
                // Arquivos dentro do grupo com estilo inline
                ...(files as IAudioVideoFile[]).map(file => (
                    <StyledMenuItem
                        key={file.id}
                        value={file.id}>
                        {file.name}
                    </StyledMenuItem>
                ))
            ])
            .flat()
    }

    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    const submitChatMessage = async (manualPrompt?: string, images?: string[]) => {
        if (!selectedFile?.id) {
            console.error('ERRO CRÍTICO: Nenhum arquivo selecionado!', {
                selectedFile,
                availableFiles: availableFiles.length,
                fileType
            })
            return
        }

        if (manualPrompt) {
            if (textareaRef.current) {
                textareaRef.current.value = ''
            }
            await handleRequestAndStreamData(manualPrompt, selectedFile.id)
        }
    }

    const abortStream = () => {
        console.warn('Stream abortado')
    }

    const setUpdatedFoldersFromChipsActions = (folders: IFolder[]) => {
        foldersRef.current = folders
    }

    useEffect(() => {
        const scrollAreaNode = scrollArea.current
        if (!hasScrolledUpOnce.current) {
            shouldScrollToBottom(true)
        }

        if (scrollAreaNode) {
            scrollAreaNode.addEventListener('scroll', handleScroll)
        }

        // Garantir que o chat esteja sincronizado com as mensagens atuais
        if (chat && messages.length > 0 && (!chat.mensagens || chat.mensagens.length !== messages.length)) {
            setChat(prev => {
                if (prev) {
                    return {
                        ...prev,
                        mensagens: [...messages]
                    }
                }
                return prev
            })
        }

        return () => {
            if (scrollArea.current) {
                // eslint-disable-next-line react-hooks/exhaustive-deps
                scrollArea.current.removeEventListener('scroll', handleScroll)
            }
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [messages, shouldScrollToBottom, handleScroll])

    useEffect(() => {
        const handleResetGabi = () => {
            //setApiErrorMessages(() => [])
            setMessages([])
            setFileType('')
            setSelectedFile(null)
            setInputBoxOn(() => false)
            setIsSelectedFileDisabled(() => false)
            setStreamRunning(null)
            setResponseMap({})
            setChat(null)
            setChatId(undefined)
            // Limpar alertas pendentes
            handleAlert(undefined, '')
            if (controller) {
                controller.abort()
                setController(new AbortController())
            }
        }

        window.addEventListener('resetGabi', handleResetGabi)

        return () => {
            window.removeEventListener('resetGabi', handleResetGabi)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [controller])

    const getAgentAvatar = () => {
        return (
            <img
                src={ImagemGabi}
                alt='Logo Gabi'
                width='32'
                height='32'
                style={{
                    objectFit: 'contain',
                    borderRadius: '50%'
                }}
            />
        )
    }

    const handleOpenUpload = () => {
        if (chatId) {
            navigate(`/agent/gabi/chat/${chatId}?tab=files`)
        } else {
            navigate('/agent/gabi/?tab=files')
        }
    }

    const onClickContinuar = (status: boolean) => {
        setOpenShareModal(false)
        if (!status) return
        onContinueConversation(shareId)
    }

    return (
        <Box
            className='agente-gabi'
            key={resetKey}>
            <Toolbar />
            <Box className={`chat-box ${inTeams ? 'chat-box__teams' : ''}`}>
                <Box className='agente-gabi__header'>
                    <Box className='agente-gabi__avatar-titulo'>
                        <Box className='agente-gabi__avatar-container'>{getAgentAvatar()}</Box>
                        <Box className='agente-gabi__box-titulo'>
                            <Typography
                                variant='h5'
                                className='agente-gabi__box-titulo__title'>
                                Gabi
                            </Typography>
                            <Typography
                                variant='subtitle1'
                                className='agente-gabi__box-titulo__subtitle'>
                                Transforma suas reuniões em atas completas e organizadas
                            </Typography>
                        </Box>
                    </Box>
                    <Divider className='chat-box__divider' />
                </Box>
                <Box
                    className='chat-box__scroll'
                    ref={scrollArea}>
                    <Box className='chat-box__container'>
                        <Box className='agente-gabi__body'>
                            <Box className='agente-gabi__body__avatar'>{getAgentAvatar()}</Box>
                            <Box className='agente-gabi__body_content'>
                                <MessageHeader
                                    codigo='gabi-header'
                                    nome_personalizado={selectedAgent?.labelAgente}
                                    modelo_utilizado={chat?.modelo_selecionado?.nome}
                                />
                                <Box className='agente-gabi__intro'>
                                    <Typography className='agente-gabi__greeting'>
                                        Olá! <strong>Eu sou o agente Gabi</strong>, seu assistente virtual especializado
                                        em transformar suas reuniões em atas completas e organizadas. Basta me enviar um
                                        vídeo ou áudio, e eu cuidarei de tudo!
                                    </Typography>
                                    <Typography className='agente-gabi__greeting'>
                                        <strong>Selecione o arquivo </strong> para iniciarmos nossa interação ou{' '}
                                        <Box
                                            component='span'
                                            className='agente-gabi__upload-link'
                                            onClick={handleOpenUpload}>
                                            faça upload de um novo
                                        </Box>
                                        . Formatos aceitos: mp3, mp4 e links do youtube.
                                    </Typography>
                                </Box>

                                <Box className='agente-gabi__file-selection'>
                                    <Box>
                                        <Select
                                            value={selectedFile ? selectedFile.id : ''}
                                            onChange={handleFileSelect}
                                            displayEmpty
                                            disabled={isSelectedFileDisabled || messages.length >= 1}
                                            className='agente-gabi__file-select'
                                            MenuProps={{
                                                PaperProps: {
                                                    style: {
                                                        maxHeight: 300
                                                    }
                                                }
                                            }}
                                            renderValue={selected => {
                                                if (availableFiles.length === 0) {
                                                    return <span>Nenhum arquivo disponível</span>
                                                } else if (selected) {
                                                    const file = availableFiles.find(f => f.id === selected)
                                                    return file ? file.name : ''
                                                }
                                                return <span>Escolha o arquivo</span>
                                            }}
                                            IconComponent={GabiSelectIcon}>
                                            {renderMenuItems()}
                                        </Select>
                                    </Box>
                                </Box>
                                {selectedFile && (
                                    <Box className='agente-gabi__media-type'>
                                        <Box
                                            sx={{
                                                display: 'flex',
                                                justifyContent: 'space-between',
                                                alignItems: 'center'
                                            }}>
                                            <Typography
                                                className={`agente-gabi__label ${
                                                    isDisabled ? 'agente-gabi__label--disabled' : ''
                                                }`}>
                                                Do que se trata essa mídia ?
                                            </Typography>
                                        </Box>
                                        <Box className='agente-gabi__media-options'>
                                            {['Reunião', /*'Sessão', 'Aula',*/ 'Conteúdo diverso'].map(type => (
                                                <Chip
                                                    key={type}
                                                    label={type}
                                                    onClick={
                                                        selectedFile ? () => handleFileTypeSelect(type) : undefined
                                                    }
                                                    disabled={
                                                        messages.length >= 1
                                                            ? true
                                                            : !selectedFile || (fileType !== '' && type !== fileType)
                                                    }
                                                    className='agente-gabi__chip-itens'
                                                />
                                            ))}
                                        </Box>
                                    </Box>
                                )}
                            </Box>
                        </Box>
                        <If test={fileType}>
                            {messages.map((message, index) => (
                                <Message
                                    activeChat={chat}
                                    setActiveChat={setChat}
                                    key={`msg-box-message-${chatId}-${message.codigo}-${index}`}
                                    isSharedChat={false}
                                    profile={profile}
                                    message={message}
                                    isLastMessage={messages.length - 1 === index}
                                    stopTyping={handleStopChat}
                                    shouldScrollToBottom={shouldScrollToBottom}
                                    scrollArea={scrollArea}
                                    msg_assistant_composition={renderizarComposicaoAssistente(message)}
                                    avatar={getAgentAvatar()}
                                    isLoading={false}
                                    raciocinio={message.raciocinio ?? ''}
                                />
                            ))}
                        </If>
                    </Box>
                </Box>
                <Box sx={{ display: 'flex', flexDirection: 'column', flexFlow: 'column' }}>
                    <StepStatus
                        streamRunning={streamRunning}
                        steps={[...(responseMap.STEPS ?? []), ...(responseMap.MESSAGE ?? [])]}
                    />
                </Box>
                <Box
                    className='agente-gabi__main__input-pack'
                    style={{
                        opacity: inputBoxOn ? 1 : 0.5,
                        pointerEvents: inputBoxOn ? 'auto' : 'none'
                    }}>
                    <Fab
                        ref={botaoSetaRef}
                        onClick={handleArrow}
                        style={{ display: 'none' }}
                        size='small'
                        aria-label='scroll down'>
                        <span className='icon-arrow-down' />
                    </Fab>
                    <Box ref={dividerRef} />
                    <Box className='chat-box__space-scroll' />
                    {/* <Box className={`chat-box__divisor ${buttonNone ? 'oculto' : ''}`} /> */}
                    <If test={!activeChat?.arquivado}>
                        <InputBox
                            filesSelected={filesSelected}
                            setFilesSelected={setFilesSelected}
                            chat={chat}
                            setChat={setChat}
                            activeChat={
                                chat /*{
                                    ...chat,
                                    id: chat?.id ?? '',
                                    mensagens: messages,
                                    isLoading: chat?.isLoading ?? false
                                }*/
                            }
                            chatHandler={chatHandler}
                            textareaRef={textareaRef}
                            foldersRef={foldersRef}
                            submitChatMessage={submitChatMessage}
                            setUpdatedFoldersFromChipsActions={setUpdatedFoldersFromChipsActions}
                            profile={profile}
                            abortStream={abortStream}
                            selectedAgent={selectedAgent}
                            setSelectedAgent={handleSetSelectedAgent}
                            //handleClikShowSidebar={() => {}}
                            setPromptSistema={setPromptSistema}
                            setTemperatureChat={setTemperatureChat}
                            setContextualizationChat={setContextualizationChat}
                            isModelLocked={isModelLocked}
                            setIsModelLocked={setIsModelLocked}
                            getSelectedModelFromActiveChat={getSelectedModelFromActiveChat}
                            inputBoxOn={inputBoxOn}
                        />
                    </If>
                    <If test={activeChat?.arquivado}>
                        <Box
                            key={`button_${activeChat?.id}`}
                            className={'chat-box__botao-desarquivar'}>
                            <Box className='chat-box__mensagem-atencao'>
                                Esta converssa foi arquivada. Para continuar, desarquive-a primeiro.
                            </Box>
                            <ButtonUnio
                                size='medium'
                                disableElevation
                                // className='chat-box__botao-desarquivar-button'
                                variant='contained'
                                onClick={() => {
                                    onUnArchiveChat(activeChat)
                                }}
                                color='primary'
                                // startIcon={<span className='icon-unarchive' />}
                            >
                                {formatMessage('label.desarquivar')}
                            </ButtonUnio>
                        </Box>
                    </If>
                    <DialogGeneric
                        open={openShareModal}
                        onClose={() => setOpenShareModal(false)}
                        titulo={formatMessage('label.adicionarChatCompartilhado')}
                        subtitulo={`Deseja adicionar este chat "${setInitialTitle(
                            activeChat?.titulo ?? ''
                        )}..." que foi compartilhado com você a sua lista de chats?`}
                        onCancel={() => setOpenShareModal(false)}
                        onConfirm={() => onClickContinuar(true)}
                        cancelText={formatMessage('label.cancelar')}
                        confirmText={formatMessage('label.confirmar')}
                    />
                    {isSharedChat && activeChat && (
                        <Box className='chat-box__shared-actions'>
                            <Box className='chat-box__mensagem-atencao'>{getMessage('msg.agentChatCompartilhado')}</Box>
                            <ButtonUnio
                                disableElevation
                                variant='contained'
                                className='chat-box__shared-actions__botao-ir-para-o-chat'
                                onClick={() =>
                                    isChatOwner ? onGoToOriginalChat(activeChat) : setOpenShareModal(true)
                                }>
                                {isChatOwner
                                    ? formatMessage('label.verChatOriginal')
                                    : formatMessage('label.continuarChat')}
                            </ButtonUnio>
                        </Box>
                    )}
                </Box>
            </Box>
        </Box>
    )
}

export default AgenteGabi

function handleUpdateChatStream(
    currentMessages: IMessage[],
    chat: IChat | null,
    updateChatStream?: (chat: IChat) => void,
    setChat?: React.Dispatch<React.SetStateAction<IChat | null>>
) {
    setTimeout(() => {
        if (setChat) {
            setChat(prev => {
                if (prev) {
                    return {
                        ...prev,
                        mensagens: [...currentMessages]
                    }
                }
                return prev
            })
        }
        if (updateChatStream && chat) {
            updateChatStream({ ...chat, mensagens: currentMessages })
        }
    })
}

function handleAddMessageUpdateChat(
    updatedMessages: IMessage[],
    setChat: React.Dispatch<React.SetStateAction<IChat | null>>
) {
    setTimeout(() => {
        setChat(prevChat => {
            if (prevChat) {
                return {
                    ...prevChat,
                    mensagens: [...updatedMessages]
                }
            }
            return prevChat
        })
    }, 0)
}
