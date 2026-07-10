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

import { sendMsgToStream } from '../../infrastructure/api/fetch'
import { IChat, IMessageHistory, IStreamResponse, IStreamResponseError } from '../../infrastructure/utils/types'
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
import { clearPartialData, parseStreamData } from './stream-utils'

import './ChatBox.scss'

export interface ChatBoxProps {
    profile: IUserInfo
    activeChat: IChat | null
    setActiveChat: any
    onInitNewChat: (newChat: IChat) => void
    updateChatStream: (updatedChat: IChat) => void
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
    //handleClikShowSidebar: () => void
    isModelLocked: boolean
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
    toClearImages: boolean
    toClearLLMSettings: boolean
}

const ChatBox: React.FC<ChatBoxProps> = ({
    profile,
    activeChat,
    setActiveChat,
    onInitNewChat,
    updateChatStream,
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
    //handleClikShowSidebar,
    toClearImages,
    toClearLLMSettings
}) => {
    const [buttonNone, setButtonNone] = useState<boolean>(true)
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

    const chatHandler = useChat()
    const { getSelectedFileIds, getReadyFileIds } = useFolder()

    const foldersRef = useRef<IFolder[]>([])

    let hasScrolledUpOnce = false

    const { uploadedFiles } = useUpload()
    const [controller, setController] = useState<AbortController | null>(null)

    const [promptSistema, setPromptSistema] = useState<string | undefined>(undefined)
    const [temperatureChat, setTemperatureChat] = useState<number>(0)
    const [contextualizationChat, setContextualizationChat] = useState<number>(15)

    const [chatAuxiliarRenderizavel, setChatAuxiliarRenderizavel] = useState<IChat | null>(null)
    const prevChatIdRef = useRef<string>('')
    const prevMsgLengthRef = useRef<number>(0)
    const [reasoningEnabled, setReasoningEnabled] = useState<boolean>(true)
    const [webSearchEnabled, setWebSearchEnabled] = useState<boolean>(false)

    foldersRef.current = uploadedFiles

    useEffect(() => {
        if (!activeChat) {
            return
        }

        const currentChatId = activeChat.id ?? ''
        const currentMsgLength = activeChat.mensagens?.length ?? 0

        if (currentChatId !== prevChatIdRef.current || currentMsgLength !== prevMsgLengthRef.current) {
            setActiveChat(activeChat)
            prevChatIdRef.current = currentChatId
            prevMsgLengthRef.current = currentMsgLength
        }

        if (activeChat.mensagens && activeChat.mensagens.length > 0) {
            const msg = activeChat.mensagens
            const especialista = msg[msg.length - 1]['especialista_utilizado']
                ? msg[msg.length - 1]['especialista_utilizado']
                : null
            const newAgent = especialista
                ? getBasesConhecimentosByValue(queryClient, especialista)
                : getBasesConhecimentosByValue(queryClient, activeChat.especialista_utilizado)

            if (selectedAgent?.valueAgente !== newAgent?.valueAgente) {
                if (newAgent) {
                    atualizaBasesConhecimentosSelecionadoNoCache(queryClient, newAgent)
                }
                setSelectedAgent(newAgent)
            }
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeChat?.id, activeChat?.mensagens?.length])

    useEffect(() => {
        if (textareaRef.current) {
            focusInput()
        }
    }, [])

    useEffect(() => {
        setTimeout(() => {
            if (scrollArea.current?.scrollTo) {
                scrollArea.current.scrollTo(0, scrollArea.current.scrollHeight)
            }
        }, 0)
    }, [activeChat?.mensagens.length])

    useEffect(() => {
        setChatAuxiliarRenderizavel(activeChat)
        const scrollableElement = scrollArea.current
        if (scrollableElement) {
            scrollableElement.addEventListener('scroll', handleScroll)
            return () => {
                scrollableElement.removeEventListener('scroll', handleScroll)
            }
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeChat])

    const handleScroll = useCallback(() => {
        if (scrollArea.current && activeChat) {
            const scrollableElement = scrollArea.current

            // Check if there's an open citation
            const hasCitationOpen = document.querySelector('.toggled')

            if (!hasCitationOpen) {
                // Check if we're at the bottom of the scroll
                const isAtBottom =
                    Math.abs(
                        scrollableElement.scrollHeight - scrollableElement.scrollTop - scrollableElement.clientHeight
                    ) < 1

                // Update the button visibility only when the scroll position has actually changed
                setButtonNone(isAtBottom)
            }
        }
    }, [activeChat])

    const shouldScrollToBottom = () => {
        if (scrollArea.current) {
            const scrollElement = scrollArea.current
            const isNearBottom =
                scrollElement.scrollHeight - scrollElement.scrollTop <= scrollElement.clientHeight + 100

            if (isNearBottom || !hasScrolledUpOnce) {
                scrollElement.scrollTo(0, scrollElement.scrollHeight)
                hasScrolledUpOnce = false
            }
        }
    }

    const getSelectedModel = useCallback(async () => {
        const modelList: ModelChat[] | undefined = await queryClient.getQueryData(['modelChats'])
        return modelList?.find(model => model.selected)
    }, [queryClient])

    const submitChatMessage = async (manualPrompt?: string, base64Images?: string[]) => {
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
            codigo: '',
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
        newMessageData = activeChat ? [...activeChat.mensagens, newMessage] : [newMessage]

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
                modelo_selecionado: modelSelected?.name,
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
                modelo_selecionado: modelSelected?.name,
                correlacaoChamadaId: correlacaoChamadaId
            }
        }

        setActiveChat(updatedChat)
        if (textareaRef.current) {
            textareaRef.current.value = ''
            textareaRef.current.value.trimStart()
            textareaRef.current.value.trimEnd()
        }

        handleStream(updatedChat, newMessage)
    }

    const handleRemoveChatStorage = () => {
        localStorage.removeItem('chat')
    }

    const updateChatWithStreamResponse = (r: IStreamResponse, updatedChat: IChat, lastMessageIndex: number) => {
        updatedChat.id = r.chat_id
        updatedChat.mensagens[lastMessageIndex].isStreamActive = true
        try {
            const parsedResponse = JSON.parse(r.response ?? '')

            if (parsedResponse && typeof parsedResponse === 'object' && 'raciocinio' in parsedResponse) {
                updatedChat.mensagens[lastMessageIndex].raciocinio += parsedResponse.raciocinio ?? ''
            } else {
                updatedChat.mensagens[lastMessageIndex].conteudo += r.response
            }
        } catch {
            updatedChat.mensagens[lastMessageIndex].conteudo += r.response
        }
        updatedChat.mensagens[lastMessageIndex].trechos = r.trechos
        updatedChat.mensagens[lastMessageIndex].arquivos_busca = r.arquivos_busca
        updatedChat.titulo = r.chat_titulo !== '' ? r.chat_titulo : updatedChat.titulo
        updatedChat.mensagens[lastMessageIndex].chat_id = r.chat_id
        updatedChat.mensagens[lastMessageIndex].codigo = r.codigo_response
        updatedChat.mensagens[lastMessageIndex - 1].codigo = r.codigo_prompt
        updatedChat.isLoading = false
        updatedChat.isStreamActive = true
        updatedChat.arquivos_busca = r.arquivos_busca
        updatedChat.mensagens[lastMessageIndex].data_atualizacao_base_conhecimento =
            r.data_atualizacao_base_conhecimento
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

    const processStreamResponse = (
        response: IStreamResponse | IStreamResponseError,
        updatedChat: IChat,
        lastMessageIndex: number
    ) => {
        if ('status' in response && 'message' in response) {
            onAlert('error', response.message)
            updatedChat.mensagens.splice(lastMessageIndex - 1, 2)
            return
        }
        updateChatWithStreamResponse(response, updatedChat, lastMessageIndex)
        chatHandler.set(updatedChat)
        // é necessário criar um novo objeto que não aciona a cadeia de renderização no pai
        // sendo assim esse auxiliar é quem aciona a renderização no filho e não propaga a alteração para o pai
        // o que aumenta a performance, evitar usar o método 'updateChatStream' que atualiza o chat no pai
        setChatAuxiliarRenderizavel({ ...updatedChat, mensagens: [...updatedChat.mensagens] })
        handleRemoveChatStorage()
        shouldScrollToBottom()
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
            raciocinio: ''
        }

        updatedChat.mensagens.push(newAssistentMessage)
        const controller = new AbortController()
        setController(controller)
        const lastMessageIndex = updatedChat.mensagens.length - 1

        setTimeout(() => {
            if (scrollArea.current) {
                const userMessages = document.querySelectorAll('.message__item-prompt')
                if (userMessages.length > 0) {
                    const lastUserMessage = userMessages[userMessages.length - 1]
                    lastUserMessage.scrollIntoView({ behavior: 'smooth', block: 'start' })
                } else {
                    const messageElements = document.querySelectorAll('.message')
                    if (messageElements.length > 0) {
                        const lastMessageElement = messageElements[messageElements.length - 1]
                        lastMessageElement.scrollIntoView({ behavior: 'smooth', block: 'start' })
                    }
                }
            }
        }, 100)

        try {
            const response = await sendMsgToStream(newMessage, controller.signal)

            if (!response?.body || response.status !== 200) {
                handleErrorResponse(response, updatedChat, lastMessageIndex)
                return
            }

            const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
            let result = await reader.read()

            while (!result.done) {
                const streamResponses = parseStreamData(result.value, updatedChat)

                for (const response of streamResponses) {
                    processStreamResponse(response, updatedChat, lastMessageIndex)
                }

                result = await reader.read()
            }

            if (updatedChat.mensagens?.length > 0) {
                updatedChat.mensagens[lastMessageIndex].isStreamActive = false
            }

            updateChatStream({ ...updatedChat, isLoading: false, isStreamActive: false })
            focusInput()

            setTimeout(() => {
                if (scrollArea.current) {
                    const userMessages = document.querySelectorAll('.message__item-prompt')
                    if (userMessages.length > 0) {
                        const lastUserMessage = userMessages[userMessages.length - 1]
                        lastUserMessage.scrollIntoView({ behavior: 'smooth', block: 'start' })
                    } else {
                        const messageElements = document.querySelectorAll('.message')
                        if (messageElements.length > 0) {
                            const lastMessageElement = messageElements[messageElements.length - 1]
                            lastMessageElement.scrollIntoView({ behavior: 'smooth', block: 'start' })
                        }
                    }
                }
            }, 100)
        } catch (error: any) {
            if (error.name === 'AbortError') {
                console.warn('Fetch aborted')
                clearPartialData()
            } else if (error.codigo === 408) {
                onAlert('error', error.mensagem)
            } else {
                console.error('Fetch error:', error)
            }
        }
    }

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
                    console.warn('Fetch aborted')
                } else {
                    console.error('Fetch error:', error)
                }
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
        if (activeChat) {
            setTimeout(() => {
                if (scrollArea.current?.scrollTo) {
                    scrollArea.current.scrollTo({
                        top: scrollArea.current.scrollHeight,
                        behavior: 'auto'
                    })
                    handleScroll()
                }
            }, 0)
        }
        // Separar o bloco else para evitar o erro de lint
        if (!scrollArea.current?.scrollTo) {
            if (textareaRef.current) {
                textareaRef.current.value = ''
                textareaRef.current.value.trimStart()
                textareaRef.current.value.trimEnd()
            }
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeChat])

    useEffect(() => {
        const scrollableElement = scrollArea.current
        if (scrollableElement) {
            scrollableElement.addEventListener('scroll', handleScroll)
            return () => {
                scrollableElement.removeEventListener('scroll', handleScroll)
            }
        }
    }, [handleScroll])

    return (
        <>
            <Box>
                <Toolbar />
                <Box className={`chat-box ${inTeams ? 'chat-box__teams' : ''}`}>
                    {/*<Box className='chat-box__selects-box'>*/}
                    {/*    <Box className='chat-box__selects'>*/}
                    {/*        <If*/}
                    {/*            test={*/}
                    {/*                activeChat && // Verifica se existe um chat ativo*/}
                    {/*                activeChat.mensagens && // Verifica se existe mensagens*/}
                    {/*                activeChat.mensagens.length > 0 && // Verifica se tem mensagens*/}
                    {/*                !activeChat?.isLoading && // Não está carregando*/}
                    {/*                !activeChat?.isStreamActive && // Não está respondendo*/}
                    {/*                !activeChat?.arquivado && // Chat não arquivado*/}
                    {/*                !isSharedChat // Não é chat compartilhado*/}
                    {/*            }>*/}
                    {/*            <Button*/}
                    {/*                onClick={() => handleStartShareChat(activeChat!)}*/}
                    {/*                className='chat-box__button-select-style'>*/}
                    {/*                /!* <span className='icon-share' /> *!/*/}
                    {/*                Compartilhar*/}
                    {/*            </Button>*/}
                    {/*        </If>*/}
                    {/*    </Box>*/}
                    {/*</Box>*/}
                    <MessageBox
                        chat={chatAuxiliarRenderizavel}
                        setChat={setActiveChat}
                        isSharedChat={isSharedChat}
                        profile={profile}
                        scrollArea={scrollArea}
                        submitChatMessage={submitChatMessage}
                        stopTyping={handleStopChat}
                        shouldScrollToBottomOld={shouldScrollToBottom}
                        handleStartShareChat={handleStartShareChat}
                    />

                    <Box className={`chat-box__divisor ${buttonNone ? 'oculto' : ''}`} />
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
                            setTemperatureChat={setTemperatureChat}
                            setContextualizationChat={setContextualizationChat}
                            //uploadedFiles={uploadedFiles}
                            //setUploadedFiles={() => {}} // Não precisa setar, pois é gerenciado pelo hook useUpload
                            //folderUnselectedId=''
                            //onSelectFolder={() => {}}
                            //onMoveFolder={() => {}}
                            updatedFoldersFromChipsActions={updatedFoldersFromChipsActions}
                            // onUploadedFilesChange={handleRefreshFiles}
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
                                }}
                                color='primary'>
                                {formatMessage('label.desarquivar')}
                            </ButtonUnio>
                        </Box>
                    </If>

                    {isSharedChat && activeChat && (
                        <Box className='chat-box__shared-actions'>
                            <ButtonUnio
                                size='medium'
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

export default ChatBox
