import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'

import { useFeedbackDialog } from 'src/components/chat-box/message/components/feedback-container/FeedbackDialogContainer'
import { enviarFeedback } from 'src/infrastructure/api'
import { IChat } from 'src/infrastructure/utils/types'

jest.mock('src/infrastructure/api', () => ({
    enviarFeedback: jest.fn()
}))

const mockUseMutation = jest.fn()
jest.mock('@tanstack/react-query', () => ({
    useMutation: (...args: any[]) => mockUseMutation(...args)
}))

jest.mock('src/components/message-toast/MessageToast', () => {
    return function MockMessageToast({ show, msg }: { show: boolean; msg: string }) {
        if (!show) return null
        return <div>{msg}</div>
    }
})

jest.mock('src/components/dialog-generic/DialogGeneric', () => {
    return function MockDialogGeneric(props: any) {
        if (!props.open) return null

        return (
            <div data-testid='feedback-dialog'>
                <div>{props.titulo}</div>
                <button
                    data-testid='confirm-clear-all-button'
                    onClick={props.onConfirm}
                    disabled={props.isDisabled}>
                    {props.confirmText || 'Enviar'}
                </button>
                <button
                    data-testid='cancel-clear-all-button'
                    onClick={props.onCancel}>
                    {props.cancelText || 'Cancelar'}
                </button>
                {props.conteudoAsReactNode}
            </div>
        )
    }
})

jest.mock('src/components/chat-box/message/components/feedback-content/FeedbackContent', () => {
    return function MockFeedbackContent(props: any) {
        return (
            <div>
                <div data-testid='selected-reason'>{props.selectedReason || ''}</div>
                <div data-testid='reason-error'>{props.reasonError || ''}</div>
                <input
                    data-testid='feedback-comment-input'
                    value={props.comentario}
                    onChange={(e: any) => props.onComentarioChange(e)}
                />
                <button
                    data-testid='reason-outra'
                    onClick={() => props.onReasonSelect('outra')}>
                    outra
                </button>
                <button
                    data-testid='reason-ofensivo'
                    onClick={() => props.onReasonSelect('ofensivo')}>
                    ofensivo
                </button>
                <button
                    data-testid='autoriza-false'
                    onClick={() => props.onAutorizaAcessoChange(false)}>
                    autoriza-false
                </button>
            </div>
        )
    }
})

const mockedEnviarFeedback = enviarFeedback as jest.MockedFunction<typeof enviarFeedback>

const createMutationMock = () => {
    mockUseMutation.mockImplementation((mutationFn: any, options: any) => ({
        mutateAsync: async (payload: any) => {
            try {
                const response = await mutationFn(payload)
                if (options?.onSuccess) options.onSuccess(response)
                return response
            } catch (error) {
                if (options?.onError) options.onError(error)
                return undefined
            }
        }
    }))
}

type TestHarnessProps = {
    activeChat: IChat | null
    setActiveChat: any
    scrollArea: React.RefObject<HTMLDivElement>
    profile?: any
    onFeedbackSent?: (chatId: string, codMensagem: string, reacao: 'LIKED' | 'DISLIKED' | undefined) => void
}

const TestHarness: React.FC<TestHarnessProps> = ({
    activeChat,
    setActiveChat,
    scrollArea,
    profile,
    onFeedbackSent
}) => {
    const { handleOpenFeedbackDialog, feedbackDialogUI } = useFeedbackDialog(
        activeChat,
        setActiveChat,
        scrollArea,
        profile,
        onFeedbackSent
    )

    return (
        <div>
            <button
                data-testid='open-liked'
                onClick={() => handleOpenFeedbackDialog('msg-1', 'LIKED')}>
                open-liked
            </button>
            <button
                data-testid='open-disliked'
                onClick={() => handleOpenFeedbackDialog('msg-1', 'DISLIKED')}>
                open-disliked
            </button>
            <button
                data-testid='open-invalid'
                onClick={() => handleOpenFeedbackDialog('', undefined)}>
                open-invalid
            </button>
            {feedbackDialogUI}
        </div>
    )
}

describe('useFeedbackDialog', () => {
    const setActiveChat = jest.fn()
    const onFeedbackSent = jest.fn()

    const activeChat: IChat = {
        id: 'chat-1',
        mensagens: [
            {
                codigo: 'msg-1',
                papel: 'ASSISTANT',
                conteudo: 'Resposta teste',
                arquivos_selecionados: [],
                arquivos_selecionados_prontos: []
            } as any
        ],
        isLoading: false,
        isStreamActive: false
    }

    let scrollRef: React.RefObject<HTMLDivElement>
    let scrollToMock: jest.Mock

    beforeEach(() => {
        jest.clearAllMocks()
        createMutationMock()

        mockedEnviarFeedback.mockResolvedValue({} as any)

        scrollToMock = jest.fn()
        scrollRef = {
            current: {
                scrollTop: 100,
                scrollHeight: 1000,
                clientHeight: 600,
                scrollTo: scrollToMock
            } as any
        }
    })

    it('does not open dialog when cod_message or reaction are invalid', () => {
        render(
            <TestHarness
                activeChat={activeChat}
                setActiveChat={setActiveChat}
                scrollArea={scrollRef}
                onFeedbackSent={onFeedbackSent}
            />
        )

        fireEvent.click(screen.getByTestId('open-invalid'))
        expect(screen.queryByTestId('feedback-dialog')).not.toBeInTheDocument()
    })

    it('opens and closes dialog, restoring previous scroll position', async () => {
        jest.useFakeTimers()

        render(
            <TestHarness
                activeChat={activeChat}
                setActiveChat={setActiveChat}
                scrollArea={scrollRef}
                onFeedbackSent={onFeedbackSent}
            />
        )

        fireEvent.click(screen.getByTestId('open-liked'))
        expect(screen.getByTestId('feedback-dialog')).toBeInTheDocument()

        jest.advanceTimersByTime(100)
        expect(scrollToMock).toHaveBeenCalled()

        fireEvent.click(screen.getByTestId('cancel-clear-all-button'))
        await waitFor(() => {
            expect(screen.queryByTestId('feedback-dialog')).not.toBeInTheDocument()
        })

        expect(scrollToMock).toHaveBeenCalledWith({ top: 100, behavior: 'smooth' })

        jest.useRealTimers()
    })

    it('keeps submit disabled for DISLIKED feedback with empty comment', async () => {
        render(
            <TestHarness
                activeChat={activeChat}
                setActiveChat={setActiveChat}
                scrollArea={scrollRef}
                onFeedbackSent={onFeedbackSent}
            />
        )

        fireEvent.click(screen.getByTestId('open-disliked'))
        const confirmButton = screen.getByTestId('confirm-clear-all-button')
        expect(confirmButton).toBeDisabled()

        expect(mockedEnviarFeedback).not.toHaveBeenCalled()
    })

    it('validates reason outra with empty comment', async () => {
        render(
            <TestHarness
                activeChat={activeChat}
                setActiveChat={setActiveChat}
                scrollArea={scrollRef}
                onFeedbackSent={onFeedbackSent}
            />
        )

        fireEvent.click(screen.getByTestId('open-liked'))
        fireEvent.click(screen.getByTestId('reason-outra'))
        fireEvent.click(screen.getByTestId('confirm-clear-all-button'))

        expect(screen.getByTestId('reason-error')).toHaveTextContent('Comentário obrigatório para a opção "Outra".')
        expect(mockedEnviarFeedback).not.toHaveBeenCalled()
    })

    it('sends feedback successfully and updates active chat state', async () => {
        render(
            <TestHarness
                activeChat={activeChat}
                setActiveChat={setActiveChat}
                scrollArea={scrollRef}
                profile={{ perfilDev: true }}
                onFeedbackSent={onFeedbackSent}
            />
        )

        fireEvent.click(screen.getByTestId('open-liked'))
        fireEvent.change(screen.getByTestId('feedback-comment-input'), { target: { value: 'Ótima resposta' } })
        fireEvent.click(screen.getByTestId('reason-ofensivo'))
        fireEvent.click(screen.getByTestId('autoriza-false'))
        fireEvent.click(screen.getByTestId('confirm-clear-all-button'))

        await waitFor(() => {
            expect(mockedEnviarFeedback).toHaveBeenCalledWith(
                expect.objectContaining({
                    chat_id: 'chat-1',
                    cod_mensagem: 'msg-1',
                    reacao: 'LIKED',
                    conteudo: 'Ótima resposta',
                    ofensivo: true,
                    autoriza_acesso_interacao: false
                })
            )
        })

        expect(onFeedbackSent).toHaveBeenCalledWith('chat-1', 'msg-1', 'LIKED')
        expect(screen.getByText('Feedback enviado.')).toBeInTheDocument()

        expect(setActiveChat).toHaveBeenCalled()
        const updater = setActiveChat.mock.calls[0][0]
        const updated = updater(activeChat)
        expect(updated.mensagens[0].feedback).toEqual(
            expect.objectContaining({
                cod_mensagem: 'msg-1',
                chat_id: 'chat-1',
                reacao: 'LIKED'
            })
        )
    })

    it('shows error toast on feedback mutation failure', async () => {
        mockedEnviarFeedback.mockRejectedValue(new Error('fail'))

        render(
            <TestHarness
                activeChat={activeChat}
                setActiveChat={setActiveChat}
                scrollArea={scrollRef}
                onFeedbackSent={onFeedbackSent}
            />
        )

        fireEvent.click(screen.getByTestId('open-liked'))
        fireEvent.change(screen.getByTestId('feedback-comment-input'), { target: { value: 'ok' } })
        fireEvent.click(screen.getByTestId('reason-ofensivo'))
        fireEvent.click(screen.getByTestId('confirm-clear-all-button'))

        await waitFor(() => {
            expect(screen.getByText('Erro ao enviar feedback.')).toBeInTheDocument()
        })

        expect(onFeedbackSent).not.toHaveBeenCalled()
    })
})
