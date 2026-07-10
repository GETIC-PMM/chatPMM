import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import MessageToastDownload from '../../../components/message-toast/MessageToastDownload'
import '@testing-library/jest-dom'

describe('MessageToastDownload Component', () => {
    it('should render the component when show is true', () => {
        const message = 'Downloading file...'
        render(
            <MessageToastDownload
                show={true}
                message={message}
            />
        )

        const messageElement = screen.getByText(message)
        expect(messageElement).toBeInTheDocument()
    })

    it('should not render the component when show is false', () => {
        const message = 'Downloading file...'
        render(
            <MessageToastDownload
                show={false}
                message={message}
            />
        )

        const messageElement = screen.queryByText(message)
        expect(messageElement).not.toBeInTheDocument()
    })

    it('should render with the correct data-testid attribute', () => {
        const message = 'Downloading file...'
        const testId = 'download-toast-test-id'

        render(
            <MessageToastDownload
                show={true}
                message={message}
                datatestid={testId}
            />
        )

        const snackbarElement = screen.getByTestId(testId)
        expect(snackbarElement).toBeInTheDocument()
    })

    it('should show a CircularProgress indicator while downloading', () => {
        const message = 'Downloading file...'

        render(
            <MessageToastDownload
                show={true}
                message={message}
            />
        )

        const lottieAnimation = screen.getByTestId('lottie-animation')
        expect(lottieAnimation).toBeInTheDocument()
    })
})
