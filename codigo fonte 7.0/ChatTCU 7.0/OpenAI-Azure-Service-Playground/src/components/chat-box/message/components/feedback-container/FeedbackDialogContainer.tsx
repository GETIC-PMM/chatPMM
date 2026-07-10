import React, { RefObject, useState } from 'react'
import { IChat, IFeedback, IMessageHistory } from 'src/infrastructure/utils/types'
import { useMutation } from '@tanstack/react-query'
import { enviarFeedback } from 'src/infrastructure/api'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import MessageToast from 'src/components/message-toast/MessageToast'
import FeedbackContent from '../feedback-content/FeedbackContent'
import { IUserInfo } from 'src/hooks/useUserInfo'

type ReacaoFeedback = 'LIKED' | 'DISLIKED' | undefined

export function useFeedbackDialog(
    activeChat: IChat | null | undefined,
    setActiveChat: any,
    scrollArea: RefObject<HTMLDivElement>,
    profile?: IUserInfo | null,
    onFeedbackSent?: (chatId: string, codMensagem: string, reacao: ReacaoFeedback) => void
) {
    const [isOpenFeedbackDialog, setIsOpenFeedbackDialog] = useState(false)
    const [codiMessageFeedback, setCodiMessageFeedback] = useState('')
    const [reacao, setReacao] = useState<ReacaoFeedback>()
    const [isShowSucessSnack, setIsShowSucessSnack] = useState(false)
    const [isShowErrorSnack, setIsShowErrorSnack] = useState(false)
    const [previousScrollPosition, setPreviousScrollPosition] = useState(0)
    const [comentario, setComentario] = useState('')
    const [selectedReason, setSelectedReason] = useState<string | null>(null)
    const [desabilitaInput, setDesabilitaInput] = useState(false)
    const [desabilitaButtons, setDesabilitaButtons] = useState(false)
    const [reasonError, setReasonError] = useState('')
    const [autorizaAcesso, setAutorizaAcesso] = useState<boolean | null>(true)

    const perfilDev = profile?.perfilDev ?? false

    const isNearBottom = (): boolean => {
        if (!scrollArea.current) return false
        const { scrollHeight, scrollTop, clientHeight } = scrollArea.current
        return scrollHeight - scrollTop <= clientHeight + 200
    }

    const scrollToPosition = (position: number) => {
        if (scrollArea.current) {
            scrollArea.current.scrollTo({ top: position, behavior: 'smooth' })
        }
    }

    const handleOpenFeedbackDialog = (cod_message: string, reacao: ReacaoFeedback) => {
        if (cod_message && reacao) {
            setPreviousScrollPosition(scrollArea.current?.scrollTop ?? 0)
            setCodiMessageFeedback(cod_message)
            setReacao(reacao)
            setIsOpenFeedbackDialog(true)
            setAutorizaAcesso(true)

            if (scrollArea.current) {
                const newScrollPosition = isNearBottom()
                    ? scrollArea.current.scrollHeight + 200
                    : scrollArea.current.scrollTop + 150
                setTimeout(() => scrollToPosition(newScrollPosition), 100)
            }
        }
    }

    const handleCloseFeedbackDialog = () => {
        scrollToPosition(previousScrollPosition)
        setIsOpenFeedbackDialog(false)
        setCodiMessageFeedback('')
        setComentario('')
        setReacao(undefined)
        setSelectedReason(null)
        setDesabilitaButtons(false)
        setAutorizaAcesso(true)
    }

    const handleUpdateActiveChat = (feedback: IFeedback) => {
        if (activeChat?.id === feedback.chat_id) {
            const mensagensUpdated: IMessageHistory[] = activeChat?.mensagens.map(msg => {
                if (msg.codigo === feedback.cod_mensagem) {
                    return { ...msg, feedback: feedback }
                }
                return msg
            })
            setActiveChat(prev => {
                if (!prev) return prev
                return { ...prev, mensagens: mensagensUpdated }
            })
        }
    }

    const mutation = useMutation((newFeedback: IFeedback) => enviarFeedback(newFeedback), {
        onSuccess: () => {
            setIsShowSucessSnack(true)
            handleCloseFeedbackDialog()
            onFeedbackSent?.(activeChat?.id ?? '', codiMessageFeedback, reacao)
        },
        onError: () => setIsShowErrorSnack(true)
    })

    const handleSendFeedback = async () => {
        if (reacao === 'DISLIKED' && comentario.trim() === '') {
            setReasonError('Descrição obrigatória para avaliações negativas.')
            return
        }
        if (selectedReason === 'outra' && comentario.trim() === '') {
            setReasonError('Comentário obrigatório para a opção "Outra".')
            return
        } else {
            setReasonError('')
        }

        const novoFeedback: IFeedback = {
            chat_id: activeChat?.id ?? '',
            cod_mensagem: codiMessageFeedback,
            reacao: reacao,
            conteudo: comentario,
            ofensivo: selectedReason === 'ofensivo',
            inveridico: selectedReason === 'inveridico',
            nao_ajudou: selectedReason === 'nao_ajudou',
            desatualizado: selectedReason === 'desatualizado',
            ajudou: selectedReason === 'ajudou',
            clara: selectedReason === 'clara',
            atualizada: selectedReason === 'atualizada',
            exata: selectedReason === 'exata',
            outra: selectedReason === 'outra',
            ponto_critico: false,
            observacoes_ponto_critico: null,
            autoriza_acesso_interacao: autorizaAcesso
        }

        await mutation.mutateAsync(novoFeedback)
        handleUpdateActiveChat(novoFeedback)
    }

    const handleReasonSelect = (reason: string) => {
        setSelectedReason(reason)
        setDesabilitaInput(false)
        if (selectedReason !== 'outra') {
            setReasonError('')
        }
    }

    const handleTextChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        setComentario(e.target.value)
    }

    const feedbackDialogUI = (
        <>
            <DialogGeneric
                open={isOpenFeedbackDialog}
                onClose={handleCloseFeedbackDialog}
                onCancel={handleCloseFeedbackDialog}
                onConfirm={handleSendFeedback}
                titulo='Conte-nos o que houve?'
                hideTitleDivider
                confirmText='Enviar'
                cancelText='Cancelar'
                isDisabled={
                    reacao === 'DISLIKED'
                        ? comentario.trim() === ''
                        : comentario.length === 0 && selectedReason === null
                }
                reacao={reacao}
                conteudoAsReactNode={
                    <FeedbackContent
                        reacao={reacao}
                        comentario={comentario}
                        selectedReason={selectedReason}
                        desabilitaInput={desabilitaInput}
                        desabilitaButtons={desabilitaButtons}
                        onComentarioChange={handleTextChange}
                        onReasonSelect={handleReasonSelect}
                        reasonError={reasonError}
                        setReasonError={setReasonError}
                        perfilDev={perfilDev}
                        autorizaAcesso={autorizaAcesso}
                        onAutorizaAcessoChange={setAutorizaAcesso}
                    />
                }
            />

            <MessageToast
                data-testid='feedback-erro-message'
                severity='warning'
                show={isShowErrorSnack}
                msg='Erro ao enviar feedback.'
                onClose={() => setIsShowErrorSnack(false)}
            />

            <MessageToast
                data-testid='feedback-success-message'
                severity='success'
                show={isShowSucessSnack}
                msg='Feedback enviado.'
                onClose={() => setIsShowSucessSnack(false)}
            />
        </>
    )

    return { handleOpenFeedbackDialog, feedbackDialogUI }
}
