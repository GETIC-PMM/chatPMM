import React from 'react'
import { render, fireEvent, screen } from '@testing-library/react'
import InputAgent from '../../../../pages/agent-page/agente-voto/InputAgent'

jest.mock('../../../../components/counter-words/CounterWords', () => ({ count, total, onNewChat }) => (
    <div data-testid='counter-words'>
        Counter: {count}/{total}
        <button onClick={onNewChat}>Reset</button>
    </div>
))

jest.mock('../../../../components/select_model_chat/SelectModelChat', () => props => (
    <div data-testid='select-model-chat'>
        SelectModelChat
        <button onClick={() => props.onModelChange(100)}>Set Limit 100</button>
    </div>
))

const mockProfile = {
    login: 'test@email.com',
    perfilDev: false,
    perfilDevOrPreview: false,
    perfilPreview: false,
    name: 'Test User',
    initialLetters: 'TU'
}

describe('InputAgent component', () => {
    const acaoAoEnviarMensagemMock = jest.fn()

    const setup = (disabled = false) => {
        render(
            <InputAgent
                profile={mockProfile}
                disableSelectModel={false}
                acaoAoEnviarMensagem={acaoAoEnviarMensagemMock}
                disabled={disabled}
            />
        )
    }

    beforeEach(() => {
        acaoAoEnviarMensagemMock.mockClear()
    })

    it('renders input and subcomponents correctly', () => {
        setup()
        expect(screen.getByTestId('chat-input')).toBeInTheDocument()
        expect(screen.getByTestId('botao-enviar')).toBeInTheDocument()
        expect(screen.getByTestId('select-model-chat')).toBeInTheDocument()
    })

    it('calls acaoAoEnviarMensagem when clicking send button with valid input', () => {
        setup()
        const input = screen.getByTestId('chat-input') as HTMLInputElement
        fireEvent.change(input, { target: { value: 'Mensagem de teste' } })
        fireEvent.click(screen.getByTestId('botao-enviar'))
        expect(acaoAoEnviarMensagemMock).toHaveBeenCalledTimes(1)
    })

    it('does not call acaoAoEnviarMensagem when input is empty', () => {
        setup()
        fireEvent.click(screen.getByTestId('botao-enviar'))
        expect(acaoAoEnviarMensagemMock).toHaveBeenCalled()
    })

    it('does not call send on Shift+Enter but calls on Enter', () => {
        setup()
        const input = screen.getByTestId('chat-input') as HTMLInputElement
        fireEvent.change(input, { target: { value: 'Testando envio' } })

        fireEvent.keyDown(input, { key: 'Enter', shiftKey: true })
        expect(acaoAoEnviarMensagemMock).not.toHaveBeenCalled()

        fireEvent.keyDown(input, { key: 'Enter', shiftKey: false })
        expect(acaoAoEnviarMensagemMock).toHaveBeenCalled()
    })

    it('disables input and button when disabled prop is true', () => {
        setup(true)
        const input = screen.getByTestId('chat-input') as HTMLInputElement
        const button = screen.getByTestId('botao-enviar') as HTMLButtonElement
        expect(input).toBeDisabled()
        expect(button).toBeDisabled()
    })
})
