import React from 'react'
import { Box } from '@mui/material'
import If from '../../../../components/operator/if'
import { ButtonUnio } from '../../../../design-system'
import { IChat } from 'src/infrastructure/utils/types'

interface AgenteVotoAcoesTopoProps {
    activeChat: IChat | null
    isSharedChat: boolean
    onCompartilhar: (chat: IChat) => void
}

const AgenteVotoAcoesTopo: React.FC<AgenteVotoAcoesTopoProps> = ({ activeChat, isSharedChat, onCompartilhar }) => {
    const podeCompartilhar =
        !!activeChat &&
        !!activeChat.mensagens &&
        activeChat.mensagens.length > 0 &&
        !activeChat?.isLoading &&
        !activeChat?.isStreamActive &&
        !activeChat?.arquivado &&
        !isSharedChat

    return (
        <Box className='agente-voto__selects-box'>
            <Box className='agente-voto__selects'>
                <If test={podeCompartilhar}>
                    <ButtonUnio
                        size='small'
                        onClick={() => {
                            if (!activeChat) return
                            const activeChatClone = {
                                ...activeChat,
                                titulo: activeChat.titulo
                            }
                            onCompartilhar(activeChatClone)
                        }}
                        className='agente-voto__button-select-style'>
                        Compartilhar
                    </ButtonUnio>
                </If>
            </Box>
        </Box>
    )
}

export default AgenteVotoAcoesTopo
