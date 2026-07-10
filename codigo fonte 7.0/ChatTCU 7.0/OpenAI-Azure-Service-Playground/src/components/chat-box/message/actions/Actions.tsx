import React, { useState } from 'react'
import removeMd from 'remove-markdown'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, IconButton, Tooltip } from '@mui/material'

import MessageToast from '../../../message-toast/MessageToast'
import If from '../../../operator/if'

import './Actions.scss'
import FaviconGroup from 'src/components/chat-box/message/components/favicon-group/FaviconGroup'

interface ActionsProps {
    cod_message: string
    message: string
    reacao: string | undefined
    onOpenFeedbackDialog: (cod_message: string, reacao: 'LIKED' | 'DISLIKED') => void
    onEditMessage?: () => void
    setShowDrawer: (showDrawer: boolean) => void
    links?: string[]
}

const Actions: React.FC<ActionsProps> = ({
    cod_message,
    message,
    reacao,
    onOpenFeedbackDialog,
    onEditMessage,
    setShowDrawer,
    links
}) => {
    const [copyState, setCopyState] = useState({
        isCopied: false,
        showSuccess: false
    })

    const handleCopy = async (event: React.MouseEvent<HTMLButtonElement, MouseEvent>, withMD?: boolean) => {
        const textToCopy = event.currentTarget.getAttribute('data-message') ?? ''
        const finalText = withMD ? textToCopy : removeMd(textToCopy)

        try {
            await navigator.clipboard.writeText(finalText)

            setCopyState({ isCopied: true, showSuccess: true })

            setTimeout(() => {
                setCopyState({ isCopied: false, showSuccess: false })
            }, 2000)
        } catch (error) {
            console.error('Failed to copy:', error)
        }
    }

    return (
        <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }}>
            {links && links.length > 0 && (
                <Box className='actions__favicon-row'>
                    <Tooltip title='links de referencias'>
                        <FaviconGroup
                            links={links}
                            onClick={() => setShowDrawer(true)}
                        />
                    </Tooltip>
                </Box>
            )}
            <Box className='actions'>
                <Tooltip title={formatMessage('label.gostei')}>
                    <IconButton
                        key={`ib-message-fliked-like-${cod_message}`}
                        aria-label={formatMessage('label.gostei')}
                        className={reacao === 'LIKED' ? 'actions__feedback--liked' : ''}
                        onClick={() => onOpenFeedbackDialog(cod_message, 'LIKED')}>
                        <span className='actions__thumb icon-thumbs-up' />
                    </IconButton>
                </Tooltip>

                <Tooltip title={formatMessage('label.naoGostei')}>
                    <IconButton
                        key={`ib-message-fliked-nlike-${cod_message}`}
                        aria-label={formatMessage('label.naoGostei')}
                        className={reacao === 'DISLIKED' ? 'actions__feedback--disliked' : ''}
                        onClick={() => onOpenFeedbackDialog(cod_message, 'DISLIKED')}>
                        <span className='actions__thumb icon-thumbs-down' />
                    </IconButton>
                </Tooltip>

                {onEditMessage && (
                    <Tooltip title='Editar resposta'>
                        <IconButton
                            key={`ib-message-edit-${cod_message}`}
                            onClick={onEditMessage}>
                            <span className='actions__edit icon-edit' />
                        </IconButton>
                    </Tooltip>
                )}

                <Tooltip title={copyState.isCopied ? 'Copiado!' : formatMessage('label.copiar')}>
                    <IconButton
                        key={`ib-message-copy-${cod_message}`}
                        onClick={handleCopy}
                        data-message={message}
                        disabled={copyState.isCopied}>
                        {copyState.isCopied ? (
                            <span className='actions__copy-success icon-check' />
                        ) : (
                            <span className='actions__copy icon-copy' />
                        )}
                    </IconButton>
                </Tooltip>

                <If test={copyState.showSuccess}>
                    <MessageToast
                        key={`msg-act-msg-${cod_message}`}
                        severity='info'
                        show={copyState.showSuccess}
                        msg={'Copiado para a área de transferência.'}
                        duration={5}
                        onClose={() => setCopyState(prev => ({ ...prev, showSuccess: false }))}
                        data-testid='message-toast'
                    />
                </If>
            </Box>
        </Box>
    )
}

export default Actions
