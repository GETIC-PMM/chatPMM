import React from 'react'
import { FixedSizeList } from 'react-window'

import { QueryClient, useQueryClient } from '@tanstack/react-query'
import { Accordion, AccordionDetails, AccordionSummary, Box, ListItemButton, Paper } from '@mui/material'

import { AgentModel } from '../../../shared/interfaces/AgentModel'

import '../sidebar-switcher/../NewSidebar.scss'

export const atualizaBasesConhecimentosSelecionadoNoCache = async (
    queryClient: QueryClient,
    agent: AgentModel | undefined
) => {
    if (!agent) return
    const cachedData = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])

    const newModels = cachedData?.map(a => ({
        ...a,
        selected: a.valueAgente === agent.valueAgente
    }))

    queryClient.setQueryData(['basesConhecimentos'], newModels)
}

export const atualizaBasesConhecimentosDesabilitadoNoCache = async (
    queryClient: QueryClient,
    agent: AgentModel | undefined,
    disabled: boolean
) => {
    if (!agent) return
    const cachedData = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])

    const newModels = cachedData?.map(a => {
        if (a.valueAgente === agent.valueAgente) {
            return {
                ...a,
                disabled
            }
        }
        return a
    })

    queryClient.setQueryData(['basesConhecimentos'], newModels)
}

export const getBasesConhecimentosSelecionadoDoCache = (queryClient: QueryClient) => {
    const cachedData = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])
    return cachedData?.find(agente => agente.selected)
}

export const getBasesConhecimentosByValue = (queryClient: QueryClient, value: any) => {
    if (value === undefined) {
        value = null
    }
    const cachedData = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])
    return cachedData?.find(agente => agente.valueAgente === value)
}

interface IBasesConhecimentosAccordionProps {
    expanded: boolean
    onChange: () => void
    summaryClassName: string
    summaryTitle: string
    summaryClassNameTitle: string
    summaryAriaControls: string
    summaryId: string

    setSelectedAgent: any
    isArchive: boolean
    isDisabled: boolean
    handleNewChat: () => void
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
}

const BasesConhecimentosAccordion: React.FC<IBasesConhecimentosAccordionProps> = ({
    expanded,
    onChange,
    summaryClassName,
    summaryTitle,
    summaryClassNameTitle,
    summaryAriaControls,
    summaryId,

    setSelectedAgent,
    isArchive,
    isDisabled,
    handleNewChat,
    setIsModelLocked
}) => {
    const queryClient = useQueryClient()
    const agents = queryClient.getQueryData<AgentModel[]>(['basesConhecimentos'])?.filter(agent => agent.valueAgente)

    const handleSelect = async (agent: AgentModel) => {
        if (isDisabled || isArchive) {
            return
        }

        handleNewChat()

        await atualizaBasesConhecimentosSelecionadoNoCache(queryClient, agent)
        setSelectedAgent(agent)
        setIsModelLocked(false)
    }

    const renderRow = ({ index }: { index: number }) => {
        if (!agents) return null

        const agent = agents[index]
        const { labelAgente, icon } = agent

        return (
            <ListItemButton
                className='history__chat-list-name'
                disabled={isArchive}
                data-testid={'button-select-item'}
                onClick={() => handleSelect(agent)}>
                <Box>
                    <Box className='bases-conhecimentos__especialista'>
                        <Box className='bases-conhecimentos__especialista-icone'>
                            <span className={icon} />
                        </Box>
                        {labelAgente}
                    </Box>
                </Box>
                <Box className='history__icones' />
            </ListItemButton>
        )
    }

    return (
        <Paper>
            <Accordion
                expanded={expanded}
                onChange={() => !isDisabled && onChange()}
                disabled={isDisabled}
                className={isDisabled ? 'agent-accordion-disabled' : ''}>
                <Box className='history__title-accordion'>
                    <AccordionSummary
                        className={`accordionSummary ${summaryClassName}`}
                        expandIcon={
                            expanded ? <span className='icon-chevron-up' /> : <span className='icon-chevron-right' />
                        }
                        aria-controls={summaryAriaControls}
                        id={summaryId}>
                        <p className={summaryClassNameTitle}>{summaryTitle}</p>
                    </AccordionSummary>
                </Box>
                <AccordionDetails>
                    <FixedSizeList
                        height={agents?.length ? Math.min(agents?.length * 50, 330) : 0}
                        // className='new-sidebar__lista-agents'
                        width='100%'
                        itemSize={50}
                        itemCount={agents?.length ?? 0}>
                        {renderRow}
                    </FixedSizeList>
                </AccordionDetails>
            </Accordion>
        </Paper>
    )
}

export default BasesConhecimentosAccordion
