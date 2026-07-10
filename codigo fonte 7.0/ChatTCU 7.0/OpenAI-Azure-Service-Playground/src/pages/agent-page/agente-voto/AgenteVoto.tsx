import {
    IChunkResponse,
    ICommandRequest,
    IComponentConfig,
    IDocumentoVotePartProcess
} from 'src/shared/interfaces/AgentPageInterfaces'
import { debounce } from 'lodash'
import React, { useCallback, useContext, useEffect, useRef, useState } from 'react'
import { useFeedbackDialog } from 'src/components/chat-box/message/components/feedback-container/FeedbackDialogContainer'
import { useAlert } from 'src/context/AlertContext'
import { Environment, EnvironmentContext } from 'src/context/AppContext'
import { useUserInfo } from 'src/hooks/useUserInfo'
import { sendCommandComponentConfig, sendStopChatProcess } from 'src/infrastructure/api'
import { IChat } from 'src/infrastructure/utils/types'
import { isLocalhost } from 'src/infrastructure/utils/util'
import { LOCALES, messages } from 'src/locales'
import AgenteVotoHeader from 'src/pages/agent-page/agente-voto/AgenteVotoHeader'
import AgenteVotoAcoesCompartilhamento from 'src/pages/agent-page/agente-voto/componentes/AgenteVotoAcoesCompartilhamento'
import AgenteVotoAcoesTopo from 'src/pages/agent-page/agente-voto/componentes/AgenteVotoAcoesTopo'
import AgenteVotoInputAgent from 'src/pages/agent-page/agente-voto/componentes/AgenteVotoInputAgent'
import { EChunkResponseType, ETipoDocumentoEquivalenteUtils } from 'src/shared/enums/AgentPageEnums'
import { ModelChat } from 'src/shared/interfaces/ModelChat'
import { BusinessException } from 'src/utils/exceptions/BusinessException'
import { v4 as uuidv4 } from 'uuid'

import { Box, Fab, Toolbar } from '@mui/material'
import { useQueryClient } from '@tanstack/react-query'

import Message from '../../../components/chat-box/message/Message'
import If from '../../../components/operator/if'
import StepStatus from '../../../components/step-status/StepStatus'
import { MENSAGEM_INICIAL_AGENTE as MIAC } from './ACVote'
import { MENSAGEM_INICIAL_AGENTE as MIAR } from './AgenteVotoAcordaoRelacao'
import { MENSAGEM_INICIAL_AGENTE as MIED } from './AgenteVotoEmbargoDeclaracao'
import { MENSAGEM_INICIAL_AGENTE as MIRECON } from './AgenteVotoRecon'
import { MENSAGEM_INICIAL_AGENTE as MICC } from './CCVOTE'
import PartsProcessList, { getMaxLimitsDocsParts } from './PartsProcess'
import { MENSAGEM_INICIAL_AGENTE as MITCE } from './TCEVOTE'
import { acionarVoto, bodyBuilder } from './VotoService'

import '../../../assets/icons/style.css'
import './AgenteVoto.scss'

interface Message {
    id?: number
    conteudo: string
    papel: 'USER' | 'ASSISTANT' | 'SYSTEM'
    arquivos_busca?: string
    codigo?: string
    chat_id?: string
    node_name?: string
    pecas_processo?: IDocumentoVotePartProcess[]
    raciocinio?: string
    agent_id?: string
    feedback?: any
}

interface AgentevotoProps {
    activeChat: IChat | null
    onInitNewChat: (newChat: IChat) => void
    handleStartShareChat: (chat: IChat) => void
    onUnArchiveChat: (chat: IChat | null) => void
    tipoGeracao?: 'VOTO' | 'ACORDAO' | 'EMBARGO_DECLARACAO' | 'TCE' | 'AC' | 'CC'
    isSharedChat: boolean
    shareId: string | null | undefined
    onGoToOriginalChat: (chat: IChat | null) => void
    onContinueConversation: (shareId: string | null | undefined) => void
    setActiveChat: any
}

const NEW_PROCESS_SYSTEM_MESSAGE: Message = {
    id: parseInt(uuidv4().replace(/-/g, '').slice(0, 15), 16),
    conteudo: 'Informe o número do processo',
    papel: 'ASSISTANT', // ASSISTANT POIS ESTÀ GERANDO MSG COM O MESMO CODIGO
    arquivos_busca: 'Agente'
}

const avatarImage = <span className='icon-chat-bot' />
export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const AgenteVoto: React.FC<AgentevotoProps> = ({
    activeChat,
    onInitNewChat,
    onUnArchiveChat,
    handleStartShareChat,
    tipoGeracao,
    isSharedChat,
    shareId,
    onGoToOriginalChat,
    onContinueConversation,
    setActiveChat
}) => {
    const getDescricaoByTipoGeracao = () => {
        if (tipoGeracao === 'ACORDAO' || activeChat?.id_agente === 'acordao') {
            return 'Minuta de Acórdão de Relação'
        } else if (tipoGeracao === 'EMBARGO_DECLARACAO' || activeChat?.id_agente === 'embargo_declaracao') {
            return 'Minuta de Rejeição de Embargos de Declaração'
        } else if (tipoGeracao === 'TCE' || activeChat?.id_agente === 'tce') {
            return 'TCE'
        } else if (tipoGeracao === 'AC' || activeChat?.id_agente === 'ac') {
            return 'AC'
        } else if (tipoGeracao === 'CC' || activeChat?.id_agente === 'cc') {
            return 'CC'
        }
        return 'Voto Recon'
    }

    const getInitalMessageByTipoGeracao = () => {
        if (tipoGeracao === 'ACORDAO' || activeChat?.id_agente === 'acordao') {
            return MIAR
        } else if (tipoGeracao === 'EMBARGO_DECLARACAO' || activeChat?.id_agente === 'embargo_declaracao') {
            return MIED
        } else if (tipoGeracao === 'TCE' || activeChat?.id_agente === 'tce') {
            return MITCE
        } else if (tipoGeracao === 'AC' || activeChat?.id_agente === 'ac') {
            return MIAC
        } else if (tipoGeracao === 'CC' || activeChat?.id_agente === 'cc') {
            return MICC
        } else {
            return MIRECON
        }
    }

    const [threadIdCheckpoint, setThreadIdCheckpoint] = useState<string | null>(null)
    const [chatId, setChatId] = useState<string | null>(null)
    const [numeroProcessoInicial, setNumeroProcessoInicial] = useState<string>('')
    const [partsProcesses, setPartsProcess] = useState<IDocumentoVotePartProcess[]>([])
    const [messages, setMessages] = useState<Message[]>([])
    const [responseMap, setResponseMap] = useState<{ [key: string]: any[] }>({})
    const [streamRunning, setStreamRunning] = useState<boolean | null>(null)
    const [codMsg, setCodMsg] = useState<string>('')
    const [mensagemElasticId, setMensagemElasticId] = useState<string>('')
    const [disableSelectParts, setDisableSelectParts] = useState<boolean>(false)
    const [isToInferirTipoDocumento, setIsToInferirTipoDocumento] = useState<boolean>(false)

    const profile = useUserInfo()
    const scrollArea = useRef<HTMLDivElement>(null)
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams ? true : false
    const hasScrolledUpOnce = useRef(false)
    const queryClient = useQueryClient()
    const { handleAlert } = useAlert()
    const [disableInput, setDisableInput] = useState<boolean>(false)
    const [disableSelectModel, setDisableSelectModel] = useState<boolean>(false)
    const [openShareModal, setOpenShareModal] = useState<boolean>(false)
    const [buttonNone, setButtonNone] = useState<boolean>(true)
    const [controller, setController] = useState<AbortController | null>(null)
    const [correlacaoChamadaId, setCorrelacaoChamadaId] = useState<string>('')

    const bufferRef = useRef<string>('')
    const bufferItensRef = useRef<IChunkResponse[]>([])
    const lastProcessedContentRef = useRef<string>('')

    const { handleOpenFeedbackDialog, feedbackDialogUI } = useFeedbackDialog(
        activeChat,
        setActiveChat,
        scrollArea,
        profile,
        (chatId, codMensagem, reacao) => {
            setMessages(prev =>
                prev.map(msg =>
                    msg.codigo === codMensagem ? { ...msg, feedback: { ...msg.feedback, reacao } as any } : msg
                )
            )
        }
    )

    const alteraMensagemTipoGeracao = () => {
        if (activeChat?.id && activeChat.mensagens.length > 0) {
            setMessages([getInitalMessageByTipoGeracao(), ...activeChat.mensagens])
        } else {
            setMessages([getInitalMessageByTipoGeracao()])
        }
    }

    const isChatOwner = activeChat?.usuario?.toLowerCase() === profile?.login.split('@')[0].toLowerCase()

    useEffect(() => {
        alteraMensagemTipoGeracao()
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [tipoGeracao])

    useEffect(() => {
        if (activeChat?.id && activeChat.mensagens.length > 0) {
            setMessages([getInitalMessageByTipoGeracao(), ...activeChat.mensagens])
            isToRenderPartsProcessComponent(activeChat)
            alteraMensagemTipoGeracao()
            if (activeChat.thread_id_checkpoint) {
                setThreadIdCheckpoint(activeChat.thread_id_checkpoint)
            } else {
                setThreadIdCheckpoint(null)
            }
        } else if (activeChat === null && !streamRunning) {
            handleLimparTela()
            setDisableInput(false)
            setDisableSelectParts(false)
            alteraMensagemTipoGeracao()
        } else if (activeChat?.id && activeChat.mensagens.length === 0) {
            console.warn('Active chat nova conversa')
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeChat])

    useEffect(() => {
        handleLimparTela()
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [])

    useEffect(() => {
        if (messages && messages.length > 0 && messages[messages.length - 1]) {
            messages[messages.length - 1].codigo = codMsg
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [codMsg])

    useEffect(() => {
        const handleResetVoto = () => {
            setThreadIdCheckpoint(null)
            setChatId(null)
            setNumeroProcessoInicial('')
            setPartsProcess([])
            setResponseMap({})
            setStreamRunning(null)
            setCodMsg('')
            setMensagemElasticId('')
            setDisableSelectParts(false)
            setIsToInferirTipoDocumento(true)
            setDisableInput(false)
            setDisableSelectModel(false)
            setMessages([getInitalMessageByTipoGeracao()])
            bufferRef.current = ''
            bufferItensRef.current = []
            lastProcessedContentRef.current = ''
        }

        window.addEventListener('resetVoto', handleResetVoto)
        window.addEventListener('resetAcordao', handleResetVoto)
        window.addEventListener('resetEmbargoDeclaracao', handleResetVoto)
        window.addEventListener('resetTCE', handleResetVoto)
        window.addEventListener('resetAC', handleResetVoto)
        window.addEventListener('resetCC', handleResetVoto)

        return () => {
            window.removeEventListener('resetVoto', handleResetVoto)
            window.removeEventListener('resetAcordao', handleResetVoto)
            window.removeEventListener('resetEmbargoDeclaracao', handleResetVoto)
            window.removeEventListener('resetTCE', handleResetVoto)
            window.removeEventListener('resetAC', handleResetVoto)
            window.removeEventListener('resetCC', handleResetVoto)
        }
    }, [tipoGeracao, getInitalMessageByTipoGeracao])

    const onParsed = (item: IChunkResponse) => {
        if (item) {
            bufferItensRef.current.push(item)
        }

        if (bufferItensRef.current.length > 0) {
            const itemsToProcess = [...bufferItensRef.current]
            bufferItensRef.current = []
            agruparChuncksPorTipo(itemsToProcess)
        }
    }

    const handleParsedChunk = (parsed: IChunkResponse) => {
        if (parsed.type_msg === EChunkResponseType.METADATA) {
            const parsedContent = JSON.parse(parsed.content)
            if (parsedContent.desabilitar_input) {
                setDisableInput(true)
            }
        }
        if (profile?.perfilDev && parsed.type_msg === EChunkResponseType.STEPS && !threadIdCheckpoint) {
            handleAlert('info', 'Buscando peças no e-tcu.')
        }
    }

    const processStreamDataNew = async (chunk: string, onParsed: (item: IChunkResponse) => void): Promise<void> => {
        bufferRef.current += chunk

        const parts = bufferRef.current.split('\n\n')
        bufferRef.current = parts.pop() ?? ''

        for (const part of parts) {
            const jsonStr = part.replace(/^data:\s*/, '').trim()
            if (!jsonStr) continue

            try {
                const parsed = JSON.parse(jsonStr) as IChunkResponse
                onParsed(parsed)
                handleParsedChunk(parsed)
            } catch (error) {
                console.error('Erro ao fazer parse de JSON:', jsonStr, error)
            }
        }
    }

    const getAgentId = (): string => {
        return getInitalMessageByTipoGeracao().agent_id ?? 'AGENT_ID_NOT_FOUND'
    }

    // Helper to parse and set parts process
    const parseAndSetPartsProcess = (data: any) => {
        const final_lista: IDocumentoVotePartProcess[] = []
        for (const item of data.lista) {
            const parsedItem = JSON.parse(item)
            final_lista.push(parsedItem)
        }
        setIsToInferirTipoDocumento(false)
        setPartsProcess(final_lista)
    }

    const handleThreadId = (data: any) => {
        const threadId = data.thread_id
        if (threadId && threadId !== '') {
            setThreadIdCheckpoint(threadId)
        } else {
            throw new BusinessException('ThreadId não encontrados na resposta do comando.')
        }
    }

    const handlePartsProcessError = (error: any) => {
        if (error instanceof BusinessException) {
            handleAlert('error', `${getMessage('msg.agenteVotoAtencao')}` + error.message)
        } else {
            console.error('erro: ', error)
        }
    }

    const isToRenderPartsProcessComponent = async (_activeChat: IChat) => {
        const lastSearchIndex = _activeChat.mensagens.map(m => m.conteudo ?? '').lastIndexOf('Pelo número que informou')

        const hasMessageWithPieces = _activeChat.mensagens.some(({ conteudo }) =>
            conteudo.startsWith('Pelo número que informou')
        )
        const hasMessageWithFinalMessage = _activeChat.mensagens.some(
            ({ conteudo, papel }) => conteudo.startsWith('✅ A solicitação de Voto') && papel === 'ASSISTANT'
        )
        const hasMessageWithVote = _activeChat.mensagens.some(({ papel }) => papel === 'ASSISTANT')

        if (_activeChat.id && hasMessageWithPieces) {
            try {
                let inputIndex = -1
                if (_activeChat.mensagens.length === 0 || lastSearchIndex === -1) {
                    inputIndex = 0
                } else {
                    inputIndex = lastSearchIndex - 1
                }

                if (inputIndex >= 0) {
                    const numeroProcesso = _activeChat.mensagens[inputIndex].conteudo

                    const componentConfig: IComponentConfig = {
                        chat_id: _activeChat.id,
                        agent_id: _activeChat.id_agente ?? 'voto',
                        component_name: 'PartsProcessLegacy',
                        content_data: [
                            {
                                numero_processo: numeroProcesso
                            }
                        ]
                    }

                    const commandBody: ICommandRequest = {
                        command: 'part_process_fetch_selected_command',
                        content_object: componentConfig
                    }

                    const response = await sendCommandComponentConfig(commandBody)
                    const data = response.data
                    handleThreadId(data)
                    parseAndSetPartsProcess(data)
                }
            } catch (error) {
                handlePartsProcessError(error)
            }
        }

        if (
            (hasMessageWithVote && tipoGeracao !== 'TCE' && tipoGeracao !== 'AC' && tipoGeracao !== 'CC') ||
            hasMessageWithFinalMessage
        ) {
            setDisableInput(true)
        }
    }

    const sendCommandUpsertConfigSelectedParts = async (_partsProcess: IDocumentoVotePartProcess[]) => {
        try {
            if (activeChat?.id && threadIdCheckpoint) {
                const selectedsPartsSync: IDocumentoVotePartProcess[] = []
                const commandBody: ICommandRequest = buildCommandBody(selectedsPartsSync, _partsProcess)
                const response = await sendCommandComponentConfig(commandBody)
                return response.data
            } else {
                throw new Error(`${getMessage('msg.agenteErroChatIdThreadIdCheckpoint')}`)
            }
        } catch (error) {
            handleAlert('error', `${getMessage('msg.agenteErroAlteracaoPecas')}`)
            console.error(`${getMessage('msg.agenteErroComponentConfig')}`, error)
        }
    }

    const sendCommandUpdateMessageChat = async (message: Message, _partsProcess: IDocumentoVotePartProcess[]) => {
        try {
            if (activeChat?.id && threadIdCheckpoint) {
                const selectedsPartsSync: IDocumentoVotePartProcess[] = []
                const commandBody: ICommandRequest = buildCommandBodyUpdateMessage(selectedsPartsSync, _partsProcess)

                const debouncedSendCommand = debounce(async (commandBody: ICommandRequest) => {
                    const response = await sendCommandComponentConfig(commandBody)
                    return response.data
                }, 100)

                const response = await sendCommandComponentConfig(commandBody)
                await debouncedSendCommand(commandBody)
                return response.data
            } else {
                throw new Error(`${getMessage('msg.agenteErroChatIdThreadIdCheckpoint')}`)
            }
        } catch (error) {
            handleAlert('error', `${getMessage('msg.agenteErroAlteracaoPecas')}`)
            console.error(`${getMessage('msg.agenteErroComponentConfig')}`, error)
        }
    }

    const buildCommandBody = (selectedsPartsSync: IDocumentoVotePartProcess[], _partsProcess) => {
        if (activeChat && threadIdCheckpoint) {
            for (const part of _partsProcess) {
                if (part.checked) {
                    selectedsPartsSync.push(part)
                }
            }

            const componentConfig: IComponentConfig = {
                chat_id: activeChat.id,
                agent_id: getAgentId(),
                component_name: 'PartsProcessLegacy',
                thread_id: threadIdCheckpoint,
                content_data: selectedsPartsSync
            }

            const commandBody: ICommandRequest = {
                command: 'part_process_upsert_command',
                content_object: componentConfig
            }
            return commandBody
        } else {
            throw new Error(`${getMessage('msg.agenteErroChatIdThreadIdCheckpoint')}`)
        }
    }

    const buildCommandBodyUpdateMessage = (selectedsPartsSync: IDocumentoVotePartProcess[], _partsProcess) => {
        if (activeChat && threadIdCheckpoint) {
            let count = 0
            for (const part of _partsProcess) {
                count++
                if (part.checked) {
                    selectedsPartsSync.push(part)
                }
                if (part.checked === false && count < 3) {
                    selectedsPartsSync.push(part)
                }
            }

            const componentConfig: IComponentConfig = {
                chat_id: activeChat.id,
                agent_id: getAgentId(),
                component_name: 'PartsProcessLegacy',
                thread_id: threadIdCheckpoint,
                content_data: [{ pecas: selectedsPartsSync, message_id: mensagemElasticId }]
            }

            const commandBody: ICommandRequest = {
                command: 'part_process_message_update_command',
                content_object: componentConfig
            }
            return commandBody
        } else {
            throw new Error(`${getMessage('msg.agenteErroChatIdThreadIdCheckpoint')}`)
        }
    }

    const handleLimparTela = () => {
        // Disparar o mesmo evento para reutilizar a lógica de reset
        window.dispatchEvent(new CustomEvent('resetVoto'))
    }

    const agruparChuncksPorTipo = (parsedResponse: IChunkResponse[]) => {
        const groupedResponse = parsedResponse.reduce((acc, item) => {
            if (!acc[item.type_msg]) {
                acc[item.type_msg] = []
            }
            acc[item.type_msg].push(item)
            return acc
        }, {})

        setResponseMap(groupedResponse)
        adicionarMensagensChatContent(groupedResponse)
        adicionarMensagensAlerta(groupedResponse)
        extrairMetadata(groupedResponse)
    }

    const adicionarMensagensAlerta = (parsedResponse: any) => {
        const alertMessages = parsedResponse[EChunkResponseType.MESSAGE]
        if (alertMessages) {
            alertMessages.forEach((message: IChunkResponse) => {
                const status =
                    message.status_node &&
                    ['success', 'info', 'warning', 'error'].includes(message.status_node.toLowerCase())
                        ? message.status_node.toLowerCase()
                        : 'info'
                handleAlert(status as 'success' | 'info' | 'warning' | 'error', message.content)
                setDisableInput(false)
            })
        }
    }

    const adicionarMensagensChatContent = (parsedResponse: any) => {
        const chatContentMessages = parsedResponse[EChunkResponseType.CHAT_CONTENT]
        const isLastChunkChatContent = Object.keys(parsedResponse).pop() === EChunkResponseType.CHAT_CONTENT

        const chatReasoningMessages = parsedResponse[EChunkResponseType.CHAT_REASONING]
        const isLastChunkChatReasoning = Object.keys(parsedResponse).pop() === EChunkResponseType.CHAT_REASONING

        let incomingContent = ''
        let incomingReasoning = ''
        let nodeName = ''

        // reasoning
        if (chatReasoningMessages && isLastChunkChatReasoning) {
            chatReasoningMessages.forEach((messageReasoning: any) => {
                incomingReasoning += messageReasoning.content
            })
        }

        // chat content
        if (chatContentMessages && isLastChunkChatContent) {
            chatContentMessages.forEach((message: any) => {
                incomingContent += message.content
                nodeName = message.node_name
            })

            // evita processar o mesmo conteúdo se já foi processado anteriormente
            if (incomingContent === lastProcessedContentRef.current) {
                return
            }
            lastProcessedContentRef.current = incomingContent

            // Definição dos Nós que são considerados ASSISTANT (Voto ou Histórico)
            const assistantNodes = ['GenerateVoteNode', 'GenerateHistoryHILNode', 'GenerateVoteTCENode']
            const isAssistant = assistantNodes.includes(nodeName)

            setMessages(prevMessages => {
                // Verifica se a última mensagem é do ASSISTANT para fazer o APPEND
                if (prevMessages.length > 0 && prevMessages[prevMessages.length - 1].papel === 'ASSISTANT') {
                    const updatedMessages = [...prevMessages]
                    const lastMessage = { ...updatedMessages[updatedMessages.length - 1] }

                    // CORREÇÃO: Verificação de duplicação no nível do append
                    if (lastMessage.conteudo?.endsWith(incomingContent)) {
                        return prevMessages
                    }

                    // APPEND: Concatena o novo pedaço ao texto existente
                    lastMessage.conteudo = (lastMessage.conteudo ?? '') + incomingContent

                    // Se houver raciocínio, concatena também
                    if (incomingReasoning) {
                        lastMessage.raciocinio = (lastMessage.raciocinio ?? '') + incomingReasoning
                    }

                    lastMessage.node_name = nodeName
                    updatedMessages[updatedMessages.length - 1] = lastMessage
                    return updatedMessages
                } else {
                    // CREATE: Cria nova mensagem se a anterior não for Assistant ou se for a primeira
                    return [
                        ...prevMessages,
                        {
                            id: prevMessages.length,
                            conteudo: incomingContent,
                            papel: isAssistant ? 'ASSISTANT' : 'SYSTEM',
                            arquivos_busca: 'Agente',
                            node_name: nodeName,
                            raciocinio: incomingReasoning
                        }
                    ]
                }
            })
            shouldScrollToBottom(true)
        }
    }

    // Helper to update parts process list with checked status
    const getUpdatedPartsProcessList = (
        partsProcessList: IDocumentoVotePartProcess[],
        selectedCodesArray: string[]
    ) => {
        return partsProcessList.map(part => {
            const isSelected = selectedCodesArray.some(code => String(code) === String(part.codigo))
            return { ...part, checked: isSelected }
        })
    }

    const extrairMetadata = (parsedResponse: any) => {
        const metadataMessages = parsedResponse.METADATA ?? []
        metadataMessages.forEach((message: any) => {
            const content = JSON.parse(message.content)
            if (content.code_msg) {
                setCodMsg(content.code_msg)
                return
            }

            setThreadIdCheckpoint(content.thread_id_checkpoint)
            setChatId(content.chat_id)
            setMensagemElasticId(content.mensagem_elastic_id)
            onInitNewChat({
                id: content.chat_id,
                mensagens: [],
                data_ultima_iteracao: new Date(),
                isStreamActive: false,
                isLoading: false
            })

            // são as peças que vem selecionadas por default(peças de interesse).
            const partsSelected = content.partsProcessSelected as IDocumentoVotePartProcess[]
            if (partsSelected) {
                const selectedCodesArray = partsSelected.map(part => String(part.codigo))
                // todas as peças disponíveis
                const partsProcessList = content.partsProcess as IDocumentoVotePartProcess[]
                const updatedPartsProcessList = getUpdatedPartsProcessList(partsProcessList, selectedCodesArray)
                setPartsProcess(updatedPartsProcessList)
                //setPartsProcessVisible(true)
            }
        })
    }

    const getSelectedModel = useCallback(async () => {
        const modelList = queryClient.getQueryData<ModelChat[]>(['modelChats'])
        return modelList?.find(model => model.selected)
    }, [queryClient])

    const handleRequestAndStreamData = async (body: string, _chatId, threadIdCheckpoint: string | null) => {
        bufferRef.current = ''
        bufferItensRef.current = []
        lastProcessedContentRef.current = ''

        const stream = await acionarVoto(body, _chatId, threadIdCheckpoint)
        const reader = stream.getReader()
        const decoder = new TextDecoder('utf-8')
        let done = false

        while (!done) {
            const { done: streamRunning, value } = await reader.read()
            done = streamRunning
            if (value) {
                const chunk = decoder.decode(value, { stream: true })
                await processStreamDataNew(chunk, onParsed)
            }
        }
        hasScrolledUpOnce.current = false
        void queryClient.invalidateQueries({ queryKey: ['recentChats'] })
    }

    const iniciarAgentvote = async (inputRef: React.RefObject<any>) => {
        try {
            if (tipoGeracao !== 'TCE' && tipoGeracao !== 'AC' && tipoGeracao !== 'CC') {
                setDisableInput(true)
            }
            setStreamRunning(true)
            setResponseMap({})

            // Verifica se inputRef.current existe antes de acessar
            const inputValue = inputRef.current?.value ?? ''

            setMessages(prevMessages => [
                ...prevMessages,
                { id: prevMessages.length, conteudo: inputValue, papel: 'USER' }
            ])
            const correlacaoId = uuidv4()
            setCorrelacaoChamadaId(correlacaoId)

            const modelo = await getSelectedModel()
            const body = bodyBuilder(threadIdCheckpoint, true, inputValue, modelo?.name, correlacaoId, tipoGeracao)

            if (inputRef.current) {
                inputRef.current.value = ''
            }
            setIsToInferirTipoDocumento(true)
            // Removido console.log('CHAT ID EM INITAGENTVOTE', chatId)
            await handleRequestAndStreamData(body, chatId, threadIdCheckpoint)

            if (inputValue) setNumeroProcessoInicial(inputValue)
        } catch (error) {
            handleAlert('error', 'Erro ao gerar o voto! erro: ' + error)
            console.error('Erro ao iniciar o agente de voto', error)
        } finally {
            if (inputRef.current) {
                inputRef.current.value = ''
            }
            setStreamRunning(false)
        }
    }

    const handleScroll = useCallback(() => {
        if (scrollArea.current) {
            const scrollableElement = scrollArea.current
            const hasCitationOpen = document.querySelector('.toggled')

            if (!hasCitationOpen) {
                const isAtBottom =
                    Math.abs(
                        scrollableElement.scrollHeight - scrollableElement.scrollTop - scrollableElement.clientHeight
                    ) < 1
                setButtonNone(isAtBottom)
            }
        }
    }, [scrollArea])

    const handleArrow = useCallback(() => {
        if (scrollArea.current) {
            scrollArea.current.scrollTo({
                top: scrollArea.current.scrollHeight,
                behavior: 'smooth'
            })
            handleScroll()
        }
    }, [handleScroll, scrollArea])

    const shouldScrollToBottom = useCallback(
        (force = false) => {
            if (scrollArea.current && (force || !hasScrolledUpOnce.current)) {
                scrollArea.current.scrollTo({
                    top: scrollArea.current.scrollHeight,
                    behavior: 'smooth'
                })
            }
        },
        [scrollArea]
    )

    const setNewPartsProcess = (updatedParts: IDocumentoVotePartProcess[]) => {
        setPartsProcess(updatedParts)
        setDisableSelectParts(false)
    }

    // Função auxiliar para contar tipos de documentos
    function countCheckedParts(partsProcesses: IDocumentoVotePartProcess[], tipo: string) {
        return partsProcesses.filter(
            part =>
                part.checked && part.tipo_documento_equivalente === ETipoDocumentoEquivalenteUtils.getKeyByValue(tipo)
        ).length
    }

    // Função auxiliar para validação de limites
    function validateLimits(counts, limitesPorTipos, tipoGeracao) {
        if (tipoGeracao === 'EMBARGO_DECLARACAO') {
            return (
                counts['Acórdão'] >= (limitesPorTipos?.EMBARGO_ACORDAO?.MIN ?? 0) &&
                counts['Voto (Acórdão)'] >= (limitesPorTipos?.EMBARGO_VOTO?.MIN ?? 0) &&
                counts['Relatório (Acórdão)'] >= (limitesPorTipos?.EMBARGO_RELATORIO?.MIN ?? 0) &&
                counts['Recurso - Inicial'] >= (limitesPorTipos?.EMBARGO_RECURSO?.MIN ?? 0)
            )
        }
        return counts['Instrução'] >= (limitesPorTipos?.INSTRUCAO?.MIN ?? 0)
    }

    const isGenerateVoteButtonEnabled = (() => {
        if (!partsProcesses || partsProcesses.length === 0) return false
        const _tipoGeracao = tipoGeracao ?? activeChat?.id_agente?.toUpperCase() ?? 'voto'
        const tipos = ['Instrução', 'Acórdão', 'Voto (Acórdão)', 'Relatório (Acórdão)', 'Recurso - Inicial']
        const counts = {}
        tipos.forEach(tipo => {
            counts[tipo] = countCheckedParts(partsProcesses, tipo)
        })
        const limitesPorTipos = getMaxLimitsDocsParts(_tipoGeracao)
        return validateLimits(counts, limitesPorTipos, _tipoGeracao)
    })()

    useEffect(() => {
        if (partsProcesses.some(part => part.checked)) {
            setDisableSelectParts(false)
        }
    }, [partsProcesses])

    const gerarVoto = async () => {
        try {
            setMessages(prevMessages => {
                const lastMessage = prevMessages[prevMessages.length - 1]
                if (lastMessage) {
                    const updatedMessage = { ...lastMessage }
                    lastMessage.pecas_processo = [...partsProcesses]
                    sendCommandUpdateMessageChat(updatedMessage, partsProcesses)
                }
                return prevMessages
            })
            setResponseMap({})
            setDisableSelectParts(true)
            setStreamRunning(true)
            setDisableSelectModel(true)

            const controller = new AbortController()
            setController(controller)
            const correlacaoId = uuidv4()
            setCorrelacaoChamadaId(correlacaoId)

            const codePartsSelected = partsProcesses
                .filter(p => p.checked)
                .map(p => ({
                    numero_documento: p.codigo,
                    tipo_documento_equivalente: p.tipo_documento_equivalente,
                    numero_ordem_peca: p.numero_ordem_peca,
                    tipo_documento: p.tipo_documento,
                    assunto: p.assunto
                }))

            const codePartsSelectedPayload = JSON.stringify(codePartsSelected)

            const modelo = await getSelectedModel()
            const body = bodyBuilder(
                threadIdCheckpoint,
                true,
                codePartsSelectedPayload,
                modelo?.name,
                correlacaoId,
                tipoGeracao
            )
            await handleRequestAndStreamData(body, chatId, threadIdCheckpoint)
        } catch (error) {
            if (error instanceof BusinessException) {
                handleAlert('warning', `${getMessage('msg.agenteVotoAtencao')}` + error.message)
                console.error(`${getMessage('msg.agenteErroGerarVoto')}`, error)
            } else {
                console.error(`${getMessage('msg.agente.erro.gerar.voto')}`, error)
            }
            //setPartsProcessVisible(true)
            setDisableSelectParts(false)
        } finally {
            setStreamRunning(false)
            setDisableSelectParts(false)
        }
    }

    useEffect(() => {
        const scrollAreaNode = scrollArea.current
        if (!hasScrolledUpOnce.current) {
            shouldScrollToBottom(true)
        }

        if (scrollAreaNode) {
            scrollAreaNode.addEventListener('scroll', handleScroll)
        }

        return () => {
            if (scrollAreaNode) {
                scrollAreaNode.removeEventListener('scroll', handleScroll)
            }
        }
    }, [messages, shouldScrollToBottom, handleScroll])

    const handleNewProcess = () => {
        setMessages(prevMessages => {
            const lastMessage = prevMessages[prevMessages.length - 1]

            if (lastMessage) {
                setThreadIdCheckpoint(null)
                const updatedMessage = { ...lastMessage }
                lastMessage.pecas_processo = [...partsProcesses]
                sendCommandUpdateMessageChat(updatedMessage, partsProcesses)
                if (lastMessage.conteudo !== NEW_PROCESS_SYSTEM_MESSAGE.conteudo) {
                    return [
                        ...prevMessages,
                        {
                            ...NEW_PROCESS_SYSTEM_MESSAGE,
                            conteudo: `${NEW_PROCESS_SYSTEM_MESSAGE.conteudo}`
                        }
                    ]
                }
            }
            return prevMessages
        })
        setDisableInput(false)
    }

    const onClickContinuar = (status: boolean) => {
        setOpenShareModal(false)
        if (!status) return
        onContinueConversation(shareId)
    }

    const onConfirmContinuar = () => {
        onClickContinuar(true)
    }

    const onRequestAdicionarAosMeusChats = () => {
        setOpenShareModal(true)
    }

    const lastSearchMessageIndex = messages.reduce((lastIndex, message, index) => {
        if (message.conteudo?.startsWith('Pelo número que informou')) {
            return index
        }
        return lastIndex
    }, -1)

    useEffect(() => {
        if (activeChat?.id && chatId !== activeChat.id) {
            setChatId(activeChat.id)
        }
    }, [activeChat?.id, chatId])

    const handleStopChat = () => {
        if (controller) {
            try {
                setActiveChat((prevChat: { mensagens: any[] }) => ({
                    ...prevChat,
                    isStreamActive: false,
                    isLoading: false,
                    mensagens:
                        prevChat?.mensagens.map(msg =>
                            msg.papel === 'ASSISTANT'
                                ? {
                                      ...msg,
                                      conteudo: msg.conteudo + ' **cancelado pelo usuário.**',
                                      isStreamActive: false
                                  }
                                : msg
                        ) ?? []
                }))
                controller.abort()
                setController(new AbortController())
            } catch (error) {
                console.error('error:', error)
            }
        }
    }

    const handleStopChatProcess = async () => {
        /**
         *  interage com endpoint de stopChatProcess somente em caso de ambientes com disponibilidade de instância do Redis
         *  remover em caso de testes com PUB/SUB com ambiente desenvolvimento local.
         */
        if (isLocalhost()) {
            handleStopChat()
        } else {
            const data = await sendStopChatProcess(correlacaoChamadaId)
            if (data?.status === 200) {
                handleStopChat()
            }
        }
    }

    return (
        <Box>
            <Toolbar />
            <Box className={`agente-voto ${inTeams ? 'agente-voto__teams' : ''}`}>
                <AgenteVotoHeader descricao={getDescricaoByTipoGeracao()} />

                <Box
                    key={`msg-box-message-${chatId}`}
                    className='agente-voto__scroll'
                    ref={scrollArea}>
                    <Box
                        key={'chat-box'}
                        className='agente-voto__container'
                        data-testid='chat-messages'>
                        <AgenteVotoAcoesTopo
                            activeChat={activeChat}
                            isSharedChat={isSharedChat}
                            onCompartilhar={handleStartShareChat}
                        />
                        {messages.map((message, index) => {
                            if (message.conteudo.startsWith('Pelo número que informou')) {
                                const nextMessage = messages[index + 1]
                                let disableAbsolute = false
                                if (nextMessage) {
                                    disableAbsolute = true
                                }
                                const messageIdUnique = message.id || `message-${index}`
                                const isLastSearch = index === lastSearchMessageIndex
                                let displayParts: IDocumentoVotePartProcess[]
                                if (message.pecas_processo && message.pecas_processo.length > 0) {
                                    displayParts = message.pecas_processo
                                } else if (isLastSearch) {
                                    displayParts = partsProcesses
                                } else {
                                    displayParts = []
                                }

                                const shouldRenderParts =
                                    displayParts.length > 0 &&
                                    (!streamRunning || (message.pecas_processo?.length ?? 0) > 0)
                                return (
                                    <React.Fragment key={messageIdUnique}>
                                        <Message
                                            key={message.codigo}
                                            profile={profile}
                                            isSharedChat={isSharedChat ?? false}
                                            shouldScrollToBottom={shouldScrollToBottom}
                                            message={message}
                                            scrollArea={scrollArea}
                                            activeChat={activeChat}
                                            setActiveChat={setActiveChat}
                                            isLoading={false}
                                            raciocinio={''}
                                            avatar={avatarImage}
                                            onOpenFeedbackDialog={handleOpenFeedbackDialog}
                                        />
                                        <Box className='agente-voto__container-pesquisa'>
                                            <If test={shouldRenderParts}>
                                                <PartsProcessList
                                                    partsProcess={displayParts}
                                                    setNewPartsProcess={setNewPartsProcess}
                                                    gerarVoto={gerarVoto}
                                                    handleNewProcess={handleNewProcess}
                                                    handleAlert={handleAlert}
                                                    disabled={disableSelectParts || disableAbsolute || !isLastSearch}
                                                    sendCommandUpsertConfigSelectedParts={
                                                        sendCommandUpsertConfigSelectedParts
                                                    }
                                                    isToInferirTipoDocumento={isToInferirTipoDocumento}
                                                    partsProcessVisible={true}
                                                    isGenerateVoteButtonEnabled={isGenerateVoteButtonEnabled}
                                                    profile={profile}
                                                    tipoGeracao={tipoGeracao ? tipoGeracao : 'VOTO'}
                                                    activeChat={activeChat ?? null}
                                                    threadIdCheckpoint={threadIdCheckpoint ?? ''}
                                                    messageIdUnique={messageIdUnique}
                                                    numeroProcessoInicial={numeroProcessoInicial}
                                                    getAgentId={getAgentId}
                                                    handleStopChatProcess={handleStopChatProcess}
                                                    streamRunning={streamRunning ?? false}
                                                />
                                            </If>
                                        </Box>
                                    </React.Fragment>
                                )
                            }
                            return (
                                <Message
                                    key={message.id || `message-${index}`}
                                    profile={profile}
                                    isSharedChat={isSharedChat ?? false}
                                    shouldScrollToBottom={shouldScrollToBottom}
                                    message={message}
                                    scrollArea={scrollArea}
                                    activeChat={activeChat}
                                    setActiveChat={setActiveChat}
                                    isLoading={false}
                                    raciocinio={message.raciocinio ?? ''}
                                    avatar={avatarImage}
                                    onOpenFeedbackDialog={handleOpenFeedbackDialog}
                                />
                            )
                        })}
                    </Box>
                </Box>
                <Box className='agente-voto__status'>
                    <StepStatus
                        streamRunning={streamRunning}
                        steps={[...(responseMap.STEPS ?? []), ...(responseMap.MESSAGE ?? [])]}
                    />
                </Box>
                <If test={profile.perfilDev}>
                    <Box>
                        <Fab
                            style={{ visibility: buttonNone ? 'hidden' : 'visible' }}
                            onClick={handleArrow}
                            className={`message-box__botao-rolagem ${buttonNone ? 'oculto' : ''}`}
                            size='small'
                            aria-label='add'>
                            <span className='icon-arrow-down' />
                        </Fab>
                    </Box>
                </If>

                <AgenteVotoInputAgent
                    activeChat={activeChat}
                    isSharedChat={isSharedChat}
                    disableInput={disableInput}
                    disableSelectModel={disableSelectModel}
                    hasThreadId={!!threadIdCheckpoint}
                    onUnArchiveChat={onUnArchiveChat}
                    acaoAoEnviarMensagem={iniciarAgentvote}
                    profile={profile}
                    streamRunning={streamRunning ?? false}
                    handleStopChatProcess={handleStopChatProcess}
                />

                <AgenteVotoAcoesCompartilhamento
                    activeChat={activeChat}
                    isChatOwner={isChatOwner}
                    isSharedChat={isSharedChat}
                    openShareModal={openShareModal}
                    onCloseModal={() => setOpenShareModal(false)}
                    onConfirmContinuar={onConfirmContinuar}
                    onGoToOriginalChat={onGoToOriginalChat}
                    onRequestAdicionarAosMeusChats={onRequestAdicionarAosMeusChats}
                />
                {feedbackDialogUI}
            </Box>
        </Box>
    )
}

export default AgenteVoto
