/* eslint-disable @typescript-eslint/no-extra-semi */
import React from 'react'
import { render, renderHook, screen, act, waitFor } from '@testing-library/react'
import { ThemeProvider, useThemeContext, useDarkMode } from '../../context/ThemeContext'
import * as useThemeHook from '../../hooks/useTheme'

const mockUseTheme = {
    darkMode: false,
    setTheme: jest.fn(),
    toggleTheme: jest.fn(),
    isLoading: false
}

const useThemeSpy = jest.spyOn(useThemeHook, 'useTheme')

describe('ThemeContext', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        useThemeSpy.mockReturnValue(mockUseTheme)
    })

    describe('ThemeProvider', () => {
        it('deve renderizar children corretamente', () => {
            render(
                <ThemeProvider>
                    <div data-testid='child'>Test Child</div>
                </ThemeProvider>
            )

            expect(screen.getByTestId('child')).toBeInTheDocument()
            expect(screen.getByText('Test Child')).toBeInTheDocument()
        })

        it('deve chamar useTheme hook', () => {
            render(
                <ThemeProvider>
                    <div>Test</div>
                </ThemeProvider>
            )

            expect(useThemeSpy).toHaveBeenCalledTimes(1)
        })

        it('deve fornecer o contexto do tema para children', () => {
            const TestComponent = () => {
                const { darkMode, setTheme, toggleTheme, isLoading } = useThemeContext()
                return (
                    <div>
                        <span data-testid='darkMode'>{darkMode.toString()}</span>
                        <span data-testid='isLoading'>{isLoading.toString()}</span>
                        <button onClick={() => setTheme(true)}>Set Dark</button>
                        <button onClick={toggleTheme}>Toggle</button>
                    </div>
                )
            }

            render(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            expect(screen.getByTestId('darkMode')).toHaveTextContent('false')
            expect(screen.getByTestId('isLoading')).toHaveTextContent('false')
            expect(screen.getByText('Set Dark')).toBeInTheDocument()
            expect(screen.getByText('Toggle')).toBeInTheDocument()
        })

        it('deve atualizar contexto quando useTheme retorna novos valores', () => {
            const TestComponent = () => {
                const { darkMode } = useThemeContext()
                return <span data-testid='darkMode'>{darkMode.toString()}</span>
            }

            const { rerender } = render(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            expect(screen.getByTestId('darkMode')).toHaveTextContent('false')

            useThemeSpy.mockReturnValue({
                ...mockUseTheme,
                darkMode: true
            })

            rerender(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            expect(screen.getByTestId('darkMode')).toHaveTextContent('true')
        })

        it('deve propagar mudanças de loading state', () => {
            const TestComponent = () => {
                const { isLoading } = useThemeContext()
                return <span data-testid='isLoading'>{isLoading.toString()}</span>
            }

            const { rerender } = render(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            expect(screen.getByTestId('isLoading')).toHaveTextContent('false')

            useThemeSpy.mockReturnValue({
                ...mockUseTheme,
                isLoading: true
            })

            rerender(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            expect(screen.getByTestId('isLoading')).toHaveTextContent('true')
        })

        it('deve fornecer funções funcionais do contexto', () => {
            const setThemeMock = jest.fn()
            const toggleThemeMock = jest.fn()

            useThemeSpy.mockReturnValue({
                ...mockUseTheme,
                setTheme: setThemeMock,
                toggleTheme: toggleThemeMock
            })

            const TestComponent = () => {
                const { setTheme, toggleTheme } = useThemeContext()
                return (
                    <div>
                        <button
                            onClick={() => setTheme(true)}
                            data-testid='set-dark'>
                            Set Dark
                        </button>
                        <button
                            onClick={toggleTheme}
                            data-testid='toggle'>
                            Toggle
                        </button>
                    </div>
                )
            }

            render(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            act(() => {
                screen.getByTestId('set-dark').click()
            })

            act(() => {
                screen.getByTestId('toggle').click()
            })

            expect(setThemeMock).toHaveBeenCalledWith(true)
            expect(toggleThemeMock).toHaveBeenCalled()
        })
    })

    describe('useThemeContext', () => {
        it('deve funcionar dentro do ThemeProvider', () => {
            const wrapper = ({ children }: { children: React.ReactNode }) => <ThemeProvider>{children}</ThemeProvider>

            const { result } = renderHook(() => useThemeContext(), { wrapper })

            expect(result.current).toEqual(mockUseTheme)
        })

        it('deve lançar erro quando usado fora do ThemeProvider', () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            expect(() => {
                renderHook(() => useThemeContext())
            }).toThrow('useThemeContext deve ser usado dentro de um ThemeProvider')

            consoleErrorSpy.mockRestore()
        })

        it('deve retornar o mesmo valor do hook useTheme através do contexto', () => {
            const customThemeValue = {
                darkMode: true,
                setTheme: jest.fn(),
                toggleTheme: jest.fn(),
                isLoading: true
            }

            useThemeSpy.mockReturnValue(customThemeValue)

            const wrapper = ({ children }: { children: React.ReactNode }) => <ThemeProvider>{children}</ThemeProvider>

            const { result } = renderHook(() => useThemeContext(), { wrapper })

            expect(result.current).toEqual(customThemeValue)
        })

        it('deve ser estável entre re-renders quando valores não mudam', () => {
            const wrapper = ({ children }: { children: React.ReactNode }) => <ThemeProvider>{children}</ThemeProvider>

            const { result, rerender } = renderHook(() => useThemeContext(), { wrapper })

            const firstResult = result.current

            rerender()

            const secondResult = result.current

            expect(firstResult.setTheme).toBe(secondResult.setTheme)
            expect(firstResult.toggleTheme).toBe(secondResult.toggleTheme)
        })
    })

    describe('useDarkMode (alias)', () => {
        it('deve funcionar como alias para useThemeContext', () => {
            const wrapper = ({ children }: { children: React.ReactNode }) => <ThemeProvider>{children}</ThemeProvider>

            const { result: themeContextResult } = renderHook(() => useThemeContext(), { wrapper })
            const { result: darkModeResult } = renderHook(() => useDarkMode(), { wrapper })

            expect(themeContextResult.current).toEqual(darkModeResult.current)
        })

        it('deve lançar erro quando usado fora do provider (como useThemeContext)', () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            expect(() => {
                renderHook(() => useDarkMode())
            }).toThrow('useThemeContext deve ser usado dentro de um ThemeProvider')

            consoleErrorSpy.mockRestore()
        })

        it('deve retornar os mesmos valores que useThemeContext', () => {
            const customValue = {
                darkMode: true,
                setTheme: jest.fn(),
                toggleTheme: jest.fn(),
                isLoading: false
            }

            useThemeSpy.mockReturnValue(customValue)

            const wrapper = ({ children }: { children: React.ReactNode }) => <ThemeProvider>{children}</ThemeProvider>

            const { result } = renderHook(() => useDarkMode(), { wrapper })

            expect(result.current).toEqual(customValue)
        })
    })

    describe('Integração completa', () => {
        it('deve permitir fluxo completo de mudança de tema através do contexto', async () => {
            const setThemeMock = jest.fn().mockResolvedValue(undefined)
            const toggleThemeMock = jest.fn()

            useThemeSpy
                .mockReturnValueOnce({
                    darkMode: false,
                    setTheme: setThemeMock,
                    toggleTheme: toggleThemeMock,
                    isLoading: false
                })
                .mockReturnValueOnce({
                    darkMode: true,
                    setTheme: setThemeMock,
                    toggleTheme: toggleThemeMock,
                    isLoading: false
                })

            const TestComponent = () => {
                const { darkMode, setTheme, toggleTheme } = useThemeContext()
                return (
                    <div>
                        <span data-testid='current-theme'>{darkMode ? 'dark' : 'light'}</span>
                        <button
                            onClick={() => setTheme(true)}
                            data-testid='set-dark'>
                            Set Dark
                        </button>
                        <button
                            onClick={toggleTheme}
                            data-testid='toggle'>
                            Toggle
                        </button>
                    </div>
                )
            }

            const { rerender } = render(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            expect(screen.getByTestId('current-theme')).toHaveTextContent('light')

            // Simular mudança de tema
            act(() => {
                screen.getByTestId('set-dark').click()
            })

            rerender(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            expect(setThemeMock).toHaveBeenCalledWith(true)
        })

        it('deve lidar com múltiplos consumers do contexto', () => {
            const Consumer1 = () => {
                const { darkMode } = useThemeContext()
                return <span data-testid='consumer1'>{darkMode.toString()}</span>
            }

            const Consumer2 = () => {
                const { isLoading } = useThemeContext()
                return <span data-testid='consumer2'>{isLoading.toString()}</span>
            }

            const Consumer3 = () => {
                const { darkMode } = useDarkMode() // Usando alias
                return <span data-testid='consumer3'>{darkMode.toString()}</span>
            }

            render(
                <ThemeProvider>
                    <Consumer1 />
                    <Consumer2 />
                    <Consumer3 />
                </ThemeProvider>
            )

            expect(screen.getByTestId('consumer1')).toHaveTextContent('false')
            expect(screen.getByTestId('consumer2')).toHaveTextContent('false')
            expect(screen.getByTestId('consumer3')).toHaveTextContent('false')
        })

        it('deve propagar mudanças para todos os consumers', () => {
            const Consumer1 = () => {
                const { darkMode } = useThemeContext()
                return <span data-testid='consumer1'>{darkMode.toString()}</span>
            }

            const Consumer2 = () => {
                const { darkMode } = useDarkMode()
                return <span data-testid='consumer2'>{darkMode.toString()}</span>
            }

            const { rerender } = render(
                <ThemeProvider>
                    <Consumer1 />
                    <Consumer2 />
                </ThemeProvider>
            )

            expect(screen.getByTestId('consumer1')).toHaveTextContent('false')
            expect(screen.getByTestId('consumer2')).toHaveTextContent('false')

            useThemeSpy.mockReturnValue({
                ...mockUseTheme,
                darkMode: true
            })

            rerender(
                <ThemeProvider>
                    <Consumer1 />
                    <Consumer2 />
                </ThemeProvider>
            )

            expect(screen.getByTestId('consumer1')).toHaveTextContent('true')
            expect(screen.getByTestId('consumer2')).toHaveTextContent('true')
        })
    })

    describe('Performance e Re-renders', () => {
        it('deve minimizar re-renders desnecessários', () => {
            let renderCount = 0

            const TestComponent = () => {
                renderCount++
                const { darkMode } = useThemeContext()
                return <span>{darkMode.toString()}</span>
            }

            const { rerender } = render(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            const initialRenderCount = renderCount

            rerender(
                <ThemeProvider>
                    <TestComponent />
                </ThemeProvider>
            )

            expect(renderCount).toBe(initialRenderCount + 1)
        })
    })

    describe('Error Boundaries', () => {
        it('deve permitir captura de erros por error boundaries', () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            class ErrorBoundary extends React.Component<{ children: React.ReactNode }, { hasError: boolean }> {
                constructor(props: any) {
                    super(props)
                    this.state = { hasError: false }
                }

                static getDerivedStateFromError() {
                    return { hasError: true }
                }

                render() {
                    if (this.state.hasError) {
                        return <div data-testid='error-fallback'>Error occurred</div>
                    }

                    return this.props.children
                }
            }

            const ProblemComponent = () => {
                useThemeContext()
                return <div>Should not render</div>
            }

            render(
                <ErrorBoundary>
                    <ProblemComponent />
                </ErrorBoundary>
            )

            expect(screen.getByTestId('error-fallback')).toBeInTheDocument()

            consoleErrorSpy.mockRestore()
        })
    })

    describe('Edge Cases', () => {
        it('deve lidar com mudanças de children no provider', () => {
            const { rerender } = render(
                <ThemeProvider>
                    <div data-testid='child1'>Child 1</div>
                </ThemeProvider>
            )

            expect(screen.getByTestId('child1')).toBeInTheDocument()

            rerender(
                <ThemeProvider>
                    <div data-testid='child2'>Child 2</div>
                </ThemeProvider>
            )

            expect(screen.queryByTestId('child1')).not.toBeInTheDocument()
            expect(screen.getByTestId('child2')).toBeInTheDocument()
        })

        it('deve funcionar com children undefined', () => {
            expect(() => {
                render(<ThemeProvider>{undefined}</ThemeProvider>)
            }).not.toThrow()
        })

        it('deve funcionar com múltiplos children', () => {
            render(
                <ThemeProvider>
                    <div data-testid='child1'>Child 1</div>
                    <div data-testid='child2'>Child 2</div>
                    <div data-testid='child3'>Child 3</div>
                </ThemeProvider>
            )

            expect(screen.getByTestId('child1')).toBeInTheDocument()
            expect(screen.getByTestId('child2')).toBeInTheDocument()
            expect(screen.getByTestId('child3')).toBeInTheDocument()
        })
    })
})
