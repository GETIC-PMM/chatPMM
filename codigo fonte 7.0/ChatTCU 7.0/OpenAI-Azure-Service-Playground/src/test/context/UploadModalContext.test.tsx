import React from 'react'
import { render, renderHook, screen, act } from '@testing-library/react'
import { UploadModalProvider, useUploadModal } from '../../context/UploadModalContext'

describe('UploadModalContext', () => {
    beforeEach(() => {
        jest.clearAllMocks()
    })

    describe('UploadModalProvider', () => {
        it('deve renderizar children corretamente', () => {
            render(
                <UploadModalProvider>
                    <div data-testid='child'>Test Child</div>
                </UploadModalProvider>
            )

            expect(screen.getByTestId('child')).toBeInTheDocument()
            expect(screen.getByText('Test Child')).toBeInTheDocument()
        })

        it('deve fornecer valores iniciais corretos', () => {
            const TestComponent = () => {
                const { isUploadModalExternalCalled } = useUploadModal()
                return (
                    <div>
                        <span data-testid='external-called'>{isUploadModalExternalCalled.toString()}</span>
                    </div>
                )
            }

            render(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            expect(screen.getByTestId('external-called')).toHaveTextContent('false')
        })

        it('deve permitir mudança de estado através do setter', () => {
            const TestComponent = () => {
                const { isUploadModalExternalCalled, setIsUploadModalExternalCalled } = useUploadModal()
                return (
                    <div>
                        <span data-testid='external-called'>{isUploadModalExternalCalled.toString()}</span>
                        <button
                            onClick={() => setIsUploadModalExternalCalled(true)}
                            data-testid='set-true-btn'>
                            Set True
                        </button>
                        <button
                            onClick={() => setIsUploadModalExternalCalled(false)}
                            data-testid='set-false-btn'>
                            Set False
                        </button>
                    </div>
                )
            }

            render(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            expect(screen.getByTestId('external-called')).toHaveTextContent('false')

            act(() => {
                screen.getByTestId('set-true-btn').click()
            })

            expect(screen.getByTestId('external-called')).toHaveTextContent('true')

            act(() => {
                screen.getByTestId('set-false-btn').click()
            })

            expect(screen.getByTestId('external-called')).toHaveTextContent('false')
        })

        it('deve propagar mudanças para múltiplos consumers', () => {
            const Consumer1 = () => {
                const { isUploadModalExternalCalled } = useUploadModal()
                return <span data-testid='consumer1'>{isUploadModalExternalCalled.toString()}</span>
            }

            const Consumer2 = () => {
                const { isUploadModalExternalCalled } = useUploadModal()
                return <span data-testid='consumer2'>{isUploadModalExternalCalled.toString()}</span>
            }

            const Controller = () => {
                const { setIsUploadModalExternalCalled } = useUploadModal()
                return (
                    <button
                        onClick={() => setIsUploadModalExternalCalled(true)}
                        data-testid='controller-btn'>
                        Set True
                    </button>
                )
            }

            render(
                <UploadModalProvider>
                    <Consumer1 />
                    <Consumer2 />
                    <Controller />
                </UploadModalProvider>
            )

            expect(screen.getByTestId('consumer1')).toHaveTextContent('false')
            expect(screen.getByTestId('consumer2')).toHaveTextContent('false')

            act(() => {
                screen.getByTestId('controller-btn').click()
            })

            expect(screen.getByTestId('consumer1')).toHaveTextContent('true')
            expect(screen.getByTestId('consumer2')).toHaveTextContent('true')
        })

        it('deve funcionar com children undefined', () => {
            expect(() => {
                render(<UploadModalProvider>{undefined}</UploadModalProvider>)
            }).not.toThrow()
        })

        it('deve funcionar com múltiplos children', () => {
            render(
                <UploadModalProvider>
                    <div data-testid='child1'>Child 1</div>
                    <div data-testid='child2'>Child 2</div>
                    <div data-testid='child3'>Child 3</div>
                </UploadModalProvider>
            )

            expect(screen.getByTestId('child1')).toBeInTheDocument()
            expect(screen.getByTestId('child2')).toBeInTheDocument()
            expect(screen.getByTestId('child3')).toBeInTheDocument()
        })
    })

    describe('useUploadModal hook', () => {
        it('deve funcionar dentro do UploadModalProvider', () => {
            const wrapper = ({ children }: { children: React.ReactNode }) => (
                <UploadModalProvider>{children}</UploadModalProvider>
            )

            const { result } = renderHook(() => useUploadModal(), { wrapper })

            expect(result.current.isUploadModalExternalCalled).toBe(false)
            expect(typeof result.current.setIsUploadModalExternalCalled).toBe('function')
        })

        it('deve lançar erro quando usado fora do UploadModalProvider', () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            expect(() => {
                renderHook(() => useUploadModal())
            }).toThrow('useUploadModal must be used within a UploadModalProvider')

            consoleErrorSpy.mockRestore()
        })

        it('deve permitir mudança de estado através do hook', () => {
            const wrapper = ({ children }: { children: React.ReactNode }) => (
                <UploadModalProvider>{children}</UploadModalProvider>
            )

            const { result } = renderHook(() => useUploadModal(), { wrapper })

            expect(result.current.isUploadModalExternalCalled).toBe(false)

            act(() => {
                result.current.setIsUploadModalExternalCalled(true)
            })

            expect(result.current.isUploadModalExternalCalled).toBe(true)

            act(() => {
                result.current.setIsUploadModalExternalCalled(false)
            })

            expect(result.current.isUploadModalExternalCalled).toBe(false)
        })

        it('deve manter referência estável da função setter', () => {
            const wrapper = ({ children }: { children: React.ReactNode }) => (
                <UploadModalProvider>{children}</UploadModalProvider>
            )

            const { result, rerender } = renderHook(() => useUploadModal(), { wrapper })

            const firstSetter = result.current.setIsUploadModalExternalCalled

            act(() => {
                result.current.setIsUploadModalExternalCalled(true)
            })

            rerender()

            const secondSetter = result.current.setIsUploadModalExternalCalled

            expect(firstSetter).toBe(secondSetter)
        })
    })

    describe('Integração e Performance', () => {
        it('deve minimizar re-renders desnecessários', () => {
            let renderCount = 0

            const TestComponent = () => {
                renderCount++
                const { isUploadModalExternalCalled } = useUploadModal()
                return <span>{isUploadModalExternalCalled.toString()}</span>
            }

            const { rerender } = render(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            const initialRenderCount = renderCount

            rerender(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            expect(renderCount).toBe(initialRenderCount + 1)
        })

        it('deve permitir mudanças complexas de estado', () => {
            const TestComponent = () => {
                const { isUploadModalExternalCalled, setIsUploadModalExternalCalled } = useUploadModal()

                const handleToggle = () => {
                    setIsUploadModalExternalCalled(!isUploadModalExternalCalled)
                }

                const handleReset = () => {
                    setIsUploadModalExternalCalled(false)
                }

                return (
                    <div>
                        <span data-testid='state'>{isUploadModalExternalCalled.toString()}</span>
                        <button
                            onClick={handleToggle}
                            data-testid='toggle-btn'>
                            Toggle
                        </button>
                        <button
                            onClick={handleReset}
                            data-testid='reset-btn'>
                            Reset
                        </button>
                    </div>
                )
            }

            render(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            expect(screen.getByTestId('state')).toHaveTextContent('false')

            // Toggle para true
            act(() => {
                screen.getByTestId('toggle-btn').click()
            })
            expect(screen.getByTestId('state')).toHaveTextContent('true')

            // Toggle para false
            act(() => {
                screen.getByTestId('toggle-btn').click()
            })
            expect(screen.getByTestId('state')).toHaveTextContent('false')

            // Toggle para true novamente
            act(() => {
                screen.getByTestId('toggle-btn').click()
            })
            expect(screen.getByTestId('state')).toHaveTextContent('true')

            // Reset para false
            act(() => {
                screen.getByTestId('reset-btn').click()
            })
            expect(screen.getByTestId('state')).toHaveTextContent('false')
        })

        it('deve lidar com rapid state changes', () => {
            const TestComponent = () => {
                const { isUploadModalExternalCalled, setIsUploadModalExternalCalled } = useUploadModal()

                const handleRapidChanges = () => {
                    setIsUploadModalExternalCalled(true)
                    setIsUploadModalExternalCalled(false)
                    setIsUploadModalExternalCalled(true)
                }

                return (
                    <div>
                        <span data-testid='state'>{isUploadModalExternalCalled.toString()}</span>
                        <button
                            onClick={handleRapidChanges}
                            data-testid='rapid-btn'>
                            Rapid Changes
                        </button>
                    </div>
                )
            }

            render(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            expect(screen.getByTestId('state')).toHaveTextContent('false')

            act(() => {
                screen.getByTestId('rapid-btn').click()
            })

            // Após as mudanças rápidas, deve ficar com o último valor (true)
            expect(screen.getByTestId('state')).toHaveTextContent('true')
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
                useUploadModal()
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
})
