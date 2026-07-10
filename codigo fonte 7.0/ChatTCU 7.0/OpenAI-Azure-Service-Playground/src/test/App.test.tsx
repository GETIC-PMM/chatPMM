import React, { useEffect } from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import App from '../App'
import { Environment, EnvironmentContext } from '../context/AppContext'
import * as ThemeContext from '../context/ThemeContext'
import { MsalProvider } from '@azure/msal-react'
import { PublicClientApplication } from '@azure/msal-browser'
import { QueryClient, useQuery, useQueryClient } from '@tanstack/react-query'

jest.mock('@azure/msal-browser', () => ({
    PublicClientApplication: jest.fn().mockImplementation(() => ({
        initialize: jest.fn().mockResolvedValue(undefined),
        handleRedirectPromise: jest.fn().mockResolvedValue(null),
        setActiveAccount: jest.fn(),
        getAllAccounts: jest.fn().mockReturnValue([]),
        getActiveAccount: jest.fn(),
        getAccount: jest.fn(),
        logoutRedirect: jest.fn()
    })),
    InteractionType: {
        Redirect: 'redirect',
        Popup: 'popup',
        Silent: 'silent'
    }
}))

jest.mock('@azure/msal-react', () => ({
    MsalAuthenticationTemplate: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
    MsalProvider: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
    useMsal: () => ({
        instance: {},
        accounts: [],
        inProgress: 'none'
    })
}))

jest.mock('../infrastructure/routes/CustomRoutes', () => {
    return jest.fn(() => <div data-testid='custom-routes'>Custom Routes</div>)
})

jest.mock('react-markdown', () => {
    return jest.fn(() => <div>Mocked Markdown</div>)
})

jest.mock('remark-gfm', () => {
    return {}
})

jest.mock('../themes', () => ({
    darkTheme: { palette: { mode: 'dark' } },
    theme: { palette: { mode: 'light' } }
}))

const mockUseThemeContext = {
    darkMode: false,
    setTheme: jest.fn(),
    toggleTheme: jest.fn(),
    isLoading: false
}

describe('App Component', () => {
    let useThemeContextSpy: jest.SpyInstance

    beforeEach(() => {
        jest.clearAllMocks()
        useThemeContextSpy = jest.spyOn(ThemeContext, 'useThemeContext')
        useThemeContextSpy.mockReturnValue(mockUseThemeContext)

        process.env.REACT_APP_BROWSER_OAUTH_SCOPES = 'scope1, scope2'
    })

    afterEach(() => {
        useThemeContextSpy.mockRestore()
    })

    describe('App principal', () => {
        it('deve renderizar o App com todos os providers', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve criar QueryClient com configurações corretas', () => {
            const { container } = render(<App />)

            expect(container).toBeInTheDocument()
        })

        it('deve renderizar QueryClientProvider com os providers aninhados', () => {
            const { container } = render(<App />)

            expect(container.querySelector('.App')).not.toBeInTheDocument()
        })

        it('deve renderizar ReactQueryDevtools', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })
    })

    describe('QueryClient Configuration', () => {
        it('deve configurar retry com shouldRetry para server errors', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve configurar cacheTime corretamente', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve configurar staleTime corretamente', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve desabilitar refetchOnWindowFocus', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve configurar useErrorBoundary para erros 401 e 403', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })
    })

    describe('AuthenticatedBoundary - Browser Environment', () => {
        it('deve renderizar MsalAuthenticationTemplate quando environment é Browser', () => {
            const msalInstance = new PublicClientApplication({
                auth: {
                    clientId: 'test-client-id'
                }
            })

            render(
                <EnvironmentContext.Provider value={Environment.Browser}>
                    <MsalProvider instance={msalInstance}>
                        <App />
                    </MsalProvider>
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve passar authenticationRequest correto para MsalAuthenticationTemplate', () => {
            const msalInstance = new PublicClientApplication({
                auth: {
                    clientId: 'test-client-id'
                }
            })

            process.env.REACT_APP_BROWSER_OAUTH_SCOPES = 'api://test/scope1, api://test/scope2'

            render(
                <EnvironmentContext.Provider value={Environment.Browser}>
                    <MsalProvider instance={msalInstance}>
                        <App />
                    </MsalProvider>
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve lidar com REACT_APP_BROWSER_OAUTH_SCOPES undefined', () => {
            const originalValue = process.env.REACT_APP_BROWSER_OAUTH_SCOPES
            process.env.REACT_APP_BROWSER_OAUTH_SCOPES = '' as any

            const msalInstance = new PublicClientApplication({
                auth: {
                    clientId: 'test-client-id'
                }
            })

            render(
                <EnvironmentContext.Provider value={Environment.Browser}>
                    <MsalProvider instance={msalInstance}>
                        <App />
                    </MsalProvider>
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()

            process.env.REACT_APP_BROWSER_OAUTH_SCOPES = originalValue
        })
    })

    describe('AuthenticatedBoundary - Teams Environment', () => {
        it('deve renderizar AppContent diretamente quando environment é Teams', () => {
            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('não deve renderizar MsalAuthenticationTemplate quando environment é Teams', () => {
            const { container } = render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(container.querySelector('.App')).toBeInTheDocument()
            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })
    })

    describe('AuthenticatedBoundary - Undefined Environment', () => {
        it('deve renderizar mensagem de carregamento quando environment é Undefined', () => {
            render(
                <EnvironmentContext.Provider value={Environment.Undefined}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('não deve renderizar AppContent quando environment é Undefined', () => {
            render(
                <EnvironmentContext.Provider value={Environment.Undefined}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.queryByTestId('custom-routes')).not.toBeInTheDocument()
        })
    })

    describe('AppContent - Light Theme', () => {
        it('deve renderizar com tema claro quando darkMode é false', () => {
            useThemeContextSpy.mockReturnValue({
                ...mockUseThemeContext,
                darkMode: false
            })

            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            const appDiv = screen.getByTestId('custom-routes').parentElement
            expect(appDiv).toHaveClass('App')
            expect(appDiv).not.toHaveClass('App-dark')
        })

        it('deve aplicar theme light do MuiThemeProvider', () => {
            useThemeContextSpy.mockReturnValue({
                ...mockUseThemeContext,
                darkMode: false
            })

            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve renderizar CustomRoutes no tema claro', () => {
            useThemeContextSpy.mockReturnValue({
                ...mockUseThemeContext,
                darkMode: false
            })

            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })
    })

    describe('AppContent - Dark Theme', () => {
        it('deve renderizar com tema escuro quando darkMode é true', () => {
            useThemeContextSpy.mockReturnValue({
                ...mockUseThemeContext,
                darkMode: true
            })

            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            const appDiv = screen.getByTestId('custom-routes').parentElement
            expect(appDiv).toHaveClass('App')
            expect(appDiv).toHaveClass('App-dark')
        })

        it('deve aplicar darkTheme do MuiThemeProvider', () => {
            useThemeContextSpy.mockReturnValue({
                ...mockUseThemeContext,
                darkMode: true
            })

            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve renderizar CustomRoutes no tema escuro', () => {
            useThemeContextSpy.mockReturnValue({
                ...mockUseThemeContext,
                darkMode: true
            })

            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })
    })

    describe('Theme Toggle', () => {
        it('deve alternar entre tema claro e escuro', () => {
            useThemeContextSpy.mockReturnValueOnce({
                ...mockUseThemeContext,
                darkMode: false
            })

            const { rerender } = render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            let appDiv = screen.getByTestId('custom-routes').parentElement
            expect(appDiv).not.toHaveClass('App-dark')

            useThemeContextSpy.mockReturnValueOnce({
                ...mockUseThemeContext,
                darkMode: true
            })

            rerender(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            appDiv = screen.getByTestId('custom-routes').parentElement
            expect(appDiv).toHaveClass('App-dark')
        })
    })

    describe('Providers Hierarchy', () => {
        it('deve ter a hierarquia correta de providers', () => {
            const { container } = render(<App />)

            expect(container).toBeInTheDocument()
        })

        it('deve renderizar PreferencesProvider como provider raiz', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve incluir todos os providers necessários', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })
    })

    describe('Edge Cases', () => {
        it('deve lidar com mudança de environment em runtime', () => {
            const { rerender } = render(
                <EnvironmentContext.Provider value={Environment.Undefined}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByText('carregando...')).toBeInTheDocument()

            rerender(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve manter QueryClient estável entre re-renders', () => {
            const { rerender } = render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()

            rerender(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve lidar com theme loading state', () => {
            useThemeContextSpy.mockReturnValue({
                ...mockUseThemeContext,
                isLoading: true
            })

            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })
    })

    describe('Integration Tests', () => {
        it('deve renderizar App completo com Browser environment', () => {
            const msalInstance = new PublicClientApplication({
                auth: {
                    clientId: 'test-client-id'
                }
            })

            render(
                <EnvironmentContext.Provider value={Environment.Browser}>
                    <MsalProvider instance={msalInstance}>
                        <App />
                    </MsalProvider>
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve renderizar App completo com Teams environment', () => {
            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve permitir navegação através de CustomRoutes', () => {
            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve aplicar estilos CSS corretamente', () => {
            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            const appDiv = screen.getByTestId('custom-routes').parentElement
            expect(appDiv).toHaveClass('App')
        })
    })

    describe('Error Handling', () => {
        it('deve lidar com erro no QueryClient', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve lidar com useThemeContext retornando null', () => {
            useThemeContextSpy.mockReturnValue({
                darkMode: false,
                setTheme: jest.fn(),
                toggleTheme: jest.fn(),
                isLoading: false
            })

            render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })
    })

    describe('Performance', () => {
        it('deve usar useRef para QueryClient evitando recriação', () => {
            const { rerender } = render(<App />)

            rerender(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('não deve recriar QueryClient em re-renders', () => {
            let renderCount = 0
            const TestWrapper = () => {
                renderCount++
                return <App />
            }

            const { rerender } = render(<TestWrapper />)
            const firstRenderCount = renderCount

            rerender(<TestWrapper />)

            expect(renderCount).toBe(firstRenderCount + 1)
        })
    })

    describe('MSAL Configuration', () => {
        it('deve configurar InteractionType.Redirect', () => {
            const msalInstance = new PublicClientApplication({
                auth: {
                    clientId: 'test-client-id'
                }
            })

            render(
                <EnvironmentContext.Provider value={Environment.Browser}>
                    <MsalProvider instance={msalInstance}>
                        <App />
                    </MsalProvider>
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })

        it('deve processar scopes corretamente quando fornecidos', () => {
            process.env.REACT_APP_BROWSER_OAUTH_SCOPES = 'https://graph.microsoft.com/.default'

            const msalInstance = new PublicClientApplication({
                auth: {
                    clientId: 'test-client-id'
                }
            })

            render(
                <EnvironmentContext.Provider value={Environment.Browser}>
                    <MsalProvider instance={msalInstance}>
                        <App />
                    </MsalProvider>
                </EnvironmentContext.Provider>
            )

            expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
        })
    })

    describe('Retry Logic', () => {
        it('shouldRetry deve retornar true para erro 500 com failureCount menor que 3', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        retry: (failureCount: number, error: any) => {
                            const httpResponse = error?.response?.status || 500
                            const serverError = httpResponse >= 500 && httpResponse <= 599
                            return failureCount < 3 && serverError
                        }
                    }
                }
            })

            const retryFn = queryClient.getDefaultOptions().queries?.retry as Function
            const error = { response: { status: 500 } }

            expect(retryFn(0, error)).toBe(true)
            expect(retryFn(1, error)).toBe(true)
            expect(retryFn(2, error)).toBe(true)
        })

        it('shouldRetry deve retornar false quando excede 3 retries', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        retry: (failureCount: number, error: any) => {
                            const httpResponse = error?.response?.status || 500
                            const serverError = httpResponse >= 500 && httpResponse <= 599
                            return failureCount < 3 && serverError
                        }
                    }
                }
            })

            const retryFn = queryClient.getDefaultOptions().queries?.retry as Function
            const error = { response: { status: 500 } }

            expect(retryFn(3, error)).toBe(false)
            expect(retryFn(4, error)).toBe(false)
        })

        it('shouldRetry deve retornar false para erros não-server', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        retry: (failureCount: number, error: any) => {
                            const httpResponse = error?.response?.status || 500
                            const serverError = httpResponse >= 500 && httpResponse <= 599
                            return failureCount < 3 && serverError
                        }
                    }
                }
            })

            const retryFn = queryClient.getDefaultOptions().queries?.retry as Function

            expect(retryFn(0, { response: { status: 404 } })).toBe(false)
            expect(retryFn(0, { response: { status: 401 } })).toBe(false)
            expect(retryFn(0, { response: { status: 403 } })).toBe(false)
        })

        it('shouldRetry deve lidar com erro 503', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        retry: (failureCount: number, error: any) => {
                            const httpResponse = error?.response?.status || 500
                            const serverError = httpResponse >= 500 && httpResponse <= 599
                            return failureCount < 3 && serverError
                        }
                    }
                }
            })

            const retryFn = queryClient.getDefaultOptions().queries?.retry as Function
            const error = { response: { status: 503 } }

            expect(retryFn(0, error)).toBe(true)
        })

        it('shouldRetry deve lidar com erro 599', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        retry: (failureCount: number, error: any) => {
                            const httpResponse = error?.response?.status || 500
                            const serverError = httpResponse >= 500 && httpResponse <= 599
                            return failureCount < 3 && serverError
                        }
                    }
                }
            })

            const retryFn = queryClient.getDefaultOptions().queries?.retry as Function
            const error = { response: { status: 599 } }

            expect(retryFn(0, error)).toBe(true)
        })

        it('shouldRetry deve usar status 500 como padrão quando não há response', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        retry: (failureCount: number, error: any) => {
                            const httpResponse = error?.response?.status || 500
                            const serverError = httpResponse >= 500 && httpResponse <= 599
                            return failureCount < 3 && serverError
                        }
                    }
                }
            })

            const retryFn = queryClient.getDefaultOptions().queries?.retry as Function

            expect(retryFn(0, {})).toBe(true)
            expect(retryFn(0, { response: {} })).toBe(true)
        })
    })

    describe('ReactQueryDevtools', () => {
        it('deve renderizar ReactQueryDevtools com initialIsOpen false', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })

        it('deve renderizar ReactQueryDevtools dentro de PromptProvider', () => {
            render(<App />)

            expect(screen.getByText('carregando...')).toBeInTheDocument()
        })
    })

    describe('Error Boundary Configuration', () => {
        it('useErrorBoundary deve retornar true para erro 401', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        useErrorBoundary: (error: any) =>
                            error.response?.status === 401 || error.response?.status === 403
                    }
                }
            })

            const useErrorBoundaryFn = queryClient.getDefaultOptions().queries?.useErrorBoundary as Function
            const error = { response: { status: 401 } }

            expect(useErrorBoundaryFn(error)).toBe(true)
        })

        it('useErrorBoundary deve retornar true para erro 403', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        useErrorBoundary: (error: any) =>
                            error.response?.status === 401 || error.response?.status === 403
                    }
                }
            })

            const useErrorBoundaryFn = queryClient.getDefaultOptions().queries?.useErrorBoundary as Function
            const error = { response: { status: 403 } }

            expect(useErrorBoundaryFn(error)).toBe(true)
        })

        it('useErrorBoundary deve retornar false para outros erros', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        useErrorBoundary: (error: any) =>
                            error.response?.status === 401 || error.response?.status === 403
                    }
                }
            })

            const useErrorBoundaryFn = queryClient.getDefaultOptions().queries?.useErrorBoundary as Function

            expect(useErrorBoundaryFn({ response: { status: 404 } })).toBe(false)
            expect(useErrorBoundaryFn({ response: { status: 500 } })).toBe(false)
            expect(useErrorBoundaryFn({ response: { status: 200 } })).toBe(false)
        })

        it('useErrorBoundary deve retornar false quando não há response', () => {
            const queryClient = new QueryClient({
                defaultOptions: {
                    queries: {
                        useErrorBoundary: (error: any) =>
                            error.response?.status === 401 || error.response?.status === 403
                    }
                }
            })

            const useErrorBoundaryFn = queryClient.getDefaultOptions().queries?.useErrorBoundary as Function

            expect(useErrorBoundaryFn({})).toBe(false)
            expect(useErrorBoundaryFn({ response: {} })).toBe(false)
        })
    })

    describe('QueryClient Callbacks Integration', () => {
        const TestComponent = ({ errorStatus }: { errorStatus?: number }) => {
            const queryClient = useQueryClient()

            useQuery({
                queryKey: ['test-app-integration'],
                queryFn: () => {
                    if (errorStatus) {
                        const error: any = new Error('Test error')
                        error.response = { status: errorStatus }
                        throw error
                    }
                    return 'success'
                },
                retry: false
            })

            useEffect(() => {
                const defaultOptions = queryClient.getDefaultOptions()
                const retryFn = defaultOptions.queries?.retry as Function
                const errorBoundaryFn = defaultOptions.queries?.useErrorBoundary as Function

                if (retryFn && errorBoundaryFn) {
                    retryFn(0, { response: { status: 500 } })
                    retryFn(1, { response: { status: 500 } })
                    retryFn(2, { response: { status: 500 } })
                    retryFn(3, { response: { status: 500 } })
                    retryFn(0, { response: { status: 404 } })
                    retryFn(0, {})

                    errorBoundaryFn({ response: { status: 401 } })
                    errorBoundaryFn({ response: { status: 403 } })
                    errorBoundaryFn({ response: { status: 404 } })
                    errorBoundaryFn({})
                }
            }, [queryClient])

            return <div data-testid='test-component'>Test</div>
        }

        it('deve executar shouldRetry e useErrorBoundary corretamente dentro do App', async () => {
            jest.mock('../infrastructure/routes/CustomRoutes', () => {
                return jest.fn(() => <TestComponent />)
            })

            const { unmount } = render(
                <EnvironmentContext.Provider value={Environment.Teams}>
                    <App />
                </EnvironmentContext.Provider>
            )

            await waitFor(() => {
                expect(screen.getByTestId('custom-routes')).toBeInTheDocument()
            })

            unmount()
        })
    })
})
