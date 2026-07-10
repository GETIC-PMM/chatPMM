/* eslint-disable @typescript-eslint/no-extra-semi */
import React from 'react'
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react'
import '@testing-library/jest-dom'
//import CopyLink, { getMessage } from '../../../utils/CopyLink'
import { LOCALES } from 'src/locales'
import CopyLink, { getMessage } from 'src/utils/CopyLink'

jest.mock('src/design-system', () => ({
    ButtonUnio: ({ children, onClick, ...props }: any) => (
        <button
            onClick={onClick}
            {...props}>
            {children}
        </button>
    )
}))

jest.mock('src/locales', () => ({
    LOCALES: { PORTUGUESE: 'pt' },
    messages: {
        pt: {
            'msg.linkCopiadoAreaTransferencia': 'Link copiado na área de transferência',
            'msg.linkErroCopiar': 'Erro ao copiar o link'
        }
    }
}))

const mockHandleAlert = jest.fn()
const defaultProps = {
    url: 'https://example.com/link',
    handleAlert: mockHandleAlert
}

describe('getMessage', () => {
    it('deve retornar a mensagem correta para uma chave existente', () => {
        const result = getMessage('msg.linkCopiadoAreaTransferencia')
        expect(result).toBe('Link copiado na área de transferência')
    })

    it('deve retornar [chave] para chave inexistente', () => {
        const result = getMessage('chave.inexistente')
        expect(result).toBe('[chave.inexistente]')
    })

    it('deve usar locale informado', () => {
        const result = getMessage('msg.linkErroCopiar', LOCALES.PORTUGUESE)
        expect(result).toBe('Erro ao copiar o link')
    })
})

describe('CopyLink', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        jest.useFakeTimers()

        Object.defineProperty(navigator, 'clipboard', {
            configurable: true,
            value: {
                writeText: jest.fn()
            }
        })
    })

    afterEach(() => {
        jest.useRealTimers()
    })

    describe('Renderização', () => {
        it('deve renderizar o botão de copiar link', () => {
            render(<CopyLink {...defaultProps} />)
            expect(screen.getByTestId('copy-link-container')).toBeInTheDocument()
            expect(screen.getByText('Copiar link')).toBeInTheDocument()
        })

        it('deve exibir tooltip "Copiar link" por padrão', () => {
            render(<CopyLink {...defaultProps} />)
            expect(screen.getByRole('button', { name: 'Copiar link' })).toBeInTheDocument()
        })
    })

    describe('handleCopy - sucesso', () => {
        beforeEach(() => {
            ;(navigator.clipboard.writeText as jest.Mock).mockResolvedValue(undefined)
        })

        it('deve chamar clipboard.writeText com a URL correta', async () => {
            render(<CopyLink {...defaultProps} />)
            fireEvent.click(screen.getByTestId('copy-link-container'))

            await waitFor(() => {
                expect(navigator.clipboard.writeText).toHaveBeenCalledWith('https://example.com/link')
            })
        })

        it('deve chamar handleAlert com severity "success" após copiar', async () => {
            render(<CopyLink {...defaultProps} />)
            fireEvent.click(screen.getByTestId('copy-link-container'))

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Link copiado na área de transferência')
            })
        })

        it('deve resetar estado "copied" após 2 segundos', async () => {
            render(<CopyLink {...defaultProps} />)
            fireEvent.click(screen.getByTestId('copy-link-container'))

            await waitFor(() => {
                expect(navigator.clipboard.writeText).toHaveBeenCalled()
            })

            act(() => {
                jest.advanceTimersByTime(2000)
            })

            // Estado volta ao normal sem erros
            expect(screen.getByTestId('copy-link-container')).toBeInTheDocument()
        })

        it('deve bloquear propagação do evento ao clicar', async () => {
            const parentClickHandler = jest.fn()
            render(
                // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-static-element-interactions
                <div onClick={parentClickHandler}>
                    <CopyLink {...defaultProps} />
                </div>
            )

            fireEvent.click(screen.getByTestId('copy-link-container'))

            await waitFor(() => {
                expect(navigator.clipboard.writeText).toHaveBeenCalled()
            })

            expect(parentClickHandler).not.toHaveBeenCalled()
        })
    })

    describe('handleCopy - erro', () => {
        beforeEach(() => {
            ;(navigator.clipboard.writeText as jest.Mock).mockRejectedValue(new Error('Falha'))
            jest.spyOn(console, 'error').mockImplementation(() => {})
        })

        afterEach(() => {
            ;(console.error as jest.Mock).mockRestore()
        })

        it('deve chamar handleAlert com severity "error" quando clipboard falha', async () => {
            render(<CopyLink {...defaultProps} />)
            fireEvent.click(screen.getByTestId('copy-link-container'))

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao copiar o link')
            })
        })

        it('deve logar o erro no console quando clipboard falha', async () => {
            render(<CopyLink {...defaultProps} />)
            fireEvent.click(screen.getByTestId('copy-link-container'))

            await waitFor(() => {
                expect(console.error).toHaveBeenCalledWith('Erro ao copiar: ', expect.any(Error))
            })
        })
    })
})
