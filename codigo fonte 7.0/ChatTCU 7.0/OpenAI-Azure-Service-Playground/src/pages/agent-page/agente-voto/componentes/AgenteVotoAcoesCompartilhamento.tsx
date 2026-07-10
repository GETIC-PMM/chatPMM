import React from 'react'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { ButtonUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'
import { setInitialTitle } from 'src/shared/utils/Chat'
import { Box } from '@mui/material'
import { IChat } from 'src/infrastructure/utils/types'
import { getMessage } from '../AgenteVoto'

interface AgenteVotoAcoesCompartilhamentoProps {
    activeChat: IChat | null
    isChatOwner: boolean
    isSharedChat: boolean
    openShareModal: boolean
    onCloseModal: () => void
    onConfirmContinuar: () => void
    onGoToOriginalChat: (chat: IChat | null) => void
    onRequestAdicionarAosMeusChats: () => void
}

const AgenteVotoAcoesCompartilhamento: React.FC<AgenteVotoAcoesCompartilhamentoProps> = ({
    activeChat,
    isChatOwner,
    isSharedChat,
    openShareModal,
    onCloseModal,
    onConfirmContinuar,
    onGoToOriginalChat,
    onRequestAdicionarAosMeusChats
}) => {
    return (
        <>
            <DialogGeneric
                open={openShareModal}
                onClose={onCloseModal}
                titulo={formatMessage('label.adicionarChatCompartilhado')}
                subtitulo={`Deseja adicionar este chat "${setInitialTitle(
                    activeChat?.titulo ?? ''
                )}..." que foi compartilhado com você a sua lista de chats?`}
                onCancel={onCloseModal}
                onConfirm={onConfirmContinuar}
                cancelText={formatMessage('label.cancelar')}
                confirmText={formatMessage('label.confirmar')}
            />
            {isSharedChat && activeChat && (
                <Box className='agente-voto__shared-actions'>
                    <Box className='agente-voto__mensagem-atencao'>{getMessage('msg.agentChatCompartilhado')}</Box>
                    <Box className='agente-voto__mensagem-atencao'>
                        {getMessage('msg.agentMinutaNaoContinuaConversa')}
                    </Box>
                    <ButtonUnio
                        disableElevation
                        variant='contained'
                        onClick={() =>
                            isChatOwner ? onGoToOriginalChat(activeChat) : onRequestAdicionarAosMeusChats()
                        }>
                        {isChatOwner
                            ? formatMessage('label.verChatOriginal')
                            : formatMessage('label.adicionarAosMeusChats')}
                    </ButtonUnio>
                </Box>
            )}
        </>
    )
}

export default AgenteVotoAcoesCompartilhamento
