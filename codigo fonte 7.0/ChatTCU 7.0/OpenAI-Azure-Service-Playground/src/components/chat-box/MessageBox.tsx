import React, { useEffect, useRef } from 'react'
import { ButtonUnio } from 'src/design-system'

import { Box, Fab } from '@mui/material'

import { IChat } from '../../infrastructure/utils/types'
import { IUserInfo } from '../../hooks/useUserInfo'
import DotsLoader from '../dots-loader/DotsLoader'
import If from '../operator/if'
import Panel from '../panel/Panel'
import Message from './message/Message'

import './MessageBox.scss'
import { useScrollUtil } from 'src/pages/agent-page/utils/scroll_util'
import { useFeedbackDialog } from './message/components/feedback-container/FeedbackDialogContainer'

interface IMessageBox {
    isSharedChat: boolean
    scrollArea: React.RefObject<HTMLDivElement>
    chat: IChat | null
    setChat: any
    submitChatMessage: (manualPrompt?: string) => Promise<void>
    profile: IUserInfo
    stopTyping: any
    shouldScrollToBottomOld?: any
    handleStartShareChat: (chat: IChat) => void
}

const MessageBox: React.FC<IMessageBox> = ({
    isSharedChat,
    scrollArea,
    chat,
    setChat,
    submitChatMessage,
    profile,
    stopTyping,
    shouldScrollToBottomOld,
    handleStartShareChat
}) => {
    //const [buttonNone, setButtonNone] = useState<boolean>(true)
    const buttonNoneRef = useRef<boolean>(true)
    const fabRef = useRef<HTMLButtonElement | null>(null)

    const setButtonNoneByRef = (value: boolean | ((prev: boolean) => boolean)) => {
        const newValue = typeof value === 'function' ? value(buttonNoneRef.current) : value
        buttonNoneRef.current = newValue

        if (fabRef.current) {
            fabRef.current.style.visibility = newValue ? 'hidden' : 'visible'
            if (newValue) {
                fabRef.current.classList.add('oculto')
            } else {
                fabRef.current.classList.remove('oculto')
            }
        }
    }

    const { handleOpenFeedbackDialog, feedbackDialogUI } = useFeedbackDialog(chat, setChat, scrollArea, profile)

    const hasScrolledUpOnce = useRef(false)
    const { shouldScrollToBottom, handleScroll, handleArrow, botaoSetaRef } = useScrollUtil(
        scrollArea,
        hasScrolledUpOnce,
        setButtonNoneByRef
    )

    useEffect(() => {
        const scrollableElement = scrollArea.current
        if (scrollableElement) {
            scrollableElement.addEventListener('scroll', handleScroll)
            return () => {
                scrollableElement.removeEventListener('scroll', handleScroll)
            }
        }
    }, [handleScroll, scrollArea])

    useEffect(() => {
        shouldScrollToBottom(!hasScrolledUpOnce.current)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [shouldScrollToBottom, handleScroll])

    useEffect(() => {
        if (!hasScrolledUpOnce.current) {
            shouldScrollToBottom(false)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [chat?.mensagens, chat?.mensagens?.length, chat?.isLoading, chat?.isStreamActive])

    return (
        <>
            <Box
                key={`msg-box-scroll-${chat?.id ?? 'new'}`}
                className='message-box__scroll'
                ref={scrollArea}>
                <Box
                    key={'chat-box'}
                    className='message-box__container'
                    data-testid='chat-messages'>
                    {!chat?.mensagens.length ? (
                        <Panel
                            profile={profile}
                            submitChatMessage={submitChatMessage}
                        />
                    ) : (
                        <>
                            <Box className='message-box__selects-box'>
                                <If
                                    test={
                                        (chat?.mensagens?.length ?? 0) > 0 && // Verifica se existe um chat ativo e mensagens
                                        !chat?.isLoading && // Não está carregando
                                        !chat?.isStreamActive && // Não está respondendo
                                        !chat?.arquivado && // Chat não arquivado
                                        !isSharedChat &&
                                        (!chat?.id_agente || profile.perfilDev)
                                    }>
                                    <ButtonUnio
                                        size='small'
                                        variant='outlined'
                                        onClick={() => handleStartShareChat(chat)}
                                        className='message-box__compartilhar'>
                                        Compartilhar
                                    </ButtonUnio>
                                </If>
                            </Box>

                            {chat.mensagens.map((message, index) => {
                                const lastMessageIndex = chat.mensagens.length - 1
                                const lastMessagePapel = chat.mensagens[lastMessageIndex].papel === 'ASSISTANT'
                                const raciocinio = message.raciocinio ?? ''
                                const isLastMessage = lastMessageIndex === index

                                // Verifica se está "pensando" (carregando OU fazendo stream)
                                const isThinking = chat.isLoading && lastMessagePapel && isLastMessage

                                const uniqueKey =
                                    message.codigo ?? message.temp_chat_id ?? `${index}-${message.papel}-${chat.id}`
                                const baseKey = `${chat.id}-${index}-${message.papel}`
                                return isThinking ? (
                                    <DotsLoader key={`dots-loader-${baseKey}-${uniqueKey}`} />
                                ) : (
                                    <Message
                                        activeChat={chat}
                                        setActiveChat={setChat}
                                        key={`message-${baseKey}-${uniqueKey}`}
                                        isSharedChat={isSharedChat}
                                        profile={profile}
                                        message={message}
                                        isLastMessage={isLastMessage}
                                        stopTyping={stopTyping}
                                        shouldScrollToBottom={
                                            profile.perfilDev ? shouldScrollToBottom : shouldScrollToBottomOld
                                        }
                                        scrollArea={scrollArea}
                                        isLoading={false}
                                        raciocinio={raciocinio}
                                        submitChatMessage={submitChatMessage}
                                        onOpenFeedbackDialog={handleOpenFeedbackDialog}
                                    />
                                )
                            })}
                        </>
                    )}
                </Box>
            </Box>
            {feedbackDialogUI}
            <If test={profile.perfilDev}>
                <Box>
                    <Fab
                        style={{ visibility: 'hidden' }}
                        ref={el => {
                            fabRef.current = el
                            // Mantém a compatibilidade com a ref retornada pelo hoo
                            if (botaoSetaRef) {
                                botaoSetaRef.current = el
                            }
                        }}
                        onClick={handleArrow}
                        className='message-box__botao-rolagem oculto'
                        size='small'
                        aria-label='add'>
                        <span className='icon-arrow-down' />
                    </Fab>
                </Box>
            </If>
        </>
    )
}

export default MessageBox
