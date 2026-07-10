import { useState, useEffect } from 'react'
import { LOCALES, messages } from 'src/locales'
import { formatMessage } from 'src/locales/intlHelper'

import { Typography, Box, AlertColor } from '@mui/material'
import { useMutation } from '@tanstack/react-query'

import { IChat } from '../../infrastructure/utils/types'
import { IUserInfo } from '../../hooks/useUserInfo'
import { shareChat, updateShared, SharedSent } from '../../infrastructure/api'
import DialogGeneric from '../dialog-generic/DialogGeneric'

import './ShareChatModal.scss'
import { getChatTitle } from '../sidebar/history/components/history-content/components/history-accordion/HistoryAccordion'

interface ShareChatModalProps {
    profile: IUserInfo
    chat: IChat | null
    open: boolean
    onClose: () => void
    handleAlert: (severity: AlertColor | undefined, MessageToast: string, duration?: number) => any
}

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const ShareChatModal: React.FC<ShareChatModalProps> = ({ chat, open, onClose, handleAlert }) => {
    const [linkCompleto, setLinkCompleto] = useState<string | null>(null)
    const [botaoTitulo, setBotaoTitulo] = useState('Gerar link')
    const [mensagemTemporaria, setMensagemTemporaria] = useState<string | null>(null)
    const [linkGerado, setLinkGerado] = useState(false)
    const [shareId, setShareId] = useState<string | null>(null)

    useEffect(() => {
        if (open && chat?.id) {
            // Reseto os estados e verifico se tem  compartilhamento existente
            setLinkCompleto(null)
            setLinkGerado(false)
            setBotaoTitulo('Gerar link')
            setShareId(null)
            setMensagemTemporaria(null)

            SharedSent()
                .then(response => {
                    const share = response?.find(item => item.chat?.id === chat.id)
                    if (share?.id) {
                        setShareId(share.id)
                        setBotaoTitulo('Atualizar link')
                        setLinkCompleto(`${process.env.REACT_APP_BACK_ENDPOINT}/share?share_id=${share.id}`)
                        setLinkGerado(true)
                    }
                })
                .catch(console.error)
        }
    }, [open, chat?.id])

    const shareMutation = useMutation(
        async () => {
            if (!chat?.id) return null

            const currentShares = await SharedSent()
            const currentShare = currentShares?.find(item => item.chat?.id === chat.id)

            if (currentShare?.id) {
                return await updateShared(currentShare.id)
            }
            return await shareChat(chat.id)
        },
        {
            onSuccess: async response => {
                if (!response) return

                const chatLink = `${process.env.REACT_APP_BACK_ENDPOINT}/share?share_id=${response}`

                if (shareId) {
                    try {
                        await navigator.clipboard.writeText(chatLink)
                        handleAlert('success', `${getMessage('msg.linkAtualizadoCopiado')}`)
                        onClose()
                    } catch (error) {
                        console.error('Erro ao copiar o link:', error)
                        handleAlert('error', `${getMessage('msg.linkErroCopiar')}`)
                    }
                    return
                }

                setBotaoTitulo('Gerando...')
                setTimeout(() => {
                    setLinkCompleto(chatLink)
                    setLinkGerado(true)
                    setBotaoTitulo('Copiando...')

                    setTimeout(() => {
                        setBotaoTitulo(formatMessage('label.copiar'))
                        handleAlert('success', `${getMessage('msg.linkGeradoCopiado')}`)
                    }, 1000)
                }, 1000)
            },
            onError: (error: Error) => {
                handleAlert('error', `Erro ao ${shareId ? 'atualizar' : 'compartilhar'}: ${error.message}`)
                console.error(error.message)
            }
        }
    )

    if (!chat) return null

    const handleShareAndCopy = async () => {
        if (!linkGerado || shareId) {
            shareMutation.mutate()
        } else {
            try {
                if (linkCompleto) {
                    await navigator.clipboard.writeText(linkCompleto)
                    setMensagemTemporaria(`${getMessage('msg.linkCopiadoAreaTransferencia')}`)
                    setTimeout(() => {
                        setMensagemTemporaria(null)
                        if (!shareId) {
                            setLinkCompleto(null)
                            setLinkGerado(false)
                            setBotaoTitulo('Gerar link')
                        }
                    }, 3000)
                    onClose()
                    setTimeout(() => {
                        handleAlert('success', `${getMessage('msg.linkCopiadoAreaTransferencia')}`)
                    }, 500)
                }
            } catch (error) {
                handleAlert('error', `${getMessage('msg.linkErroCopiar')}`)
                console.error('Erro ao copiar o link:', error)
            }
        }
    }

    return (
        <DialogGeneric
            data-testid='share-chat-modal'
            open={open}
            onClose={() => {
                setLinkCompleto(null)
                setLinkGerado(false)
                setBotaoTitulo('Gerar link')
                setShareId(null)
                setMensagemTemporaria(null)
                onClose()
            }}
            titulo={`Compartilhar "${getChatTitle(chat)}"`}
            subtitulo={
                <Typography className='share-chat-modal__subtitulo'>
                    Qualquer pessoa com o link pode acessar ou encaminhar o chat. Compartilhe com responsabilidade
                </Typography>
            }
            conteudoAsReactNode={
                <Box className='share-chat-modal__conteudo'>
                    <Box className='share-chat-modal__text-field-link'>
                        {linkCompleto ? (
                            <p className='share-chat-modal__link-valido'>{linkCompleto}</p>
                        ) : (
                            <p className='share-chat-modal__link-status'>
                                O link será {shareId ? 'atualizado' : 'gerado'} ao clicar no botão
                            </p>
                        )}

                        {mensagemTemporaria && (
                            <Typography
                                variant='body2'
                                className='mensagem-temporaria'>
                                {mensagemTemporaria}
                            </Typography>
                        )}
                    </Box>
                </Box>
            }
            showCancelButton={false}
            onConfirm={handleShareAndCopy}
            isDisabled={shareMutation.isPending || botaoTitulo === 'Gerando...' || botaoTitulo === 'Copiando...'}
            confirmText={`${botaoTitulo}`}
        />
    )
}

export default ShareChatModal
