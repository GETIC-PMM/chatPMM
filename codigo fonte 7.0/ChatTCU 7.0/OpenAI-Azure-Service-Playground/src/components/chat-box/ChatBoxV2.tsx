import {
    atualizaBasesConhecimentosSelecionadoNoCache,
    getBasesConhecimentosByValue,
    getBasesConhecimentosSelecionadoDoCache
} from '../sidebar/history/BasesConhecimentosAccordion'
import React, { useCallback, useContext, useEffect, useRef, useState } from 'react'
import { ButtonUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'
import { v4 as uuidv4 } from 'uuid'

import { AlertColor, Box, Toolbar } from '@mui/material'
import { useQueryClient } from '@tanstack/react-query'

import { sendMsgToStreamV2 } from '../../infrastructure/api/fetch'
import { IChat, IMessageHistory, IStreamResponseErrorV2, IStreamStateV2 } from '../../infrastructure/utils/types'
import { AgentModel } from '../../shared/interfaces/AgentModel'
import { IFolder } from '../../shared/interfaces/Folder'
import { ModelChat } from '../../shared/interfaces/ModelChat'
import { ISelectedFiles } from '../../shared/interfaces/SelectedFiles'
import { setInitialTitle } from '../../shared/utils/Chat'
import { Environment, EnvironmentContext } from '../../context/AppContext'
import useChat from '../../hooks/useChat'
import { useFolder } from '../../hooks/useFolder'
import { useUpload } from '../../hooks/useUpload'
import { IUserInfo } from '../../hooks/useUserInfo'
import ContinueShareChatModal from './components/continue-share-chat-modal/ContinueShareChatModal'
import MessageToast from '../message-toast/MessageToast'
import If from '../operator/if'
import { setError } from './error/errorHandler'
import InputBox from './InputBox'
import MessageBox from './MessageBox'
import { createStreamParserV2, IStreamParserV2 } from './stream-utils'

import './ChatBox.scss'
import { usePreferences } from 'src/hooks/usePreferences'

export interface ChatBoxProps {
    profile: IUserInfo
    activeChat: IChat | null
    setActiveChat: any
    onInitNewChat: (newChat: IChat) => void
    updateChatStream: (updatedChat: IChat) => void
    onStreamEnd?: (chat: IChat) => void
    filesSelected: ISelectedFiles[]
    setFilesSelected: any
    onUnArchiveChat: (chat: IChat | null) => void
    onAlert: (severity: AlertColor | undefined, MessageToast: string, duration?: number) => void
    setSelectedAgent: (agent: AgentModel | undefined) => void
    selectedAgent: AgentModel | undefined
    isSharedChat: boolean
    shareId: string | null | undefined
    onGoToOriginalChat: (chat: IChat | null) => void
    onContinueConversation: (shareId: string | null | undefined) => void
    handleStartShareChat: (chat: IChat) => void
    isModelLocked: boolean
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
    toClearImages: boolean
    toClearLLMSettings: boolean
    handleOpenNewChatOrTab: (path: string, chat_id?: string) => void
}

const ChatBoxV2: React.FC<ChatBoxProps> = ({
    profile,
    activeChat,
    setActiveChat,
    onInitNewChat,
    updateChatStream,
    onStreamEnd,
    filesSelected,
    setFilesSelected,
    onUnArchiveChat,
    setSelectedAgent,
    onAlert,
    selectedAgent,
    isSharedChat,
    isModelLocked,
    setIsModelLocked,
    shareId,
    onGoToOriginalChat,
    onContinueConversation,
    handleStartShareChat,
    toClearImages,
    toClearLLMSettings,
    handleOpenNewChatOrTab
}) => {
    const [isShowSnack, setIsShowSnack] = useState(false)
    const [errorMsg, setErrorMsg] = useState('')
    const [openShareModal, setOpenShareModal] = useState<boolean>(false)
    const isChatLoading = activeChat?.isLoading || activeChat?.isStreamActive

    const [updatedFoldersFromChipsActions, setUpdatedFoldersFromChipsActions] = useState<IFolder[]>([])
    const textareaRef = useRef<HTMLTextAreaElement>(null)
    const scrollArea = useRef<HTMLDivElement>(null)

    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams

    const queryClient = useQueryClient()
    const { preferences, isLoading } = usePreferences()
    const chatHandler = useChat()
    const { getSelectedFileIds, getReadyFileIds } = useFolder()

    const foldersRef = useRef<IFolder[]>([])

    const { uploadedFiles } = useUpload()
    const [controller, setController] = useState<AbortController | null>(null)

    const streamParserRef = useRef<IStreamParserV2 | null>(null)

    const [promptSistema, setPromptSistema] = useState<string | undefined>(preferences?.prompt_sistema ?? undefined)
    const [temperatureChat, setTemperatureChat] = useState<number>(preferences?.temperature ?? 0)
    const [contextualizationChat, setContextualizationChat] = useState<number>(
        preferences?.trechos_contextualizacao ?? 15
    )
    const [reasoningEnabled, setReasoningEnabled] = useState<boolean>(true)
    const [webSearchEnabled, setWebSearchEnabled] = useState<boolean>(false)

    foldersRef.current = uploadedFiles

    const scrollToLastUserMessage = useCallback(() => {
        if (!scrollArea.current) return

        const hasCitationOpen = document.querySelector('.toggled')
        if (hasCitationOpen) return

        const userMessages = scrollArea.current.querySelectorAll('.message__item-prompt')

        if (userMessages && userMessages.length > 0) {
            const lastUserMessage = userMessages[userMessages.length - 1]
            lastUserMessage.scrollIntoView({
                behavior: 'smooth',
                block: 'start',
                inline: 'nearest'
            })
        }
    }, [])

    useEffect(() => {
        if (activeChat && activeChat.mensagens.length > 0) {
            const msg = activeChat.mensagens
            const especialista = msg[msg.length - 1]['especialista_utilizado']
                ? msg[msg.length - 1]['especialista_utilizado']
                : null
            const agent = especialista
                ? getBasesConhecimentosByValue(queryClient, especialista)
                : getBasesConhecimentosByValue(queryClient, activeChat.especialista_utilizado)
            atualizaBasesConhecimentosSelecionadoNoCache(queryClient, agent)
            setSelectedAgent(agent)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeChat])

    useEffect(() => {
        if (textareaRef.current) {
            focusInput()
        }
    }, [])

    const getSelectedModel = useCallback(async () => {
        const modelList: ModelChat[] | undefined = queryClient.getQueryData(['modelChats'])
        if (!modelList || modelList.length === 0) return undefined

        const selected = modelList.find(model => model.selected)
        if (selected) return selected

        if (activeChat?.modelo_selecionado) {
            const fromChat = modelList.find(
                m =>
                    m.display_name?.toLowerCase() === activeChat.modelo_selecionado?.toLowerCase() ||
                    m.name?.toLowerCase() === activeChat.modelo_selecionado?.toLowerCase()
            )
            if (fromChat) return fromChat
        }

        const defaultName = preferences?.llm_padrao
        if (defaultName) {
            const defaultModel = modelList.find(
                m =>
                    m.display_name?.toLowerCase() === defaultName.toLowerCase() ||
                    m.name?.toLowerCase() === defaultName.toLowerCase()
            )
            if (defaultModel) return defaultModel
        }

        return undefined
    }, [queryClient, activeChat, preferences])

    const submitChatMessage = async (manualPrompt?: string, base64Images?: string[], codMensagemRegerar?: string) => {
        let updatedChat: IChat
        let newMessageData: IMessageHistory[] = []
        const token = uuidv4()
        const arquivosSelecionados = getSelectedFiles(filesSelected)
        const arquivosSelecionadosProntos = getSelectedFilesStatusPronto(filesSelected)
        const modelSelected = await getSelectedModel()
        const selectedAgent = getBasesConhecimentosSelecionadoDoCache(queryClient)

        if (arquivosSelecionados.length > 0 || arquivosSelecionadosProntos.length > 0) {
            await atualizaBasesConhecimentosSelecionadoNoCache(
                queryClient,
                getBasesConhecimentosByValue(queryClient, null)
            )
        }

        const now = new Date()
        const correlacaoChamadaId = uuidv4()
        const newMessage: IMessageHistory = {
            chat_id: activeChat?.id ?? '',
            temp_chat_id: token,
            codigo: codMensagemRegerar ?? '',
            conteudo: manualPrompt ?? textareaRef.current!.value.trim(),
            papel: 'USER',
            data_envio: now,
            arquivos_selecionados: arquivosSelecionados,
            arquivos_selecionados_prontos: arquivosSelecionadosProntos,
            tool_selecionada: selectedAgent?.valueAgente,
            parametro_modelo_llm: modelSelected?.name,
            correlacao_chamada_id: correlacaoChamadaId,
            imagens: base64Images,
            config: selectedAgent,
            prompt_sistema: promptSistema,
            temperature: temperatureChat,
            top_documento: contextualizationChat,
            usar_raciocinio: reasoningEnabled && Boolean(modelSelected?.reasoning_support),
            usar_busca_web: webSearchEnabled && Boolean(modelSelected?.web_search_support)
        }

        localStorage.setItem('chat', JSON.stringify({ ...newMessage }))

        if (activeChat) {
            if (codMensagemRegerar) {
                const indexOriginal = activeChat.mensagens.findIndex(msg => msg.codigo === codMensagemRegerar)

                if (indexOriginal !== -1) {
                    newMessageData = activeChat.mensagens.slice(0, indexOriginal)
                } else {
                    newMessageData = [...activeChat.mensagens]
                }
            } else {
                newMessageData = [...activeChat.mensagens]
            }
            newMessageData.push(newMessage)
        } else {
            newMessageData = [newMessage]
        }

        if (!activeChat) {
            updatedChat = {
                id: '',
                temp_chat_id: token,
                mensagens: newMessageData,
                data_ultima_iteracao: now,
                isStreamActive: false,
                isLoading: true,
                titulo: setInitialTitle(newMessage.conteudo),
                especialista_utilizado: selectedAgent?.valueAgente,
                modelo_selecionado: modelSelected?.display_name,
                correlacaoChamadaId: correlacaoChamadaId
            }

            onInitNewChat(updatedChat)
        } else {
            updatedChat = {
                ...activeChat,
                isLoading: true,
                data_ultima_iteracao: now,
                isStreamActive: false,
                mensagens: newMessageData,
                especialista_utilizado: selectedAgent?.valueAgente,
                modelo_selecionado: modelSelected?.display_name,
                correlacaoChamadaId: correlacaoChamadaId
            }
        }

        setActiveChat(updatedChat)
        if (textareaRef.current) {
            textareaRef.current.value = ''
            textareaRef.current.value.trimStart()
            textareaRef.current.value.trimEnd()
        }

        adicionarTextoPadrao(newMessage)
        handleStream(updatedChat, newMessage)
    }

    const adicionarTextoPadrao = (newMessage: IMessageHistory) => {
        if (newMessage.imagens && newMessage.imagens.length > 0 && newMessage.conteudo === '') {
            newMessage.conteudo = 'Chat com imagem'
        }
    }

    const handleRemoveChatStorage = () => {
        localStorage.removeItem('chat')
    }

    const updateMessageMetadata = (streamState: IStreamStateV2, updatedChat: IChat, lastMessageIndex: number) => {
        if (!streamState.hasMetadata) return
        const msg = updatedChat.mensagens[lastMessageIndex]
        if (streamState.trechos?.length > 0) {
            msg.trechos = streamState.trechos
        }
        if (streamState.arquivos_busca) {
            msg.arquivos_busca = streamState.arquivos_busca
            updatedChat.arquivos_busca = streamState.arquivos_busca
        }
        if (streamState.chat_titulo && streamState.chat_titulo !== '') {
            updatedChat.titulo = streamState.chat_titulo
        }
        if (streamState.chat_id) {
            msg.chat_id = streamState.chat_id
        }
        if (streamState.codigo_response) {
            msg.codigo = streamState.codigo_response
        }
        if (streamState.codigo_prompt) {
            const prevMsg = updatedChat.mensagens[lastMessageIndex - 1]
            if (prevMsg) prevMsg.codigo = streamState.codigo_prompt
        }
        if (streamState.stream_finalizado) {
            msg.stream_finalizado = streamState.stream_finalizado
        }
        if (streamState.data_atualizacao_base_conhecimento) {
            msg.data_atualizacao_base_conhecimento = streamState.data_atualizacao_base_conhecimento
        }
        if (streamState.web_search_metadados) {
            msg.web_search_metadados = streamState.web_search_metadados
        }
        msg.is_stream_raciocionio_ativa = !streamState.hasContent && streamState.hasMetadata
    }

    const updateChatWithStreamResponseV2 = (
        streamState: IStreamStateV2,
        updatedChat: IChat,
        lastMessageIndex: number
    ) => {
        if (streamState.chat_id) {
            updatedChat.id = streamState.chat_id
        }

        const currentMsg = updatedChat.mensagens[lastMessageIndex]
        const updatedMsg = {
            ...currentMsg,
            isStreamActive: true,
            conteudo: streamState.response ? (currentMsg.conteudo ?? '') + streamState.response : currentMsg.conteudo,
            raciocinio: streamState.raciocinio
                ? (currentMsg.raciocinio ?? '') + streamState.raciocinio
                : currentMsg.raciocinio,
            steps:
                streamState.steps && streamState.steps.length > 0
                    ? [...(currentMsg.steps ?? []), ...streamState.steps]
                    : currentMsg.steps
        }

        updatedChat.mensagens = updatedChat.mensagens.map((m, i) => (i === lastMessageIndex ? updatedMsg : m))

        updateMessageMetadata(streamState, updatedChat, lastMessageIndex)

        updatedChat.isLoading = false
        updatedChat.isStreamActive = true
    }

    const handleErrorResponse = (response: Response, updatedChat: IChat, lastMessageIndex: number) => {
        updatedChat.mensagens.splice(lastMessageIndex - 1, 2)
        updateChatStream({ ...updatedChat, isLoading: false, isStreamActive: false })
        setIsShowSnack(true)
        const error = setError(response)
        setErrorMsg(error.statusText)

        if (error.status === 401) {
            setTimeout(() => window.location.reload(), 3000)
        }
    }

    const processStreamResponseV2 = (
        response: IStreamStateV2 | IStreamResponseErrorV2,
        updatedChat: IChat,
        lastMessageIndex: number
    ): boolean => {
        if ('status' in response && 'message' in response) {
            onAlert('error', response.message)
            updatedChat.mensagens.splice(lastMessageIndex - 1, 2)
            return true // sinaliza: encerra o stream
        }

        const hasContent = response.response || response.raciocinio || response.hasMetadata || response.hasSteps

        if (hasContent) {
            updateChatWithStreamResponseV2(response, updatedChat, lastMessageIndex)
            chatHandler.set(updatedChat)
            // Passa uma nova referência de objeto para garantir que o React detecte a mudança de estado.
            updateChatStream({ ...updatedChat })
            handleRemoveChatStorage()
        }

        return false
    }

    const checkDuplicateMessages = (messages: IMessageHistory[]) => {
        const tempIds = messages.map(msg => msg.temp_chat_id).filter(Boolean)
        const codigos = messages.map(msg => msg.codigo).filter(Boolean)
        const duplicateTempIds = tempIds.filter((id, index) => tempIds.indexOf(id) !== index)
        const duplicateCodigos = codigos.filter((id, index) => codigos.indexOf(id) !== index)

        return {
            hasDuplicates: duplicateTempIds.length > 0 || duplicateCodigos.length > 0,
            duplicateTempIds,
            duplicateCodigos,
            totalMessages: messages.length,
            userMessages: messages.filter(m => m.papel === 'USER').length,
            assistantMessages: messages.filter(m => m.papel === 'ASSISTANT').length
        }
    }

    const handleStreamError = (error: any) => {
        if (error.name === 'AbortError') {
            streamParserRef.current?.clearPartialData()
            if (error.message?.includes('timeout') || error.message?.includes('SSL')) {
                onAlert(
                    'warning',
                    'Timeout de conexão detectado. Isso pode ser devido a problemas temporários de conectividade.',
                    8000
                )
            }
            return
        }
        if (error.codigo === 408) {
            onAlert('error', error.mensagem)
            return
        }
        if (error.message?.includes('SSL') || error.message?.includes('timeout')) {
            onAlert('warning', 'Problema de conectividade detectado. Tente novamente em alguns instantes.', 6000)
            console.warn('SSL/Timeout error:', error)
            return
        }
        console.error('Fetch error não identificado:', error)
    }

    const handleStream = async (updatedChat: IChat, newMessage: IMessageHistory) => {
        const newAssistentMessage: IMessageHistory = {
            chat_id: '',
            codigo: '',
            conteudo: '',
            papel: 'ASSISTANT',
            data_envio: new Date(),
            codigo_prompt: '',
            isStreamActive: false,
            arquivos_selecionados: newMessage.arquivos_selecionados,
            arquivos_selecionados_prontos: newMessage.arquivos_selecionados_prontos,
            parametro_modelo_llm: updatedChat.modelo_selecionado,
            raciocinio: '',
            steps: []
        }

        updatedChat.mensagens.push(newAssistentMessage)
        const controller = new AbortController()
        setController(controller)
        const lastMessageIndex = updatedChat.mensagens.length - 1

        const isSecondResponseOrMore = updatedChat.mensagens.length >= 4

        const streamParser = createStreamParserV2()
        streamParserRef.current = streamParser

        try {
            const response = await sendMsgToStreamV2(newMessage, controller.signal)

            if (!response?.body || response.status !== 200) {
                handleErrorResponse(response, updatedChat, lastMessageIndex)
                return
            }

            const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
            let result = await reader.read()
            let chunksProcessados = 0
            let totalResponses = 0
            let streamShouldStop = false

            while (!result.done) {
                // eslint-disable-next-line @typescript-eslint/no-unused-vars
                chunksProcessados++
                const streamResponses = streamParser.parseStreamDataV2(result.value, updatedChat)
                // eslint-disable-next-line @typescript-eslint/no-unused-vars
                totalResponses += streamResponses.length

                for (const response of streamResponses) {
                    const shouldStop = processStreamResponseV2(response, updatedChat, lastMessageIndex)
                    if (shouldStop) {
                        streamShouldStop = true
                        break
                    }
                }

                if (streamShouldStop) break

                // Se o backend sinalizou DONE mas não fechou a conexão HTTP (comportamento comum
                // em chats com chat_id existente), encerra o loop aqui para não bloquear
                // o reader.read() indefinidamente, o que manteria isStreamActive=true na UI.
                if (streamParser.isStreamDone()) break

                result = await reader.read()
            }

            if (streamShouldStop) {
                await reader.cancel()
                const finalChat: IChat = { ...updatedChat, isLoading: false, isStreamActive: false }
                updateChatStream(finalChat)
                onStreamEnd?.(finalChat)
                focusInput()
                return
            }

            // Cancela o reader quando o loop encerrou pelo evento DONE do backend,
            // mas a conexão HTTP ainda pode estar aberta — evita memory/resource leak.
            if (streamParser.isStreamDone() && !result.done) {
                try {
                    await reader.cancel()
                } catch (error) {
                    console.warn('Erro ao cancelar reader — o stream pode já ter encerrado:', error)
                }
            }

            if (!isSecondResponseOrMore) {
                handleOpenNewChatOrTab('history', updatedChat.id)
                void queryClient.invalidateQueries({ queryKey: ['recentChats'] })
            }

            const duplicateCheck = checkDuplicateMessages(updatedChat.mensagens)
            if (duplicateCheck.hasDuplicates) {
                console.error('DUPLICAÇÃO DETECTADA ao finalizar stream:', duplicateCheck)
            }

            if (updatedChat.mensagens?.length > 0) {
                updatedChat.mensagens = updatedChat.mensagens.map((msg, index) =>
                    index === lastMessageIndex
                        ? {
                              ...msg,
                              isStreamActive: false,
                              is_stream_raciocionio_ativa: false
                          }
                        : msg
                )
            }

            const finalChat: IChat = { ...updatedChat, isLoading: false, isStreamActive: false }
            updateChatStream(finalChat)
            onStreamEnd?.(finalChat)
            focusInput()

            if (isSecondResponseOrMore) {
                requestAnimationFrame(() => {
                    requestAnimationFrame(() => {
                        scrollToLastUserMessage()
                    })
                })
            }
        } catch (error: any) {
            handleStreamError(error)
        }
    }

    const markLastAssistantMessageAsCancelled = (chat: IChat | null) => {
        if (!chat) return chat

        let lastAssistantMessageIndex = -1

        for (let index = chat.mensagens.length - 1; index >= 0; index--) {
            if (chat.mensagens[index].papel === 'ASSISTANT') {
                lastAssistantMessageIndex = index
                break
            }
        }

        if (lastAssistantMessageIndex === -1) {
            return {
                ...chat,
                isStreamActive: false,
                isLoading: false
            }
        }

        return {
            ...chat,
            isStreamActive: false,
            isLoading: false,
            mensagens: chat.mensagens.map((msg, index) =>
                index === lastAssistantMessageIndex
                    ? {
                          ...msg,
                          conteudo: '**cancelado pelo usuário.**',
                          isStreamActive: false
                      }
                    : msg
            )
        }
    }

    const handleStopChat = () => {
        if (controller) {
            try {
                const cancelledChat = markLastAssistantMessageAsCancelled(activeChat)

                if (cancelledChat) {
                    setActiveChat(cancelledChat)
                    updateChatStream(cancelledChat)
                }

                controller.abort()
                setController(new AbortController())
            } catch (error) {
                if (error instanceof Error && error.name === 'AbortError') {
                    console.warn('Fetch aborted')
                } else {
                    console.error('Fetch error:', error)
                }
            } finally {
                queryClient.invalidateQueries({ queryKey: ['recentChats'] })
            }
        }
    }

    const getSelectedFiles = (selectedFiles: ISelectedFiles[] = []): string[] => {
        return getSelectedFileIds(selectedFiles)
    }

    const getSelectedFilesStatusPronto = (selectedFiles: ISelectedFiles[] = []): string[] => {
        return getReadyFileIds(selectedFiles)
    }

    const focusInput = () => {
        setTimeout(() => {
            if (textareaRef.current) textareaRef.current.focus()
        }, 1000)
    }

    const onClickContinuar = (status: boolean) => {
        setOpenShareModal(false)

        if (!status) {
            return
        }

        onContinueConversation(shareId)
    }

    const isChatOwner = activeChat?.usuario?.toLowerCase() === profile?.login.split('@')[0].toLowerCase()

    const getSelectedModelFromActiveChat = useCallback(() => {
        if (activeChat && activeChat.mensagens.length > 0) {
            return activeChat.mensagens[activeChat.mensagens.length - 1].parametro_modelo_llm
        }

        return undefined
    }, [activeChat])

    useEffect(() => {
        if (!isLoading && preferences) {
            setTemperatureChat(preferences.temperature)
            setContextualizationChat(preferences.trechos_contextualizacao)
            setPromptSistema(preferences.prompt_sistema ?? undefined)
        }
    }, [preferences, isLoading])

    return (
        <>
            <Box>
                <Toolbar />
                <Box className={`chat-box ${inTeams ? 'chat-box__teams' : ''}`}>
                    <MessageBox
                        chat={activeChat}
                        setChat={setActiveChat}
                        isSharedChat={isSharedChat}
                        profile={profile}
                        scrollArea={scrollArea}
                        submitChatMessage={submitChatMessage}
                        stopTyping={handleStopChat}
                        handleStartShareChat={handleStartShareChat}
                    />

                    <If test={!activeChat?.arquivado && !isSharedChat}>
                        <InputBox
                            activeChat={activeChat}
                            chat={activeChat}
                            chatHandler={chatHandler}
                            filesSelected={filesSelected}
                            foldersRef={foldersRef}
                            setChat={setActiveChat}
                            setFilesSelected={setFilesSelected}
                            setUpdatedFoldersFromChipsActions={setUpdatedFoldersFromChipsActions}
                            submitChatMessage={submitChatMessage}
                            textareaRef={textareaRef}
                            profile={profile}
                            abortStream={handleStopChat}
                            selectedAgent={selectedAgent}
                            setSelectedAgent={setSelectedAgent}
                            isSharedChat={isSharedChat}
                            isChatLoading={isChatLoading}
                            isModelLocked={isModelLocked}
                            setIsModelLocked={setIsModelLocked}
                            getSelectedModelFromActiveChat={getSelectedModelFromActiveChat}
                            toClearImages={toClearImages}
                            toClearLLMSettings={toClearLLMSettings}
                            setPromptSistema={setPromptSistema}
                            temperatureChat={temperatureChat}
                            contextualizationChat={contextualizationChat}
                            setTemperatureChat={setTemperatureChat}
                            setContextualizationChat={setContextualizationChat}
                            updatedFoldersFromChipsActions={updatedFoldersFromChipsActions}
                            reasoningEnabled={reasoningEnabled}
                            webSearchEnabled={webSearchEnabled}
                            setReasoningEnabled={setReasoningEnabled}
                            setWebSearchEnabled={setWebSearchEnabled}
                        />
                    </If>
                    <If test={activeChat?.arquivado && !isSharedChat}>
                        <Box
                            key={`button_${activeChat?.id}`}
                            className={'chat-box__botao-desarquivar'}>
                            <ButtonUnio
                                size='medium'
                                disableElevation
                                variant='contained'
                                onClick={() => {
                                    onUnArchiveChat(activeChat)
                                }}>
                                {formatMessage('label.desarquivar')}
                            </ButtonUnio>
                        </Box>
                    </If>

                    {isSharedChat && activeChat && (
                        <Box className='chat-box__shared-actions'>
                            <ButtonUnio
                                disableElevation
                                variant='contained'
                                onClick={() =>
                                    isChatOwner ? onGoToOriginalChat(activeChat) : setOpenShareModal(true)
                                }>
                                {isChatOwner ? 'Ver chat original' : 'Continuar chat'}
                            </ButtonUnio>
                        </Box>
                    )}
                </Box>
            </Box>
            <MessageToast
                severity='warning'
                show={isShowSnack}
                msg={errorMsg}
                onClose={() => setIsShowSnack(false)}
            />

            <ContinueShareChatModal
                open={openShareModal}
                onClose={() => setOpenShareModal(false)}
                onCancel={() => setOpenShareModal(false)}
                onConfirm={() => onClickContinuar(true)}
            />
        </>
    )
}

export default ChatBoxV2
