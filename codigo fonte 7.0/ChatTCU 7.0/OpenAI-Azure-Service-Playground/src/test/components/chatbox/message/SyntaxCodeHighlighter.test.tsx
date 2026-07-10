import { LocaleProvider } from 'src/context/LocaleContext'

import { render, screen, fireEvent, waitFor } from '@testing-library/react'

import SyntaxCodeHighlighter from '../../../../components/chat-box/message/syntax-code-highlighter/SyntaxCodeHighlighter'

describe('SyntaxCodeHighlighter', () => {
    const props = {
        texto: '```javascript\nconsole.log("Hello, world!")\n```',
        index: 0,
        conteudoEmPartes: ['```javascript\nconsole.log("Hello, world!")\n```']
    }

    beforeEach(() => {
        Object.assign(navigator, {
            clipboard: {
                writeText: jest.fn().mockResolvedValue(undefined)
            }
        })
    })

    afterEach(() => {
        // Limpa o mock do clipboard após cada teste
        jest.resetAllMocks()
    })

    test('displays MessageToast after copying', async () => {
        render(
            <LocaleProvider>
                <SyntaxCodeHighlighter {...props} />
            </LocaleProvider>
        )

        const copyIcon = screen.getByTestId('message__highlighter-copyicon')
        fireEvent.click(copyIcon)

        await waitFor(() => {
            expect(screen.getByText('Copiado para a área de transferência.')).toBeInTheDocument()
        })
    })

    test('does not show MessageToast initially', () => {
        render(
            <LocaleProvider>
                <SyntaxCodeHighlighter {...props} />
            </LocaleProvider>
        )

        expect(screen.queryByText('Copiado para a área de transferência.')).not.toBeInTheDocument()
    })

    test('calls setShowCopySuccess(false) when MessageToast onClose is triggered', async () => {
        render(
            <LocaleProvider>
                <SyntaxCodeHighlighter {...props} />
            </LocaleProvider>
        )

        const copyIcon = screen.getByTestId('message__highlighter-copyicon')
        fireEvent.click(copyIcon)

        const toast = await screen.findByText('Copiado para a área de transferência.')

        const closeButton = toast.closest('[role="alert"]')?.querySelector('button')
        expect(closeButton).toBeTruthy()

        if (closeButton) {
            fireEvent.click(closeButton)
        }

        await waitFor(() => {
            expect(screen.queryByText('Copiado para a área de transferência.')).not.toBeInTheDocument()
        })
    })
})
