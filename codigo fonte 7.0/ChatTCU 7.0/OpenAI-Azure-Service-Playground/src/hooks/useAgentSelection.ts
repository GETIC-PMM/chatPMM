import { useEffect, useState } from 'react'
import { useQueryClient, useQuery } from '@tanstack/react-query'
import { listBasesConhecimentos } from 'src/infrastructure/api'
import { getBasesConhecimentosByValue } from 'src/components/sidebar/history/BasesConhecimentosAccordion'
import { IChat } from 'src/infrastructure/utils/types'

interface AgentModel {
    labelAgente: string
    valueAgente: string | undefined
    selected: boolean
    quebraGelo: string[]
    autor: string
    descricao: string
    icon: any
}

interface UseAgentSelectionParams {
    activeChat: IChat | null
}

export function useAgentSelection({ activeChat }: UseAgentSelectionParams) {
    const queryClient = useQueryClient()

    const [selectedAgent, setSelectedAgent] = useState<AgentModel | undefined>(
        getBasesConhecimentosByValue(queryClient, null)
    )
    const [isAgentSelectionEnabled, setIsAgentSelectionEnabled] = useState(true)
    const [isModelLocked, setIsModelLocked] = useState(false)

    const { isLoading: isAgentsLoading } = useQuery({
        queryKey: ['basesConhecimentos'],
        queryFn: listBasesConhecimentos,
        onSuccess: data => {
            const savedAgent = localStorage.getItem('selectedKnowledgeBase')
            data?.forEach(agente => {
                agente.selected = savedAgent ? agente.valueAgente === savedAgent : !agente.valueAgente
                agente.disabled = false
            })
            setSelectedAgent(data?.find(agente => agente.selected) ?? data?.find(a => !a.valueAgente))
        },
        staleTime: Infinity,
        cacheTime: Infinity,
        refetchOnWindowFocus: false
    })

    // Persiste agente selecionado no localStorage
    useEffect(() => {
        if (selectedAgent !== undefined) {
            localStorage.setItem('selectedKnowledgeBase', selectedAgent?.valueAgente ?? '')
        }
    }, [selectedAgent])

    // Lock de modelo por isLoading e modelo_selecionado
    useEffect(() => {
        setIsAgentSelectionEnabled(!activeChat?.isLoading)

        const modelo = activeChat?.modelo_selecionado
        if (modelo?.startsWith('o1-mini') || modelo?.startsWith('o3-mini') || modelo?.startsWith('o1')) {
            const agentDefault = getBasesConhecimentosByValue(queryClient, 'CONHECIMENTOGERAL')
            setSelectedAgent(agentDefault)
            setIsModelLocked(true)
        }
    }, [activeChat?.isLoading, activeChat?.modelo_selecionado, queryClient])

    // Lock de modelo por isStreamActive
    useEffect(() => {
        const modelo = activeChat?.modelo_selecionado
        if ((modelo?.startsWith('o1-mini') || modelo?.startsWith('o3-mini')) && activeChat?.isStreamActive) {
            const agentDefault = getBasesConhecimentosByValue(queryClient, 'CONHECIMENTOGERAL')
            setSelectedAgent(agentDefault)
            setIsModelLocked(true)
        }
    }, [activeChat?.isStreamActive, activeChat?.modelo_selecionado, queryClient])

    return {
        selectedAgent,
        setSelectedAgent,
        isAgentSelectionEnabled,
        isModelLocked,
        setIsModelLocked,
        isAgentsLoading
    }
}
