import React from 'react'
import { render, screen, fireEvent, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import EditMessage from '../../../../components/chat-box/message/edit-message/EditMessage'

const renderEditMessage = (initialContent = 'Initial content') => {
    const onSave = jest.fn()
    const onCancel = jest.fn()
    render(
        <EditMessage
            initialContent={initialContent}
            onSave={onSave}
            onCancel={onCancel}
        />
    )
    const textarea = screen.getByPlaceholderText('Edite sua pergunta...')
    const cancelButton = screen.getByRole('button', { name: /cancelar/i })
    const sendButton = screen.getByRole('button', { name: /enviar/i })
    return { textarea, cancelButton, sendButton, onSave, onCancel }
}

describe('EditMessage', () => {
    beforeEach(() => {
        jest.useFakeTimers()
    })

    afterEach(() => {
        jest.runOnlyPendingTimers()
        jest.useRealTimers()
    })

    it('renders initial content and disables submit until interaction', () => {
        const { textarea, sendButton } = renderEditMessage()
        expect(textarea).toHaveValue('Initial content')
        expect(sendButton).toBeDisabled()
    })

    it('enables submit after typing and calls onCancel before onSave when saving', async () => {
        const { textarea, sendButton, onSave, onCancel } = renderEditMessage()
        userEvent.clear(textarea)
        userEvent.type(textarea, ' Updated value ')
        expect(sendButton).toBeEnabled()

        userEvent.click(sendButton)
        expect(onCancel).toHaveBeenCalledTimes(1)
        expect(onSave).not.toHaveBeenCalled()

        await act(async () => {
            jest.advanceTimersByTime(10)
        })
        expect(onSave).toHaveBeenCalledWith('Updated value')
        expect(onSave.mock.invocationCallOrder[0]).toBeGreaterThan(onCancel.mock.invocationCallOrder[0])
    })

    it('saves via Ctrl+Enter and trims content', async () => {
        const { textarea, onSave, onCancel } = renderEditMessage()
        userEvent.type(textarea, ' extra ')
        fireEvent.keyDown(textarea, { key: 'Enter', ctrlKey: true })
        expect(onCancel).toHaveBeenCalledTimes(1)
        await act(async () => {
            jest.advanceTimersByTime(10)
        })
        expect(onSave).toHaveBeenCalledWith('Initial content extra')
    })

    it('cancels editing when Escape is pressed', () => {
        const { textarea, onCancel } = renderEditMessage()
        fireEvent.keyDown(textarea, { key: 'Escape' })
        expect(onCancel).toHaveBeenCalledTimes(1)
    })
})
