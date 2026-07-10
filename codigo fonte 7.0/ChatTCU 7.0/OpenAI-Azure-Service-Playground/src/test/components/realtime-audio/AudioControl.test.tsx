import { render, fireEvent, waitFor } from '@testing-library/react'
import AudioControl from '../../../components/realtime-audio/AudioControl'
import AudioManager from '../../../infrastructure/realtime-audio/AudioManager'
import { LocaleProvider } from 'src/context/LocaleContext'

jest.mock('../../../infrastructure/realtime-audio/AudioManager')

describe('AudioControl Component', () => {
    let mockAudioManagerInstance: jest.Mocked<AudioManager>

    beforeEach(() => {
        Object.defineProperty(navigator, 'mediaDevices', {
            value: {
                ...navigator.mediaDevices,
                getUserMedia: jest.fn().mockResolvedValue({
                    getTracks: jest.fn().mockReturnValue([
                        {
                            stop: jest.fn()
                        }
                    ])
                })
            },
            configurable: true
        })

        mockAudioManagerInstance = {
            start: jest.fn().mockResolvedValue(undefined),
            setStream: jest.fn(),
            setIsToSend: jest.fn(),
            sendStopSessionConversationChat: jest.fn().mockResolvedValue(undefined),
            stop: jest.fn(),
            appendToBuffer: jest.fn(),
            convertFloat32ToInt16: jest.fn(),
            sendAudioData: jest.fn(),
            sendCancelResponseIncoming: jest.fn(),
            setStreamStoped: jest.fn()
        } as unknown as jest.Mocked<AudioManager>
        ;(AudioManager as jest.MockedClass<typeof AudioManager>).mockImplementation(() => mockAudioManagerInstance)
    })

    afterEach(() => {
        jest.clearAllMocks()
    })

    it('deve iniciar o audio quando handleToggleAudio é chamado e o áudio tá desligado', async () => {
        const { getByTestId } = render(
            <LocaleProvider>
                <AudioControl />
            </LocaleProvider>
        )
        const button = getByTestId('button-realtime-audio')

        mockAudioManagerInstance.start.mockResolvedValue(undefined)
        mockAudioManagerInstance.setStream.mockImplementation(() => {})
        mockAudioManagerInstance.setIsToSend.mockImplementation(() => {})

        fireEvent.click(button)

        await waitFor(
            () => {
                expect(mockAudioManagerInstance.start).toHaveBeenCalled()
                expect(mockAudioManagerInstance.setStream).toHaveBeenCalled()
                expect(mockAudioManagerInstance.setIsToSend).toHaveBeenCalledWith(true)
            },
            { timeout: 10000 }
        )
    }, 20000)

    it('deve parar o audio handleToggleAudio é chamado e o audio tá ligado', async () => {
        const { getByTestId } = render(
            <LocaleProvider>
                <AudioControl />
            </LocaleProvider>
        )
        const button = getByTestId('button-realtime-audio')

        mockAudioManagerInstance.start.mockResolvedValue(undefined)
        mockAudioManagerInstance.setStream.mockImplementation(() => {})
        mockAudioManagerInstance.setIsToSend.mockImplementation(() => {})
        mockAudioManagerInstance.sendStopSessionConversationChat.mockResolvedValue(undefined)

        fireEvent.click(button)

        await waitFor(
            () => {
                expect(mockAudioManagerInstance.start).toHaveBeenCalled()
            },
            { timeout: 10000 }
        )

        fireEvent.click(button)

        await waitFor(
            () => {
                expect(mockAudioManagerInstance.sendStopSessionConversationChat).toHaveBeenCalled()
            },
            { timeout: 10000 }
        )
    }, 20000)

    it('deve manipular o erro quando há falha', async () => {
        const { getByTestId } = render(
            <LocaleProvider>
                <AudioControl />
            </LocaleProvider>
        )
        const button = getByTestId('button-realtime-audio')

        const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

        mockAudioManagerInstance.start.mockRejectedValue(new Error('Failed to start audio'))

        fireEvent.click(button)

        await waitFor(
            () => {
                expect(consoleErrorSpy).toHaveBeenCalledWith('Falha ao iniciar o áudio: ', expect.any(Error))
            },
            { timeout: 10000 }
        )

        consoleErrorSpy.mockRestore()
    }, 15000)
})
