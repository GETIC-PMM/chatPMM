import React from 'react'

import { Box, Chip, Paper, Stack, Tooltip } from '@mui/material'
import { Close } from '@mui/icons-material'

import { IChat } from '../../infrastructure/utils/types'
import { ISelectedFiles } from '../../shared/interfaces/SelectedFiles'
import { IUserInfo } from '../../hooks/useUserInfo'
import If from '../operator/if'
import SelectAgent from '../select_agent/SelectAgent'

interface AgentModel {
    labelAgente: string
    valueAgente: string | undefined
    selected: boolean
    quebraGelo: string[]
    autor: string
    descricao: string
    icon: any
}

interface SelectKnowledgeBase {
    selectedAgent: AgentModel | undefined
    setSelectedAgent: (agent: AgentModel | undefined) => void
    activeChat: IChat | null
    isSharedChat?: boolean
    isChatLoading?: boolean
    filesSelected: ISelectedFiles[]
    isModelLocked?: boolean
    contadorInput: number
    profile: IUserInfo
    maxWords: number
    chat: IChat | null
    handleDelete: () => () => Promise<void>
}

const SelectKnowledgeBase: React.FC<SelectKnowledgeBase> = ({
    selectedAgent,
    setSelectedAgent,
    activeChat,
    isSharedChat,
    isChatLoading,
    filesSelected,
    isModelLocked,
    contadorInput,
    profile,
    maxWords,
    chat,
    handleDelete
}) => {
    const getTooltipMessage = () => {
        if (chat?.isLoading || chat?.isStreamActive) {
            return 'Não é possível remover a base de conhecimento enquanto o chat está respondendo'
        }
        if (filesSelected?.length > 0) {
            return 'Quando houver arquivo(s) selecionado(s) não será possível a seleção de uma base de conhecimento'
        }
        return ''
    }

    return (
        <Box className='select-knowledge-base__contador-especialista'>
            {/* versão NOVA */}
            <Paper className='select-knowledge-base__especialista'>
                <Tooltip title={getTooltipMessage()}>
                    <Box>
                        <Box>
                            <Stack>
                                <SelectAgent
                                    profile={profile}
                                    selectedAgent={selectedAgent}
                                    setSelectedAgent={setSelectedAgent}
                                    isDisabled={
                                        activeChat?.arquivado ||
                                        isSharedChat ||
                                        isChatLoading ||
                                        filesSelected?.length > 0 ||
                                        isModelLocked ||
                                        contadorInput >= maxWords
                                    }
                                />
                            </Stack>
                        </Box>
                    </Box>
                </Tooltip>
            </Paper>
            {/* versão PRODUÇÃO */}
            <If test={false}>
                <If test={selectedAgent?.valueAgente}>
                    <Paper className='select-knowledge-base__especialista'>
                        <Tooltip title={getTooltipMessage()}>
                            <span>
                                <Chip
                                    className='select-knowledge-base__especialista-chip'
                                    color='default'
                                    onDelete={chat?.isLoading || chat?.isStreamActive ? () => {} : handleDelete()}
                                    deleteIcon={<Close />}
                                    avatar={<span className={selectedAgent?.icon} />}
                                    label={selectedAgent?.labelAgente}
                                    style={{
                                        opacity: chat?.isLoading || chat?.isStreamActive ? 0.7 : 1,
                                        pointerEvents: chat?.isLoading || chat?.isStreamActive ? 'none' : 'auto'
                                    }}
                                />
                            </span>
                        </Tooltip>
                    </Paper>
                </If>
            </If>
        </Box>
    )
}

export default SelectKnowledgeBase
