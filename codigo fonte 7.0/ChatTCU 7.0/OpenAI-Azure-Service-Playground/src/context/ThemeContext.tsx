import React, { createContext, useContext, ReactNode, useEffect } from 'react'
import { useTheme } from '../hooks/useTheme'

interface ThemeContextType {
    darkMode: boolean
    setTheme: (isDark: boolean) => Promise<void>
    toggleTheme: () => void
    isLoading: boolean
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined)

export const ThemeProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
    const themeHook = useTheme()

    useEffect(() => {
        const body = document.querySelector('body')
        if (!body) return

        if (themeHook.darkMode) {
            body.classList.add('App-dark')
            body.setAttribute('data-theme', 'dark')
        } else {
            body.classList.remove('App-dark')
            body.setAttribute('data-theme', 'light')
        }
    }, [themeHook.darkMode])

    useEffect(() => {
        const metaThemeColor = document.querySelector('meta[name="theme-color"]')
        if (metaThemeColor) {
            metaThemeColor.setAttribute('content', themeHook.darkMode ? '#121212' : '#ffffff')
        } else {
            const meta = document.createElement('meta')
            meta.name = 'theme-color'
            meta.content = themeHook.darkMode ? '#121212' : '#ffffff'
            document.getElementsByTagName('head')[0].appendChild(meta)
        }
    }, [themeHook.darkMode])

    return <ThemeContext.Provider value={themeHook}>{children}</ThemeContext.Provider>
}

export const useThemeContext = () => {
    const context = useContext(ThemeContext)
    if (context === undefined) {
        throw new Error('useThemeContext deve ser usado dentro de um ThemeProvider')
    }
    return context
}

export const useDarkMode = useThemeContext

export const useThemeMode = () => {
    const { darkMode } = useThemeContext()
    return darkMode
}

export const useThemeToggle = () => {
    const { toggleTheme, isLoading } = useThemeContext()
    return { toggleTheme, isLoading }
}
