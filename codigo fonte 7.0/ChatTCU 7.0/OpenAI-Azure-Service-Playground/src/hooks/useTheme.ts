import { useState, useEffect, useCallback } from 'react'
import { usePreferences } from './usePreferences'
import { updateUserPreferences } from '../infrastructure/api'

export const useTheme = () => {
    const { preferences, isLoading: prefsLoading, isSuccess, isError } = usePreferences()
    const [isUpdating, setIsUpdating] = useState<boolean>(false)

    const [darkMode, setDarkMode] = useState<boolean>(() => {
        const stored = localStorage.getItem('app-theme')
        return stored === 'dark'
    })

    useEffect(() => {
        if (isSuccess && preferences) {
            const isDark = preferences.theme === 'dark'
            setDarkMode(isDark)
            localStorage.setItem('app-theme', preferences.theme)
        } else if (isError) {
            const stored = localStorage.getItem('app-theme')
            setDarkMode(stored === 'dark')
        }
    }, [preferences, isSuccess, isError])

    const setTheme = useCallback(async (isDark: boolean) => {
        const newTheme = isDark ? 'dark' : 'light'

        try {
            setIsUpdating(true)

            setDarkMode(isDark)
            localStorage.setItem('app-theme', newTheme)

            await updateUserPreferences({ theme: newTheme })
        } catch (error) {
            console.error('Erro ao salvar tema:', error)

            setDarkMode(!isDark)
            localStorage.setItem('app-theme', isDark ? 'light' : 'dark')
        } finally {
            setIsUpdating(false)
        }
    }, [])

    const toggleTheme = useCallback(() => {
        setTheme(!darkMode)
    }, [darkMode, setTheme])

    return {
        darkMode,
        setTheme,
        toggleTheme,
        isLoading: prefsLoading || isUpdating
    }
}
