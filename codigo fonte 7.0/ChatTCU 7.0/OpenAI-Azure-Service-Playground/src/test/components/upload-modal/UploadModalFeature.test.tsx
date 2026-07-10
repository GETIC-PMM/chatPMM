import React from 'react'
import { render, screen, act } from '@testing-library/react'
import { UploadModalProvider, useUploadModal } from '../../../context/UploadModalContext'

// Componente de teste simples
const TestComponent = () => {
    const { isUploadModalExternalCalled, setIsUploadModalExternalCalled } = useUploadModal()

    const handleSetTrue = () => {
        act(() => {
            setIsUploadModalExternalCalled(true)
        })
    }

    const handleSetFalse = () => {
        act(() => {
            setIsUploadModalExternalCalled(false)
        })
    }

    return (
        <div>
            <div data-testid='state-display'>{isUploadModalExternalCalled.toString()}</div>
            <button
                onClick={handleSetTrue}
                data-testid='set-true-btn'>
                Set True
            </button>
            <button
                onClick={handleSetFalse}
                data-testid='set-false-btn'>
                Set False
            </button>
        </div>
    )
}

describe('Upload Modal Feature', () => {
    describe('UploadModalContext functionality', () => {
        it('deve fornecer estado inicial false', () => {
            render(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            expect(screen.getByTestId('state-display')).toHaveTextContent('false')
        })

        it('deve permitir mudança de estado para true', () => {
            render(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            expect(screen.getByTestId('state-display')).toHaveTextContent('false')

            act(() => {
                screen.getByTestId('set-true-btn').click()
            })

            expect(screen.getByTestId('state-display')).toHaveTextContent('true')
        })

        it('deve permitir mudança de estado para false', () => {
            render(
                <UploadModalProvider>
                    <TestComponent />
                </UploadModalProvider>
            )

            // Primeiro definir como true
            act(() => {
                screen.getByTestId('set-true-btn').click()
            })
            expect(screen.getByTestId('state-display')).toHaveTextContent('true')

            // Depois definir como false
            act(() => {
                screen.getByTestId('set-false-btn').click()
            })
            expect(screen.getByTestId('state-display')).toHaveTextContent('false')
        })

        it('deve lançar erro quando usado fora do provider', () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

            expect(() => {
                render(<TestComponent />)
            }).toThrow('useUploadModal must be used within a UploadModalProvider')

            consoleErrorSpy.mockRestore()
        })

        it('deve permitir múltiplos consumers', () => {
            const Consumer1 = () => {
                const { isUploadModalExternalCalled } = useUploadModal()
                return <div data-testid='consumer1'>{isUploadModalExternalCalled.toString()}</div>
            }

            const Consumer2 = () => {
                const { isUploadModalExternalCalled } = useUploadModal()
                return <div data-testid='consumer2'>{isUploadModalExternalCalled.toString()}</div>
            }

            const Controller = () => {
                const { setIsUploadModalExternalCalled } = useUploadModal()
                return (
                    <button
                        onClick={() =>
                            act(() => {
                                setIsUploadModalExternalCalled(true)
                            })
                        }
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
    })

    describe('Feature Integration', () => {
        it('deve simular comunicação entre componentes', () => {
            // Simular InputBox
            const MockInputBox = () => {
                const { setIsUploadModalExternalCalled } = useUploadModal()
                return (
                    <button
                        onClick={() =>
                            act(() => {
                                setIsUploadModalExternalCalled(true)
                            })
                        }
                        data-testid='input-upload-btn'>
                        InputBox Upload
                    </button>
                )
            }

            // Simular UploadDropDown
            const MockUploadDropDown = () => {
                const { isUploadModalExternalCalled } = useUploadModal()
                return <div data-testid='upload-dropdown'>Modal State: {isUploadModalExternalCalled.toString()}</div>
            }

            render(
                <UploadModalProvider>
                    <MockInputBox />
                    <MockUploadDropDown />
                </UploadModalProvider>
            )

            // Estado inicial
            expect(screen.getByTestId('upload-dropdown')).toHaveTextContent('Modal State: false')

            // Clicar no InputBox deve atualizar o UploadDropDown
            act(() => {
                screen.getByTestId('input-upload-btn').click()
            })
            expect(screen.getByTestId('upload-dropdown')).toHaveTextContent('Modal State: true')
        })
    })
})
