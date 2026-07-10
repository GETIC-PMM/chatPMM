import React from 'react'
import { LocaleProvider } from 'src/context/LocaleContext'

import { render, screen, fireEvent } from '@testing-library/react'

import '@testing-library/jest-dom/extend-expect'
import CounterWords from '../../../components/counter-words/CounterWords'

jest.mock('@mui/material', () => ({
    Tooltip: ({ children }: { children: React.ReactNode }) => children
}))

describe('CounterWords Component', () => {
    const mockNewChatButton = document.createElement('button')

    beforeEach(() => {
        mockNewChatButton.setAttribute('data-testid', 'new-chat')
        document.body.appendChild(mockNewChatButton)
        render(<LocaleProvider>{undefined}</LocaleProvider>)
    })

    afterEach(() => {
        if (document.body.contains(mockNewChatButton)) {
            document.body.removeChild(mockNewChatButton)
        }
        jest.clearAllMocks()
    })

    test('renderiza o contador quando count é menor que total', () => {
        render(
            <CounterWords
                count={5}
                total={10}
            />
        )

        const contador = screen.getByTestId('contador-input')
        const value = screen.getByText('5 / 10')

        expect(contador).toBeInTheDocument()
        expect(value).toBeInTheDocument()
        expect(contador).toHaveClass('chat-box__contador')
    })

    // test('renderiza mensagem de limite para modelos não-Claude quando count atinge 60000', () => {
    //     render(
    //         <CounterWords
    //             count={60000}
    //             total={60000}
    //             modelName='GPT-4o'
    //         />
    //     )

    //     const contador = screen.getByTestId('contador-input-max')
    //     const message = screen.getByText(
    //         /Limite de processamento atingido. Para continuar, troque a versão da IA por uma com mais limite disponível/i
    //     )
    //     const link = screen.getByRole('button', { name: /Crie um novo chat/i })

    //     expect(contador).toBeInTheDocument()
    //     expect(message).toBeInTheDocument()
    //     expect(link).toBeInTheDocument()
    //     expect(contador).toHaveClass('chat-box__contador', 'chat-blocked')
    // })

    test('renderiza mensagem de limite para modelos não-Claude quando count atinge 60000', () => {
        render(
            <CounterWords
                count={60000}
                total={60000}
                modelName='GPT-4o'
            />
        )

        const contador = screen.getByTestId('contador-input-max')
        const message = screen.getByText(/Limite de processamento atingido/i)
        const link = screen.getByRole('button', { name: /crie um novo chat/i })

        expect(contador).toBeInTheDocument()
        expect(message).toBeInTheDocument()
        expect(link).toBeInTheDocument()
        expect(contador).toHaveClass('chat-box__contador', 'chat-blocked')
    })

    test('renderiza mensagem de limite final quando usando Claude', () => {
        render(
            <CounterWords
                count={95000}
                total={95000}
                modelName='Claude 3.5 Sonnet'
            />
        )

        const contador = screen.getByTestId('contador-input-max')
        const message = screen.getByText(/Esse chat atingiu o limite de processamento/i)
        const link = screen.getByRole('button', { name: /Crie um novo chat/i })

        expect(contador).toBeInTheDocument()
        expect(message).toBeInTheDocument()
        expect(link).toBeInTheDocument()
        expect(contador).toHaveClass('chat-box__contador', 'chat-blocked')
    })

    test('executa handleClick ao clicar no link de novo chat', () => {
        const mockClick = jest.fn()
        mockNewChatButton.onclick = mockClick

        render(
            <CounterWords
                count={60000}
                total={60000}
                modelName='GPT-4o'
            />
        )

        const link = screen.getByRole('button', { name: /Crie um novo chat/i })
        fireEvent.click(link)

        expect(mockClick).toHaveBeenCalled()
    })

    test('não executa handleClick para outras teclas', () => {
        const mockClick = jest.fn()
        mockNewChatButton.onclick = mockClick

        render(
            <CounterWords
                count={60000}
                total={60000}
            />
        )

        const link = screen.getByRole('button', { name: /Crie um novo chat/i })
        fireEvent.keyDown(link, { key: 'Tab' })

        expect(mockClick).not.toHaveBeenCalled()
    })

    test('não executa handleClick quando newChatButton não existe', () => {
        if (document.body.contains(mockNewChatButton)) {
            document.body.removeChild(mockNewChatButton)
        }

        render(
            <CounterWords
                count={60000}
                total={60000}
            />
        )

        const link = screen.getByRole('button', { name: /Crie um novo chat/i })
        fireEvent.click(link)
    })

    test('previne eventos padrão no handleClick', () => {
        render(
            <CounterWords
                count={60000}
                total={60000}
            />
        )

        const link = screen.getByRole('button', { name: /Crie um novo chat/i })
        const mockMouseEvent = new MouseEvent('click', {
            bubbles: true,
            cancelable: true
        })

        mockMouseEvent.preventDefault = jest.fn()
        mockMouseEvent.stopPropagation = jest.fn()

        link.dispatchEvent(mockMouseEvent)

        expect(mockMouseEvent.preventDefault).toHaveBeenCalledTimes(1)
        expect(mockMouseEvent.stopPropagation).toHaveBeenCalledTimes(1)
    })
})
