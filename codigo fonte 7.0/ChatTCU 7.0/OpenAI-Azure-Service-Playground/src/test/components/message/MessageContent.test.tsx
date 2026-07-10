import React from 'react'
import { render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/extend-expect'
import { IMessageHistory } from '../../../infrastructure/utils/types'
import MessageContent from '../../../components/chat-box/message/MessageContent'
import { LocaleProvider } from 'src/context/LocaleContext'

jest.mock('../../../browser-auth', () => {
    return {
        msalInstance: {
            initialize: jest.fn().mockResolvedValue(undefined),
            handleRedirectPromise: jest.fn().mockResolvedValue(null),
            setActiveAccount: jest.fn(),
            getAllAccounts: jest.fn().mockReturnValue([]),
            getActiveAccount: jest.fn(),
            logoutRedirect: jest.fn()
        }
    }
})

const mockMessage: IMessageHistory = {
    codigo: '123',
    conteudo: 'Hello, this is a test message.',
    papel: 'USER',
    isTyping: false,
    pausedText: '',
    isStreamActive: false
}

jest.mock('react-markdown', () => props => {
    return <>{props.children}</>
})

jest.mock('remark-gfm', () => props => {
    return <>{props.children}</>
})

jest.mock('../../../components/chat-box/message/syntax-code-highlighter/SyntaxCodeHighlighter', () => ({
    __esModule: true,
    default: ({ texto }) => {
        const lines = texto.split('\n')
        const language = lines[0]?.match(/^(\w+)/)?.[1] ?? ''
        const code = lines.slice(1).join('\n')
        return (
            <div data-testid='messagem_highlighter'>
                <span>{language}</span>
                <pre>{code}</pre>
            </div>
        )
    }
}))

describe('MessageContent Component', () => {
    test('renders user message content', () => {
        render(
            <LocaleProvider>
                <MessageContent
                    message={mockMessage}
                    isSharedChat={false}
                />
            </LocaleProvider>
        )

        expect(screen.getByText('Hello, this is a test message.')).toBeInTheDocument()
    })

    test('renders assistant message content with code', async () => {
        const assistantMessage: IMessageHistory = {
            ...mockMessage,
            conteudo: '```javascript\nconsole.log("Hello World");\n```',
            papel: 'ASSISTANT'
        }

        render(
            <LocaleProvider>
                <MessageContent
                    message={assistantMessage}
                    isSharedChat={false}
                />
            </LocaleProvider>
        )

        expect(await screen.findByText('javascript')).toBeInTheDocument()
        expect(await screen.findByText(/console\.log\("Hello World"\);/)).toBeInTheDocument()
    })

    test('renders assistant message content with table', () => {
        const assistantMessage: IMessageHistory = {
            ...mockMessage,
            conteudo: '| Header1 | Header2 |\n|---------|---------|\n| Cell1   | Cell2   |',
            papel: 'ASSISTANT'
        }

        render(
            <LocaleProvider>
                <MessageContent
                    message={assistantMessage}
                    isSharedChat={false}
                />
            </LocaleProvider>
        )

        expect(screen.getAllByTestId('markdown-table')[0]).toBeInTheDocument()
    })
})
