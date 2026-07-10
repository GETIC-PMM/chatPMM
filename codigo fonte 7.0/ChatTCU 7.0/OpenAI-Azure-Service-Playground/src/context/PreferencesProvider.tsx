import React, { createContext, useContext, ReactNode } from 'react'
import { usePreferences } from '../hooks/usePreferences'
import { UserPreferences, PreferencesUpdate } from '../infrastructure/utils/types'

interface PreferencesContextType {
    preferences: UserPreferences | null
    isLoading: boolean
    isSuccess: boolean
    isError: boolean
    error: string | null
    updatePreferences: (updates: Omit<PreferencesUpdate, 'theme'>) => Promise<void>
    reloadPreferences: () => Promise<UserPreferences | undefined>
    invalidateCache: () => void
    isUpdating: boolean
    language: string
    notifications: boolean
}

const PreferencesContext = createContext<PreferencesContextType | undefined>(undefined)

export const PreferencesProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
    const preferencesData = usePreferences()

    return <PreferencesContext.Provider value={preferencesData}>{children}</PreferencesContext.Provider>
}

export const usePreferencesContext = () => {
    const context = useContext(PreferencesContext)
    if (context === undefined) {
        throw new Error('usePreferencesContext deve ser usado dentro de um PreferencesProvider')
    }
    return context
}
