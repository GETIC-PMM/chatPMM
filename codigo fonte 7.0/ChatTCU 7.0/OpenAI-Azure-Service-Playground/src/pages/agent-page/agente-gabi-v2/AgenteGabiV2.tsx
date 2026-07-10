import React, { useCallback, useContext, useEffect, useRef, useState } from 'react'
import { useFeedbackDialog } from 'src/components/chat-box/message/components/feedback-container/FeedbackDialogContainer'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { ButtonUnio } from 'src/design-system'
import { IChat } from 'src/infrastructure/utils/types'
import { LOCALES, messages } from 'src/locales'
import { formatMessage } from 'src/locales/intlHelper'
import { GabiIntroSelecao } from 'src/pages/agent-page/agente-gabi-v2/components/GabiIntroSelecao'
import { ISelectedFiles } from 'src/shared/interfaces/SelectedFiles'
import { setInitialTitle } from 'src/shared/utils/Chat'
import { v4 as uuidv4 } from 'uuid'

import { Box, SelectChangeEvent, Toolbar, Typography } from '@mui/material'
import { useQueryClient } from '@tanstack/react-query'

import Message from '../../../components/chat-box/message/Message'
import GenericDrawer from '../../../components/GenericDrawer/GenericDrawer'
import UploadWrapper from '../../../components/GenericDrawer/UploadWrapper'
import If from '../../../components/operator/if'
import StepStatus from '../../../components/step-status/StepStatus'
import { Environment, EnvironmentContext } from '../../../context/AppContext'
import InputAgentGabi from './components/InputAgentGabi'
import { useGabiState } from './hooks/useGabiState'
import { IAgenteGabiProps, IGabiServiceFunctions } from './types/GabiTypes'

import '../../../assets/icons/style.css'
import './AgenteGabiV2.scss'

const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const AgenteGabiV2: React.FC<IAgenteGabiProps> = ({
    profile,
    activeChat,
    onInitNewChat,
    updateChatStream,
    onStreamEnd,
    onUnArchiveChat,
    isSharedChat,
    shareId,
    onGoToOriginalChat,
    onContinueConversation,
    onRequestOpenUpload
}) => {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams
    const [shouldOpenUpload, setShouldOpenUpload] = useState(false)
    const queryClient = useQueryClient()

    const {
        state,
        actions,
        textareaRef,
        foldersRef,
        scrollArea,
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
        handleAlert
    } = useGabiState(activeChat, onInitNewChat, updateChatStream)

    const {
        messages,
        fileType,
        selectedFile,
        availableFiles,
        groupedFiles,
        chatId,
        chat,
        responseMap,
        streamRunning,
        isSelectedFileDisabled,
        temperatureChat,
        contextualizationChat,
        promptSistema,
        controller
    } = state

    const { setSelectedFile, setFileType, setStreamRunning, setMessages, setChat } = actions
    const controllerRef = useRef<AbortController | null>(null)

    const [openShareModal, setOpenShareModal] = useState<boolean>(false)
    const [drawerOpen, setDrawerOpen] = useState(false)
    const [filesSelected, setFilesSelected] = useState<ISelectedFiles[]>([])
    const isChatOwner = activeChat?.usuario?.toLowerCase() === profile?.login?.split('@')[0]?.toLowerCase()

    const chatRef = useRef<IChat | null>(null)
    useEffect(() => {
        chatRef.current = chat
    }, [chat])

    const { handleOpenFeedbackDialog, feedbackDialogUI } = useFeedbackDialog(
        activeChat,
        setChat,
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

    const handleStopChat = () => {
        try {
            if (activeChat?.isLoading) activeChat.isLoading = false

            gabiProcessor.resetBuffers()

            if (controllerRef.current) {
                controllerRef.current.abort()
                controllerRef.current = null
            }

            setStreamRunning(false)
            setMessages([])
            actions.setIsSelectedFileDisabled(() => false)

            handleAlert('info', `${getMessage('msg.agenteGabiProcessamentoInterrompido')}`)
        } catch (error) {
            console.error('Fetch error:', error)
            handleAlert('error', `${getMessage('msg.agenteGabiErroInterromperProcessamento')}`)
        }
    }

    const handleFileSelect = (event: SelectChangeEvent<string>) => {
        gabiService.handleFileSelect(event, availableFiles, setSelectedFile)
    }

    const handleFileTypeSelect = async (type: string) => {
        await gabiService.handleFileTypeSelect(type, selectedFile, setFileType, handleRequestAndStreamData)
    }

    const handleRequestAndStreamData = async (prompt: string, arquivo_selecionado: string) => {
        try {
            setStreamRunning(true)
            const newMessage = gabiService.createMessage(`${prompt}`, 'USER')
            addMessage(newMessage)
            const correlacaoId = uuidv4()

            const selectedModel = await gabiService.getSelectedModel()
            const requestBody = gabiService.buildRequestBody(
                prompt,
                arquivo_selecionado,
                selectedModel,
                temperatureChat,
                contextualizationChat,
                promptSistema,
                correlacaoId
            )

            controllerRef.current = new AbortController()
            const stream = await gabiService.acionaGabi(requestBody, chatId, controllerRef.current ?? undefined)
            const reader = stream.getReader()

            const decoder = new TextDecoder('utf-8')
            let done = false

            while (!done) {
                const { done: streamDone, value } = await reader.read()
                done = streamDone
                if (value) {
                    const chunk = decoder.decode(value, { stream: true })
                    await gabiProcessor.processStreamDataNew(chunk, correlacaoId, handleStopChat)
                }
            }

            void queryClient.invalidateQueries({ queryKey: ['recentChats'] })

            if (chatRef.current) {
                onStreamEnd?.(chatRef.current)
            }
        } catch (error) {
            console.error(`${getMessage('msg.agenteGabiErroStream')}`, error)
            handleAlert('error', `${getMessage('msg.agenteGabiErroProcessarSolicitacao')}`)
        } finally {
            setStreamRunning(false)
        }
    }

    const addMessage = (message: any) => {
        setMessages(prev => {
            const updatedMessages = [...prev, message]
            return updatedMessages
        })
    }

    const handleDownloadFile = async (file: any, transcricao?: boolean, ata?: boolean) => {
        try {
            if (chatId) {
                let downloadType: string
                if (transcricao) downloadType = 'transcrição'
                else if (ata) downloadType = 'ata'
                else downloadType = 'arquivo'
                handleAlert('info', `Download do ${downloadType} iniciado...`)

                actions.setIsDownloading(true)
                await downloadSingleFile(
                    {
                        id: file.id,
                        nome: file.nome
                    },
                    transcricao,
                    ata,
                    chatId
                )

                handleAlert(
                    'success',
                    `${downloadType.charAt(0).toUpperCase() + downloadType.slice(1)} baixado com sucesso!`
                )
            }
        } catch (error) {
            handleMessageErro(`${getMessage('msg.arquivo.erro.baixar')}`)
        } finally {
            actions.setIsDownloading(false)
        }
    }

    const submitChatMessage = async (manualPrompt?: string) => {
        if (!selectedFile?.id) {
            console.error(`${getMessage('msg.arquivo.erro.critico.nenhum.selecionado')}`, {
                selectedFile,
                availableFiles: availableFiles.length,
                fileType
            })
            handleAlert('error', `${getMessage('msg.arquivo.selecione.enviar')}`)
            return
        }

        if (manualPrompt) {
            if (textareaRef.current) {
                textareaRef.current.value = ''
            }
            const newController = new AbortController()
            controllerRef.current = newController
            await handleRequestAndStreamData(manualPrompt, selectedFile.id)
        }
    }

    const getSelectedModelFromActiveChat = useCallback(() => {
        return gabiService.getSelectedModelFromActiveChat(activeChat)
    }, [activeChat, gabiService])

    const serviceFunctions: IGabiServiceFunctions = {
        handleFileSelect,
        handleFileTypeSelect,
        handleStopChat,
        addMessage,
        submitChatMessage,
        handleDownloadFile
    }

    useEffect(() => {
        const scrollAreaNode = scrollArea.current
        if (!scrollAreaNode) return

        const cleanup = () => {
            scrollAreaNode.removeEventListener('scroll', handleScroll)
        }

        if (!state.streamRunning) {
            shouldScrollToBottom(true)
        }

        scrollAreaNode.addEventListener('scroll', handleScroll)

        return cleanup
    }, [messages, shouldScrollToBottom, handleScroll, chat, setChat, state.streamRunning, scrollArea])

    useEffect(() => {
        const handleResetGabi = () => {
            actions.setMessages([])
            actions.setFileType('')
            actions.setSelectedFile(null)
            actions.setInputBoxOn(() => false)
            actions.setIsSelectedFileDisabled(() => false)
            actions.setStreamRunning(null)
            actions.setResponseMap({})
            actions.setChat(null)
            actions.setChatId(undefined)
            handleAlert(undefined, '')
            if (controller) {
                controller.abort()
                actions.setController(new AbortController())
            }
        }

        window.addEventListener('resetGabi', handleResetGabi)
        return () => {
            window.removeEventListener('resetGabi', handleResetGabi)
        }
    }, [controller, actions, handleAlert])

    const getAgentAvatar = (size = 32) => {
        return <span className='icon-chat-bot' />
    }

    const handleOpenUpload = () => {
        window.dispatchEvent(new CustomEvent('openGabiUploadModal'))
        // Avisa o "pai" (ChatPage) para abrir o modal (drawer) para todos os usuários
        onRequestOpenUpload?.()
    }

    const handleCloseDrawer = () => {
        setDrawerOpen(false)
        setShouldOpenUpload(false)
    }

    const renderizarComposicaoAssistente = (mensagem: any) => {
        if (!mensagem.codigo?.endsWith('_ata')) {
            return <></>
        }
        return renderMessageFilesDownload()
    }

    const renderMessageFilesDownload = () => {
        return (
            <Box className='agente-gabi__download-buttons'>
                <ButtonUnio
                    size='small'
                    className='agente-gabi__download-button'
                    variant='outlined'
                    onClick={() => handleDownloadFile({ id: selectedFile!.id, nome: selectedFile!.name }, false, true)}>
                    Baixar ata
                </ButtonUnio>
                <ButtonUnio
                    size='small'
                    className='agente-gabi__download-button'
                    variant='outlined'
                    onClick={() => handleDownloadFile({ id: selectedFile!.id, nome: selectedFile!.name }, true, false)}>
                    Baixar transcrição
                </ButtonUnio>
            </Box>
        )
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
                        <Box className='agente-gabi__avatar-container'>{getAgentAvatar(45)}</Box>

                        <Box className='agente-gabi__box-titulo'>
                            <Typography
                                variant='h5'
                                className='agente-gabi__box-titulo__title'>
                                Gabi
                            </Typography>
                            <Typography
                                variant='subtitle1'
                                className='agente-gabi__box-titulo__subtitle'>
                                Transforma suas reuniões em atas completas e organizadas (V2)
                            </Typography>
                        </Box>
                    </Box>
                </Box>
                <Box
                    className='chat-box__scroll'
                    ref={scrollArea}>
                    <Box className='agente-gabi__container'>
                        <Box className='agente-gabi__body'>
                            <Box className='agente-gabi__body__avatar'>{getAgentAvatar()}</Box>
                            <Box className='agente-gabi__body_content'>
                                <GabiIntroSelecao
                                    selectedAgentLabel={state.selectedAgent?.labelAgente}
                                    selectedModelName={chat?.modelo_selecionado?.nome}
                                    availableFiles={availableFiles}
                                    groupedFiles={groupedFiles}
                                    selectedFile={selectedFile}
                                    isSelectedFileDisabled={isSelectedFileDisabled || messages.length >= 1}
                                    handleOpenUpload={handleOpenUpload}
                                    handleFileSelect={handleFileSelect}
                                    handleFileTypeSelect={handleFileTypeSelect}
                                />
                            </Box>
                        </Box>
                        <If test={fileType}>
                            {messages.map((message, index) => {
                                const lastErrorIndex =
                                    messages
                                        .map((m, i) => ({ i, isError: m.conteudo.startsWith('Erro') }))
                                        .filter(x => x.isError)
                                        .map(x => x.i)
                                        .pop() ?? -1
                                if (message.conteudo) {
                                    if (message.conteudo.startsWith('Erro')) {
                                        const messageIdUnique = message.chat_id ?? `message-${index}`
                                        return (
                                            <React.Fragment key={messageIdUnique}>
                                                <Message
                                                    activeChat={chat}
                                                    setActiveChat={setChat}
                                                    key={`msg-box-message-${chatId}-${message.codigo}-${index}`}
                                                    isSharedChat={false}
                                                    profile={profile}
                                                    message={message}
                                                    isLastMessage={isSelectedFileDisabled || !(lastErrorIndex === -1)}
                                                    stopTyping={handleStopChat}
                                                    shouldScrollToBottom={false}
                                                    scrollArea={scrollArea}
                                                    msg_assistant_composition={renderizarComposicaoAssistente(message)}
                                                    avatar={getAgentAvatar()}
                                                    isLoading={false}
                                                    raciocinio={message.raciocinio ?? ''}
                                                    onOpenFeedbackDialog={handleOpenFeedbackDialog}
                                                />
                                                <Box className='agente-gabi__body'>
                                                    <Box className='agente-gabi__body__avatar'>{getAgentAvatar()}</Box>
                                                    <Box className='agente-gabi__body_content'>
                                                        <GabiIntroSelecao
                                                            selectedAgentLabel={state.selectedAgent?.labelAgente}
                                                            selectedModelName={chat?.modelo_selecionado?.nome}
                                                            availableFiles={availableFiles}
                                                            groupedFiles={groupedFiles}
                                                            selectedFile={selectedFile}
                                                            isSelectedFileDisabled={index !== lastErrorIndex}
                                                            handleOpenUpload={handleOpenUpload}
                                                            handleFileSelect={handleFileSelect}
                                                            handleFileTypeSelect={handleFileTypeSelect}
                                                            completeIntro={false}
                                                        />
                                                    </Box>
                                                </Box>
                                            </React.Fragment>
                                        )
                                    } else {
                                        return (
                                            <Message
                                                activeChat={chat}
                                                setActiveChat={setChat}
                                                key={`msg-box-message-${chatId}-${message.codigo}-${index}`}
                                                isSharedChat={false}
                                                profile={profile}
                                                message={message}
                                                isLastMessage={messages.length - 1 === index}
                                                stopTyping={handleStopChat}
                                                shouldScrollToBottom={false}
                                                scrollArea={scrollArea}
                                                msg_assistant_composition={renderizarComposicaoAssistente(message)}
                                                avatar={getAgentAvatar()}
                                                isLoading={false}
                                                raciocinio={message.raciocinio ?? ''}
                                                onOpenFeedbackDialog={handleOpenFeedbackDialog}
                                            />
                                        )
                                    }
                                }
                            })}
                        </If>
                    </Box>
                </Box>
                <Box sx={{ display: 'flex', flexDirection: 'column', flexFlow: 'column' }}>
                    <StepStatus
                        streamRunning={streamRunning}
                        steps={[...(responseMap.STEPS ?? []), ...(responseMap.MESSAGE ?? [])]}
                    />
                </Box>
                <InputAgentGabi
                    state={state}
                    actions={actions}
                    serviceFunctions={serviceFunctions}
                    profile={profile}
                    activeChat={activeChat}
                    textareaRef={textareaRef}
                    foldersRef={foldersRef}
                    chatHandler={chatHandler}
                    onUnArchiveChat={onUnArchiveChat}
                    botaoSetaRef={botaoSetaRef}
                    dividerRef={dividerRef}
                    handleArrow={handleArrow}
                    getSelectedModelFromActiveChat={getSelectedModelFromActiveChat}
                />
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
                            onClick={() => (isChatOwner ? onGoToOriginalChat(activeChat) : setOpenShareModal(true))}>
                            {isChatOwner
                                ? formatMessage('label.verChatOriginal')
                                : formatMessage('label.continuarChat')}
                        </ButtonUnio>
                    </Box>
                )}
                {feedbackDialogUI}
            </Box>
            <GenericDrawer
                open={drawerOpen}
                onClose={handleCloseDrawer}
                title='Upload de Arquivos'>
                <UploadWrapper
                    profile={profile}
                    updatedFoldersFromChipsActions={[]}
                    filesSelected={filesSelected}
                    setFilesSelected={setFilesSelected}
                    setSelectedAgent={actions.setSelectedAgent}
                    selectedAgent={state.selectedAgent}
                    autoOpenUpload={shouldOpenUpload}
                />
            </GenericDrawer>
        </Box>
    )
}

export default AgenteGabiV2
