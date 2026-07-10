import React, { createContext, useContext, useMemo, useState, ReactNode } from 'react'

interface PromptUIContextProps {
    openCreatePromptModal: boolean
    setOpenCreatePromptModal: (open: boolean) => void
    promptLibraryDrawerOpen: boolean
    setPromptLibraryDrawerOpen: (open: boolean) => void
    promptModalText: string
    setPromptModalText: (text: string) => void
}

const PromptUIContext = createContext<PromptUIContextProps | undefined>(undefined)

export const usePromptUIContext = () => {
    const context = useContext(PromptUIContext)
    if (!context) {
        throw new Error('usePromptUIContext must be used within a PromptUIProvider')
    }
    return context
}

export const PromptUIProvider = ({ children }: { children: ReactNode }) => {
    const [openCreatePromptModal, setOpenCreatePromptModal] = useState(false)
    const [promptLibraryDrawerOpen, setPromptLibraryDrawerOpen] = useState(false)
    const [promptModalText, setPromptModalText] = useState('')

    const value = useMemo(
        () => ({
            openCreatePromptModal,
            setOpenCreatePromptModal,
            promptLibraryDrawerOpen,
            setPromptLibraryDrawerOpen,
            promptModalText,
            setPromptModalText
        }),
        [openCreatePromptModal, promptLibraryDrawerOpen, promptModalText]
    )

    return <PromptUIContext.Provider value={value}>{children}</PromptUIContext.Provider>
}
