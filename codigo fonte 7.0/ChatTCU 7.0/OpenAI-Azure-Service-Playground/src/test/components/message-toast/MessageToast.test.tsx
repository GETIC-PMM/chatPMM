import { render, screen, fireEvent, waitFor, act } from '@testing-library/react'
import MessageToast from '../../../components/message-toast/MessageToast'
import '@testing-library/jest-dom/extend-expect'

describe('MessageToast Component', () => {
    beforeEach(() => {
        jest.clearAllMocks()

        jest.useRealTimers()
    })

    afterEach(() => {
        jest.runOnlyPendingTimers()
        jest.useRealTimers()
    })

    it('should render the message toast with the provided message', () => {
        render(
            <MessageToast
                show={true}
                msg='Download successful!'
                datatestid='message-toast'
                severity='info'
            />
        )

        expect(screen.getByText('Download successful!')).toBeInTheDocument()
    })

    it('should hide the message toast automatically after the specified duration', async () => {
        jest.useFakeTimers()

        render(
            <MessageToast
                show={true}
                msg='Operation completed'
                duration={2}
                datatestid='message-toast'
                severity='info'
            />
        )

        expect(screen.getByTestId('message-toast')).toBeInTheDocument()

        act(() => {
            jest.advanceTimersByTime(2000)
        })

        await waitFor(() => {
            act(() => {
                jest.advanceTimersByTime(100)
            })
            expect(screen.queryByTestId('message-toast')).not.toBeInTheDocument()
        })
    })

    it('should call onClose callback when close button is clicked', () => {
        jest.useFakeTimers()
        const onCloseMock = jest.fn()

        render(
            <MessageToast
                show={true}
                msg='Download completed'
                onClose={onCloseMock}
                datatestid='message-toast'
                severity='info'
            />
        )

        const closeButton = screen.getByTestId('close-button-toast')
        fireEvent.click(closeButton)

        act(() => {
            jest.advanceTimersByTime(100)
        })

        expect(onCloseMock).toHaveBeenCalledTimes(1)
    })

    it('should not render the toast when show is false', () => {
        render(
            <MessageToast
                show={false}
                msg='This should not appear'
                datatestid='message-toast'
                severity='info'
            />
        )

        expect(screen.queryByTestId('message-toast')).not.toBeInTheDocument()
    })

    it('should display the title when provided', () => {
        render(
            <MessageToast
                severity='info'
                show={true}
                msg='Something happened'
                title='Notification'
            />
        )

        expect(screen.getByText(/Notification/i)).toBeInTheDocument()
    })

    it('should display the message when provided', () => {
        render(
            <MessageToast
                severity='info'
                show={true}
                msg='Something happened'
            />
        )

        expect(screen.getByText(/Something happened/i)).toBeInTheDocument()
    })

    it('should update visibility when show prop changes', async () => {
        jest.useFakeTimers()
        const { rerender } = render(
            <MessageToast
                show={true}
                msg='Test message'
                datatestid='message-toast'
                severity='info'
            />
        )

        expect(screen.getByTestId('message-toast')).toBeInTheDocument()

        rerender(
            <MessageToast
                show={false}
                msg='Test message'
                datatestid='message-toast'
                severity='info'
            />
        )

        await waitFor(() => {
            act(() => {
                jest.advanceTimersByTime(100)
            })
            expect(screen.queryByTestId('message-toast')).not.toBeInTheDocument()
        })
    })
})
