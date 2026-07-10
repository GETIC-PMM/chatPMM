import { v4 as uuidv4 } from 'uuid'
import { IChunkResponse } from '../../../../shared/interfaces/AgentPageInterfaces'
import { EChunkResponseType } from '../../../../shared/enums/AgentPageEnums'
import { IGabiState, IGabiActions } from '../types/GabiTypes'
import { IChat } from '../../../../infrastructure/utils/types'
import { agruparChuncksPorTipo } from '../services/GabiStreamService'

export class GabiProcessor {
    private buffer = ''
    private readonly bufferItens: IChunkResponse[] = []
    private bufferContentMsg = ''
    private bufferRaciocinioMsg = ''

    private readonly state: IGabiState
    private readonly actions: IGabiActions
    private readonly updateChatStream?: (updatedChat: IChat) => void
    private readonly shouldScrollToBottom: (force?: boolean) => void
    private readonly handleAlert: (type?: string, message?: string) => void
    private readonly onInitNewChat?: (newChat: IChat) => void

    private correlacaoChamadaId: string | undefined
    private handleStopGabi: () => void = () => {}

    constructor(
        state: IGabiState,
        actions: IGabiActions,
        updateChatStream?: (updatedChat: IChat) => void,
        shouldScrollToBottom?: (force?: boolean) => void,
        handleAlert?: (type?: string, message?: string) => void,
        onInitNewChat?: (newChat: IChat) => void
    ) {
        this.state = state
        this.actions = actions
        this.updateChatStream = updateChatStream
        this.shouldScrollToBottom = shouldScrollToBottom ?? (() => {})
        this.handleAlert = handleAlert ?? (() => {})
        this.onInitNewChat = onInitNewChat
    }

    async processStreamDataNew(chunk: string, correlacaoId?: string, handleStopGabi?: () => void): Promise<void> {
        this.handleStopGabi = handleStopGabi ?? (() => {})
        this.correlacaoChamadaId = correlacaoId
        this.buffer += chunk

        const parts = this.buffer.split('\n\n')
        this.buffer = parts.pop() ?? ''

        for (const part of parts) {
            const jsonStr = part.replace(/^data:\s*/, '').trim()

            if (!jsonStr) continue

            try {
                const parsed = JSON.parse(jsonStr) as IChunkResponse
                this.onParsed(parsed)
            } catch (error) {
                console.error('Erro ao fazer parse de JSON:', jsonStr, error)
                this.handleAlert('error', 'Erro no processamento de dados. Por favor, tente novamente.')
            }
        }
    }

    private onParsed(item: IChunkResponse): void {
        if (item) {
            this.bufferItens.push(item)
        }

        if (this.bufferItens.length > 0) {
            agruparChuncksPorTipo(
                this.bufferItens,
                this.actions.setResponseMap,
                this.adicionarMensagensChatContent.bind(this),
                this.extrairMetadata.bind(this),
                this.handleAlert,
                this.extrairSteps
            )
            this.bufferItens.length = 0
        }
    }

    private adicionarMensagensChatContent(parsedResponse: any): void {
        const chatContentMessages = [
            ...(parsedResponse[EChunkResponseType.CHAT_CONTENT] ?? []),
            ...(parsedResponse[EChunkResponseType.MESSAGE] ?? [])
        ]

        const chatReasoningMessages = parsedResponse[EChunkResponseType.CHAT_REASONING]
        const isLastChunkChatReasoning = Object.keys(parsedResponse).pop() === EChunkResponseType.CHAT_REASONING

        let msg = ''
        let node = ''

        if (chatReasoningMessages && isLastChunkChatReasoning) {
            chatReasoningMessages.forEach((messageReasoning: any) => {
                this.bufferRaciocinioMsg += messageReasoning.content
            })
        }

        if (chatContentMessages) {
            chatContentMessages.forEach((message: any) => {
                msg = msg + message.content
                node = message.node_name
                this.bufferContentMsg += message.content
            })

            this.actions.setMessages(prevMessages => {
                let updatedMessages

                if (prevMessages.length > 0 && prevMessages[prevMessages.length - 1].papel === 'ASSISTANT') {
                    updatedMessages = [...prevMessages]
                    const lastMessage = updatedMessages[updatedMessages.length - 1]
                    lastMessage.conteudo = this.bufferContentMsg
                    lastMessage.arquivos_busca = 'Agente'
                    lastMessage.node_name = node
                    lastMessage.raciocinio = this.bufferRaciocinioMsg
                } else {
                    updatedMessages = [
                        ...prevMessages,
                        {
                            codigo: uuidv4(),
                            conteudo: msg,
                            papel: 'ASSISTANT',
                            arquivos_busca: 'Agente',
                            node_name: node,
                            raciocinio: this.bufferRaciocinioMsg
                        }
                    ]
                }

                return updatedMessages
            })

            this.shouldScrollToBottom(true)
        }
    }

    private extrairSteps(parsedResponse: any): void {
        const stepsMessages = [...(parsedResponse[EChunkResponseType.STEPS] ?? [])]

        if (stepsMessages.length === 0) return

        stepsMessages.forEach((message: any) => {
            try {
                let msg = message
                if (typeof message === 'string') {
                    msg = JSON.parse(message)
                }
                if (msg.node_name?.startsWith('executar_agente_cancelado-')) {
                    // ele também cancela via solicitação do usuário. Seguir fluxo stop via InputAgentGabi.
                    console.log('Agente cancelado por evento STEP, resetando estado da Gabi.')
                    this.handleStopGabi()
                }
            } catch (error) {
                if (message?.content) {
                    console.log('Steps extraídos em erro:', message)
                }
            }
        })
    }

    private extrairMetadata(parsedResponse: any): void {
        const metadataMessages = parsedResponse.METADATA ?? []

        if (metadataMessages.length === 0) return

        metadataMessages.forEach((message: any) => {
            const content = JSON.parse(message.content)

            if (content.codigo_response) {
                this.actions.setMessages(prev => {
                    const updatedMessages = [...prev]

                    if (
                        updatedMessages &&
                        updatedMessages.length > 0 &&
                        updatedMessages[updatedMessages.length - 1].papel === 'ASSISTANT'
                    ) {
                        updatedMessages[updatedMessages.length - 2].codigo = content.codigo_prompt
                        updatedMessages[updatedMessages.length - 1].codigo = content.codigo_response
                    }

                    return updatedMessages
                })
            }

            if (content.chat_id) {
                const newChat: IChat = {
                    id: content.chat_id,
                    titulo: content.titulo,
                    mensagens: this.state.messages,
                    data_ultima_iteracao: new Date(),
                    isStreamActive: false,
                    isLoading: false,
                    correlacaoChamadaId: this.correlacaoChamadaId
                }

                this.actions.setChatId(content.chat_id)
                this.actions.setChat(() => newChat)
                this.actions.setIsSelectedFileDisabled(false)

                // Chamar onInitNewChat para sincronizar com o activeChat prop
                this.onInitNewChat?.(newChat)
            }

            if (content.trechos_utilizados) {
                this.actions.setMessages(prev => {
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
                this.actions.setInputBoxOn(() => true)
            }

            this.actions.setMessages(currentMessages => {
                this.actions.setChat(prev => {
                    if (prev) {
                        return {
                            ...prev,
                            mensagens: [...currentMessages]
                        }
                    }
                    return prev
                })

                return currentMessages
            })
            this.actions.setIsSelectedFileDisabled(true)
        })
    }

    resetBuffers(): void {
        this.buffer = ''
        this.bufferContentMsg = ''
        this.bufferRaciocinioMsg = ''
        this.bufferItens.length = 0
    }
}
