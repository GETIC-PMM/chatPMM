import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import MessageToastError from '../../../components/message-toast/MessageToastError'

describe('MessageToastError Component', () => {
    it('should render with the correct severity', () => {
        const messages = [{ erro: 'Test Error' }]
        render(
            <MessageToastError
                show={true}
                initialMsg={messages}
                severity='error'
                onClose={function (): void {
                    throw new Error('Function not implemented.')
                }}
            />
        )

        const alert = screen.getByRole('alert')
        expect(alert).toHaveClass('mensagem__erro')
    })

    it('should display the error message when provided', () => {
        const messages = [{ erro: 'Error 1' }, { erro: 'Error 2' }]
        render(
            <MessageToastError
                show={true}
                initialMsg={messages}
                onClose={function (): void {
                    throw new Error('Function not implemented.')
                }}
            />
        )

        expect(screen.getByText(/Error 1/)).toBeInTheDocument()
        expect(screen.getByText(/Error 2/)).toBeInTheDocument()
    })

    // it('should trigger onClose when close button is clicked', async () => {
    //     const onCloseMock = jest.fn()
    //     const messages = [{ erro: 'Test Error' }]
    //     render(
    //         <MessageToastError
    //             show={true}
    //             initialMsg={messages}
    //             onClose={onCloseMock}
    //         />
    //     )
    //     fireEvent.click(screen.getByTestId('CloseIcon'))
    //
    //     // Aguardar o setTimeout de 100ms do componente
    //     await waitFor(
    //         () => {
    //             expect(onCloseMock).toHaveBeenCalledTimes(1)
    //         },
    //         { timeout: 200 }
    //     )
    // })

    it('should display each error message on a new line', () => {
        const messages = [{ erro: 'First Error' }, { erro: 'Second Error' }]
        render(
            <MessageToastError
                show={true}
                initialMsg={messages}
                onClose={function (): void {
                    throw new Error('Function not implemented.')
                }}
            />
        )

        const errorMessagesContainer = screen.getByText(/First Error.*Second Error/)
        expect(errorMessagesContainer).toBeInTheDocument()
        expect(errorMessagesContainer).toHaveTextContent('First Error')
        expect(errorMessagesContainer).toHaveTextContent('Second Error')

        const brTags = errorMessagesContainer.querySelectorAll('br')
        expect(brTags.length).toBeGreaterThanOrEqual(1)
    })
})
