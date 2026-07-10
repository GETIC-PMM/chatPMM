import React, { createContext, useContext, ReactNode, useState, useCallback, useMemo } from 'react'

interface AgentContextType {
    agentId: string | null
    setAgentId: (agentId: string | null) => void
    clearAgentId: () => void
    isAgentActive: boolean
}

const AgentContext = createContext<AgentContextType | undefined>(undefined)

export const AgentProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
    const [agentId, setAgentIdState] = useState<string | null>(null)

    const setAgentId = useCallback((newAgentId: string | null) => {
        setAgentIdState(newAgentId)
    }, [])

    const clearAgentId = useCallback(() => {
        setAgentIdState(null)
    }, [])

    const isAgentActive = useMemo(() => {
        return agentId !== null && agentId !== undefined && agentId.trim() !== ''
    }, [agentId])

    const contextValue = useMemo(
        () => ({
            agentId,
            setAgentId,
            clearAgentId,
            isAgentActive
        }),
        [agentId, setAgentId, clearAgentId, isAgentActive]
    )

    return <AgentContext.Provider value={contextValue}>{children}</AgentContext.Provider>
}

export const useAgent = (): AgentContextType => {
    const context = useContext(AgentContext)
    if (!context) {
        throw new Error('useAgent deve ser usado dentro de um AgentProvider')
    }
    return context
}
