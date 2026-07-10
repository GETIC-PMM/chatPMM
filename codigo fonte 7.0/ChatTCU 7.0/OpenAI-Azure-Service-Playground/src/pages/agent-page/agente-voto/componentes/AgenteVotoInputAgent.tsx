import React from 'react'
import { Box } from '@mui/material'
import If from '../../../../components/operator/if'
import { ButtonUnio } from '../../../../design-system'
import { formatMessage } from 'src/locales/intlHelper'
import { IChat } from 'src/infrastructure/utils/types'
import InputAgent from '../InputAgent'

interface AgenteVotoInputAgentProps {
    activeChat: IChat | null
    isSharedChat: boolean
    disableInput: boolean
    disableSelectModel: boolean
    hasThreadId: boolean
    onUnArchiveChat: (chat: IChat | null) => void
    acaoAoEnviarMensagem: (inputRef: React.RefObject<any>) => void
    profile: any
    streamRunning: boolean
    handleStopChatProcess: () => Promise<void>
}

const AgenteVotoInputAgent: React.FC<AgenteVotoInputAgentProps> = ({
    activeChat,
    isSharedChat,
    disableInput,
    disableSelectModel,
    hasThreadId,
    onUnArchiveChat,
    acaoAoEnviarMensagem,
    profile,
    streamRunning,
    handleStopChatProcess
}) => {
    return (
        <>
            <If test={!activeChat?.arquivado && !isSharedChat}>
                <InputAgent
                    profile={profile}
                    disabled={disableInput || isSharedChat}
                    disableSelectModel={disableSelectModel}
                    acaoAoEnviarMensagem={acaoAoEnviarMensagem}
                    hasThreadId={hasThreadId}
                    streamRunning={streamRunning}
                    handleStopChatProcess={handleStopChatProcess}
                />
            </If>
            <If test={!!activeChat?.arquivado}>
                <Box
                    key={`button_${activeChat?.id}`}
                    className={'chat-box__botao-desarquivar'}>
                    <Box className='chat-box__mensagem-atencao'>
                        Esta conversa foi arquivada. Para continuar, desarquive-a primeiro.
                    </Box>
                    <ButtonUnio
                        variant='contained'
                        onClick={() => onUnArchiveChat(activeChat)}
                        color='primary'>
                        {formatMessage('label.desarquivar')}
                    </ButtonUnio>
                </Box>
            </If>
        </>
    )
}

export default AgenteVotoInputAgent
