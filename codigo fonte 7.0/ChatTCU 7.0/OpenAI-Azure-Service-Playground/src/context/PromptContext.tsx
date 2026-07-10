import React, { createContext, useContext, useState, ReactNode } from 'react'
import { useLocation } from 'react-router-dom'

interface PromptContextType {
    promptContent: string | undefined
    setPromptContent: (content: string | undefined) => void
}

const PromptContext = createContext<PromptContextType | undefined>(undefined)

export const usePromptContext: () => PromptContextType = () => {
    const location = useLocation()
    const isGabiAgent = location.pathname.includes('/gabi')
    const context = useContext(PromptContext)
    // Se for gabi agent, retorna um contexto vazio
    if (isGabiAgent) {
        return {
            promptContent: undefined,
            setPromptContent: () => {}
        }
    }
    if (!context) {
        throw new Error('usePromptContext deve ser usado dentro de PromptProvider')
    }
    return context
}

export const PromptProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
    const [promptContent, setPromptContent] = useState<string | undefined>(undefined)
    const contextValue = React.useMemo(() => ({ promptContent, setPromptContent }), [promptContent])

    return <PromptContext.Provider value={contextValue}>{children}</PromptContext.Provider>
}
