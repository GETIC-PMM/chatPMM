/* eslint-disable @typescript-eslint/no-explicit-any */
import { ThemeProvider as MuiThemeProvider } from '@mui/material'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { useContext, useRef } from 'react'
import { Environment, EnvironmentContext } from './context/AppContext'
import { MsalAuthenticationTemplate } from '@azure/msal-react'
import CustomRoutes from './infrastructure/routes/CustomRoutes'
import { darkTheme, theme } from './themes'
import { InteractionType } from '@azure/msal-browser'
import { useThemeContext, ThemeProvider } from './context/ThemeContext'
import { AlertProvider } from './context/AlertContext'
import { LocaleProvider } from './context/LocaleContext'
import { PromptProvider } from './context/PromptContext'
import { PromptUIProvider } from './context/PromptUIContext'
import { PreferencesProvider } from './context/PreferencesProvider'
import { AgentProvider } from './context/AgentContext'
import { CitationProvider } from './context/CitationContext'
import { NextStepProvider, NextStepReact } from 'nextstepjs'
import { chatTours } from './tours/chatTours'
import { useNextStepOverride } from './tours/useNextStepOverride'
import { useAutoOnboarding } from './hooks/useAutoOnboarding'
import './App.scss'
import './print.scss'
import './tours/nextstep-custom.scss'

const MAXIMUM_RETRIES = 3

const AuthenticatedBoundary = () => {
    const env = useContext(EnvironmentContext)
    if (env === Environment.Browser) {
        const authRequest = {
            scopes: process.env.REACT_APP_BROWSER_OAUTH_SCOPES?.split(', ')
        }
        return (
            <MsalAuthenticationTemplate
                interactionType={InteractionType.Redirect}
                authenticationRequest={authRequest}>
                <AppContent />
            </MsalAuthenticationTemplate>
        )
    } else if (env === Environment.Teams) {
        return <AppContent />
    }
    return <div>carregando...</div>
}

const OnboardingWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    useAutoOnboarding()
    return <>{children}</>
}

const AppContent = () => {
    const { darkMode } = useThemeContext()
    useNextStepOverride()

    return (
        <MuiThemeProvider theme={darkMode ? darkTheme : theme}>
            <div className={`App ${darkMode ? 'App-dark' : ''}`}>
                <NextStepProvider>
                    <OnboardingWrapper>
                        <NextStepReact
                            steps={chatTours}
                            overlayZIndex={1400}>
                            <CustomRoutes />
                        </NextStepReact>
                    </OnboardingWrapper>
                </NextStepProvider>
            </div>
        </MuiThemeProvider>
    )
}

// GroupedProviders component to reduce nesting
const GroupedProviders: React.FC<{ children: React.ReactNode }> = ({ children }) => (
    <PreferencesProvider>
        <ThemeProvider>
            <LocaleProvider>
                <AlertProvider>
                    <AgentProvider>{children}</AgentProvider>
                </AlertProvider>
            </LocaleProvider>
        </ThemeProvider>
    </PreferencesProvider>
)

const PromptProviders: React.FC<{ children: React.ReactNode }> = ({ children }) => (
    <PromptProvider>
        <PromptUIProvider>
            <CitationProvider>{children}</CitationProvider>
        </PromptUIProvider>
        <ReactQueryDevtools initialIsOpen={false} />
    </PromptProvider>
)

const App = () => {
    const shouldRetry = (failureCount: number, error: any) => {
        const httpResponse = error?.response?.status ?? 500
        const serverError = httpResponse >= 500 && httpResponse <= 599
        return failureCount < MAXIMUM_RETRIES && serverError
    }

    const queryContextRef = useRef<QueryClient>(
        new QueryClient({
            defaultOptions: {
                queries: {
                    retry: shouldRetry,
                    cacheTime: 1000 * 60 * 60, // 1 hour
                    staleTime: 1000 * 60 * 60, // 1 hour
                    refetchOnWindowFocus: false,
                    useErrorBoundary: (error: any) => error.response?.status === 401 || error.response?.status === 403
                }
            }
        })
    )

    return (
        <QueryClientProvider client={queryContextRef.current}>
            <GroupedProviders>
                <PromptProviders>
                    <AuthenticatedBoundary />
                </PromptProviders>
            </GroupedProviders>
        </QueryClientProvider>
    )
}

export default App
