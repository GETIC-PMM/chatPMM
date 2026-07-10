import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { LinkPreviewCard } from 'src/components/chat-box/message/components/link-preview-card/LinkPreviewCard'
import GenericDrawer from 'src/components/GenericDrawer/GenericDrawer'
import { useAlert } from 'src/context/AlertContext'
import { usePromptUIContext } from 'src/context/PromptUIContext'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IChat, IMessageHistory, WebSearchMetadados } from 'src/infrastructure/utils/types'
import { ModelChat } from 'src/shared/interfaces/ModelChat'
import { v4 } from 'uuid'

import { Box, Divider, IconButton, Tooltip } from '@mui/material'
import { useQueryClient } from '@tanstack/react-query'
import Avatar from '@mui/material/Avatar'

import Robo from '../../../assets/logo.svg'
import { editarMensagemAssistente } from '../../../infrastructure/api'
import ThumbnailImageMessage from '../../image_usage/ThumbnailImageMessage'
import If from '../../operator/if'
import Actions from './actions/Actions'
import EditAssistantMessage from './edit-assistent-message/EditAssistentMessage'
import EditMessage from './edit-message/EditMessage'
import FilesNotOk from './panel-files-not-ok/FilesNotOk'
import ThinkingLoader from '../ThinkingLoader'
import MessageContent from './MessageContent'
import MessageHeader from './MessageHeader'

import './Message.scss'

type ReacaoFeedback = 'LIKED' | 'DISLIKED' | undefined

interface MessageProps {
    profile: IUserInfo
    message: IMessageHistory
    isSharedChat: boolean
    isLastMessage?: boolean
    activeChat?: IChat | null
    setActiveChat?: any
    msg_assistant_composition?: React.ReactNode
    avatar?: React.ReactNode
    raciocinio: string
    submitChatMessage?: (manualPrompt?: string, images?: string[], codMensagemRegerar?: string) => Promise<void>
    onOpenFeedbackDialog?: (cod_message: string, reacao: ReacaoFeedback) => void
}

export const getIgnoredFiles = (message: IMessageHistory) => {
    if (message.arquivos_selecionados && message.arquivos_selecionados.length > 0) {
        const ids_arquivos_ignorados = message.arquivos_selecionados.filter(
            arq => !message.arquivos_selecionados_prontos?.includes(arq)
        )

        if (ids_arquivos_ignorados && ids_arquivos_ignorados.length > 0) return ids_arquivos_ignorados

        return false
    }

    return false
}

export const hasWebSearchContent = (metadados?: any): boolean => {
    if (!metadados) return false
    return metadados.call && (metadados.citations?.length > 0 || metadados.queries?.length > 0)
}

const Message: React.FC<MessageProps> = ({
    profile,
    message,
    isSharedChat,
    activeChat,
    setActiveChat,
    msg_assistant_composition,
    isLastMessage,
    raciocinio,
    submitChatMessage,
    onOpenFeedbackDialog,
    avatar = <Avatar src={Robo} />
}) => {
    const { codigo, conteudo, papel, feedback } = message
    const isAgentChat = !!activeChat?.id_agente

    const [isEditingMessage, setIsEditingMessage] = useState<boolean>(false)
    const [isEditingAssistantMessage, setIsEditingAssistantMessage] = useState<boolean>(false)

    const isAssistant = message.papel === 'ASSISTANT'
    const [conteudoInternet, setConteudoInternet] = useState<boolean>(false)
    const queryClient = useQueryClient()

    const [showActions, setShowActions] = useState(false)
    const contentLengthRef = useRef(0)
    const streamTimeoutRef = useRef<NodeJS.Timeout | null>(null)

    const [showModel, setShowModel] = useState(false)
    const [showDrawer, setShowDrawer] = useState(false)
    const [links, setLinks] = useState<string[]>([])

    const [userMessageCopyState, setUserMessageCopyState] = useState({
        isCopied: false,
        showSuccess: false
    })
    const { handleAlert } = useAlert()
    const { setOpenCreatePromptModal, setPromptLibraryDrawerOpen, setPromptModalText } = usePromptUIContext()

    const handleEditMessage = useCallback(() => {
        setIsEditingMessage(true)
    }, [])

    const handleCancelEdit = useCallback(() => {
        setIsEditingMessage(false)
    }, [])

    const removeMensagensEditadas = useCallback(
        async (codigoMsg: string) => {
            if (!activeChat) return

            const indexMsgEditada = activeChat.mensagens.findIndex(m => m.codigo === codigoMsg)

            const mensagensFiltered = activeChat.mensagens.filter((_, i) => {
                return i < indexMsgEditada
            })

            setActiveChat(prev => {
                if (prev) prev.mensagens = mensagensFiltered
                return prev
            })
        },
        [activeChat, setActiveChat]
    )

    const handleSaveEdit = useCallback(
        async (editedContent: string) => {
            setIsEditingMessage(false)
            if (editedContent && submitChatMessage) {
                await removeMensagensEditadas(codigo ?? '')

                try {
                    await submitChatMessage(editedContent, undefined, codigo)
                } catch (error) {
                    console.error('Erro ao enviar mensagem editada:', error)
                    handleAlert('error', 'Erro ao enviar mensagem editada')
                }
            }
        },
        [submitChatMessage, removeMensagensEditadas, codigo, handleAlert]
    )

    const handleEditAssistantMessage = useCallback(() => {
        setIsEditingAssistantMessage(true)
    }, [])

    const handleCancelAssistantEdit = useCallback(() => {
        setIsEditingAssistantMessage(false)
    }, [])

    const handleSaveAssistantEdit = useCallback(
        async (editedContent: string) => {
            setIsEditingAssistantMessage(false)

            if (!activeChat || !codigo) {
                handleAlert('error', 'Erro: Chat ou mensagem não identificados')
                return
            }

            try {
                const response = await editarMensagemAssistente(activeChat.id, codigo, editedContent)

                if (response.status !== 1) {
                    handleAlert('error', 'Erro ao editar resposta')
                }

                setActiveChat(prev => {
                    if (!prev) return prev

                    return {
                        ...prev,
                        mensagens: prev.mensagens.map(msg =>
                            msg.codigo === codigo
                                ? {
                                      ...msg,
                                      codigo: response.novo_id,
                                      conteudo: editedContent,
                                      editada: true,
                                      data_envio: new Date().toISOString()
                                  }
                                : msg
                        )
                    }
                })

                queryClient.invalidateQueries({ queryKey: ['chat', activeChat.id] })
                queryClient.invalidateQueries({ queryKey: ['chats'] })

                handleAlert('success', 'Resposta editada com sucesso!')
            } catch (error) {
                const errorMessage = error instanceof Error ? error.message : 'Erro ao editar mensagem'
                handleAlert('error', `Erro ao editar resposta: ${errorMessage}`)
            }
        },
        [activeChat, codigo, setActiveChat, handleAlert, queryClient]
    )

    // Controlar visibilidade dos Actions baseado no streaming
    useEffect(() => {
        if (!isAssistant || !isLastMessage) {
            setShowActions(true)
            return
        }

        if (!codigo || codigo === '') {
            setShowActions(false)
            contentLengthRef.current = conteudo.length
            return
        }

        // Durante o streaming ativo, apenas oculta as ações e cancela qualquer
        // timeout pendente — sem agendar um novo. Isso elimina a criação de centenas
        // de timers concorrentes (um por chunk recebido) que disputavam o scheduler
        // do React e causavam re-renders desnecessários.
        // Quando o stream terminar (isStreamActive → false), este effect é
        // re-executado pela mudança na dependência e agenda o timeout correto.
        if (activeChat?.isStreamActive) {
            setShowActions(false)
            contentLengthRef.current = conteudo.length
            if (streamTimeoutRef.current) {
                clearTimeout(streamTimeoutRef.current)
                streamTimeoutRef.current = null
            }
            return
        }

        const contentChanged = conteudo.length !== contentLengthRef.current

        if (contentChanged) {
            setShowActions(false)
            contentLengthRef.current = conteudo.length

            if (streamTimeoutRef.current) {
                clearTimeout(streamTimeoutRef.current)
            }

            streamTimeoutRef.current = setTimeout(() => {
                setShowActions(true)
            }, 800)
        } else if (codigo && conteudo.length > 0) {
            if (streamTimeoutRef.current) {
                clearTimeout(streamTimeoutRef.current)
            }

            streamTimeoutRef.current = setTimeout(() => {
                setShowActions(true)
            }, 100)
        }

        return () => {
            if (streamTimeoutRef.current) {
                clearTimeout(streamTimeoutRef.current)
            }
        }
    }, [conteudo.length, raciocinio.length, codigo, isAssistant, isLastMessage, activeChat?.isStreamActive])

    // Mostrar modelo assim que começar a responder
    useEffect(() => {
        if (isAssistant && isLastMessage) {
            if (codigo && codigo !== '') {
                setShowModel(true)
            } else {
                setShowModel(false)
            }
            if (isAssistant && message.web_search_metadados) {
                setConteudoInternet(hasWebSearchContent(message.web_search_metadados))
            }
        } else if (isAssistant && !isLastMessage) {
            setShowModel(true)
            if (message.web_search_metadados) {
                setConteudoInternet(hasWebSearchContent(message.web_search_metadados))
            }
        }
    }, [
        codigo,
        isAssistant,
        isLastMessage,
        message.web_search_metadados,
        message.web_search_metadados?.call,
        message.web_search_metadados?.citations?.length,
        message.web_search_metadados?.queries?.length
    ])

    const arrayFileSearch = message.arquivos_busca?.split(',')

    const handleUserMessageCopy = async () => {
        try {
            await navigator.clipboard.writeText(conteudo)
            setUserMessageCopyState({ isCopied: true, showSuccess: false })
            handleAlert('success', 'Pergunta copiada para a área de transferência!')
            setTimeout(() => {
                setUserMessageCopyState({ isCopied: false, showSuccess: false })
            }, 2000)
        } catch (error) {
            console.error('Failed to copy user message:', error)
            handleAlert('error', 'Erro ao copiar pergunta')
        }
    }

    const handleOpenCreatePrompt = () => {
        setPromptModalText(conteudo)
        setOpenCreatePromptModal(true)
        setPromptLibraryDrawerOpen(true)
    }

    const uuid = useMemo(() => v4(), [])

    const getSortedUrls = useCallback((data?: WebSearchMetadados): string[] => {
        if (!data?.citations) return []

        const sortedCitations = [...data.citations].sort((a, b) => a.start_index - b.start_index)

        const seenUrls = new Set<string>()
        const uniqueUrls: string[] = []

        sortedCitations.forEach(citation => {
            if (!seenUrls.has(citation.url)) {
                seenUrls.add(citation.url)
                uniqueUrls.push(citation.url)
            }
        })

        return uniqueUrls
    }, [])

    useEffect(() => {
        const urls = getSortedUrls(message.web_search_metadados)
        setLinks(urls)
    }, [message.web_search_metadados, getSortedUrls])

    const handleCloseDrawerLinks = () => {
        setShowDrawer(false)
    }

    return (
        <Box
            key={codigo}
            className={`message ${isEditingAssistantMessage ? 'message--editing' : ''}`}>
            {papel === 'USER' && (
                <Box
                    key={`box-msg-${codigo}-and-avatar-${uuid}`}
                    className='message__item-prompt'>
                    <Box
                        key={`box-avatar-msg-${codigo}-${uuid}`}
                        className='message__box-avatar-user-question'>
                        <MessageContent
                            key={`msg-box-content-${message.codigo}`}
                            message={message}
                            isSharedChat={isSharedChat}
                            profile={profile}
                        />
                    </Box>

                    <Box className='message__user-actions message__user-actions--hover'>
                        {!isAgentChat && (
                            <Tooltip title='Salvar prompt'>
                                <IconButton
                                    onClick={handleOpenCreatePrompt}
                                    size='small'
                                    className='message__create-prompt-button'>
                                    <span className='icon-ia-agent-library' />
                                </IconButton>
                            </Tooltip>
                        )}

                        <Tooltip title='Editar pergunta'>
                            <IconButton
                                onClick={handleEditMessage}
                                size='small'
                                className='message__edit-button'>
                                <span className='icon-edit' />
                            </IconButton>
                        </Tooltip>

                        <Tooltip title={userMessageCopyState.isCopied ? 'Copiado!' : 'Copiar'}>
                            <IconButton
                                onClick={handleUserMessageCopy}
                                disabled={userMessageCopyState.isCopied}
                                size='small'
                                className='message__copy-user-button'>
                                {userMessageCopyState.isCopied ? (
                                    <span className='message__copy-success'>✓</span>
                                ) : (
                                    <span className='icon-copy' />
                                )}
                            </IconButton>
                        </Tooltip>
                    </Box>

                    {isEditingMessage && (
                        <EditMessage
                            initialContent={conteudo}
                            onSave={handleSaveEdit}
                            onCancel={handleCancelEdit}
                        />
                    )}

                    {message.imagens && message.imagens.length > 0 && (
                        <ThumbnailImageMessage images={message.imagens} />
                    )}
                </Box>
            )}

            {(papel === 'ASSISTANT' || papel === 'SYSTEM') && (
                <Box
                    key={`box-msg-${codigo}-and-tooltips-${uuid}`}
                    className='message'>
                    <Box className='message__box-paragrafo'>
                        <Avatar
                            key={`msg-box-avatar-${message.codigo}`}
                            className='message__avatar-chattcu'>
                            {React.isValidElement(avatar) && avatar}
                        </Avatar>
                        <Box className='message__box-base-paragrafo'>
                            <MessageHeader
                                key={`msg-box-header-${message.codigo}`}
                                arrayFileSearch={arrayFileSearch}
                                codigo={codigo}
                                modelo_utilizado={message.parametro_modelo_llm}
                                showModel={showModel}
                                internet={conteudoInternet}
                            />
                            <FilesNotOk
                                key={`msg-box-file-not-ok-${message.codigo}`}
                                message={message}
                                ids_arquivos_ignorados={getIgnoredFiles(message)}
                            />

                            {(() => {
                                const raciocinioSafe = raciocinio ?? ''
                                const rawModelList: any = queryClient.getQueryData(['modelChats'])
                                const modelList: ModelChat[] = Array.isArray(rawModelList)
                                    ? rawModelList
                                    : rawModelList?.modelos ?? []
                                const modeloSelecionado = modelList?.find(
                                    model => model.display_name === message.parametro_modelo_llm
                                )

                                return (
                                    <>
                                        {activeChat?.isStreamActive &&
                                            raciocinioSafe.trim() === '' &&
                                            message.steps &&
                                            message.steps.length > 0 && (
                                                <div style={{ display: 'flex', flexDirection: 'row' }}>
                                                    <span style={{ fontStyle: 'italic' }}>
                                                        {message.steps.at(-1)?.content}
                                                    </span>
                                                </div>
                                            )}

                                        <If
                                            test={
                                                raciocinioSafe.trim() !== '' &&
                                                (message.usar_raciocinio ||
                                                    modeloSelecionado?.output_reasoning !== false)
                                            }>
                                            <ThinkingLoader
                                                key={`thinking-loader-${papel}-${message.codigo}`}
                                                isLoading={message.is_stream_raciocionio_ativa}
                                                raciocinio={raciocinioSafe}
                                                isAssistant={isAssistant}
                                            />
                                        </If>

                                        {!isEditingAssistantMessage && (
                                            <MessageContent
                                                key={`msg-box-content-${message.codigo}`}
                                                message={message}
                                                isSharedChat={isSharedChat}
                                                profile={profile}
                                            />
                                        )}

                                        {isEditingAssistantMessage && (
                                            <EditAssistantMessage
                                                initialContent={conteudo}
                                                onSave={handleSaveAssistantEdit}
                                                onCancel={handleCancelAssistantEdit}
                                                chatTitle={activeChat?.titulo}
                                            />
                                        )}
                                    </>
                                )
                            })()}
                        </Box>
                    </Box>

                    {papel === 'ASSISTANT' && (
                        <Box>
                            {msg_assistant_composition}
                            {showActions && (
                                <Box className='message__icones-texto'>
                                    {showActions && !isEditingAssistantMessage && (
                                        <Box className='message__icones-texto'>
                                            <Actions
                                                key={`msg-box-msg-actions-${message.codigo}`}
                                                message={conteudo}
                                                cod_message={codigo ?? ''}
                                                reacao={feedback?.reacao}
                                                onOpenFeedbackDialog={onOpenFeedbackDialog ?? (() => {})}
                                                onEditMessage={handleEditAssistantMessage}
                                                setShowDrawer={setShowDrawer}
                                                links={links}
                                            />
                                        </Box>
                                    )}
                                </Box>
                            )}
                        </Box>
                    )}
                </Box>
            )}
            {showDrawer && (
                <div>
                    <GenericDrawer
                        open={showDrawer}
                        onClose={handleCloseDrawerLinks}
                        title={'Links de Referência'}>
                        <Box className='central-ajuda__drawer-content'>
                            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                    <span style={{ fontWeight: 'bold' }}>Fontes</span>
                                    <span>●</span>
                                    <span>{links.length}</span>
                                </Box>
                                <IconButton
                                    size='small'
                                    onClick={handleCloseDrawerLinks}
                                    aria-label='Fechar'>
                                    <span>✕</span>
                                </IconButton>
                            </Box>
                            <Divider sx={{ my: '5px' }} />
                            <Box className='central-ajuda__drawer-scroll'>
                                {links.map(link => (
                                    <LinkPreviewCard
                                        key={link}
                                        url={link}
                                    />
                                ))}
                            </Box>
                        </Box>
                    </GenericDrawer>
                </div>
            )}
        </Box>
    )
}

// Comparador baseado em referência de objeto para `message`:
// A Solução 1 garante que um novo objeto é criado a cada chunk recebido,
// portanto `prev.message !== next.message` sempre que há conteúdo novo —
// evitando tanto re-renders desnecessários quanto renders bloqueados.
export default React.memo(
    Message,
    (prev, next) =>
        prev.message === next.message &&
        prev.isLastMessage === next.isLastMessage &&
        prev.raciocinio === next.raciocinio &&
        prev.activeChat?.isStreamActive === next.activeChat?.isStreamActive &&
        prev.activeChat?.isLoading === next.activeChat?.isLoading &&
        prev.isSharedChat === next.isSharedChat
)
