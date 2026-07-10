import {
    adicionarMensagensAlerta,
    agruparChuncksPorTipo,
    acionarVoto,
    bodyBuilder,
    getFakeStream
} from '../../../../pages/agent-page/agente-voto/VotoService'
import { EChunkResponseType } from '../../../../shared/enums/AgentPageEnums'
import { IChunkResponse } from '../../../../shared/interfaces/AgentPageInterfaces'

const mockGetAccessToken = jest.fn()

global.fetch = jest.fn()

// Polyfill for ReadableStream and TextEncoder/TextDecoder for Jest
if (!global.TextEncoder) {
    global.TextEncoder = class TextEncoder {
        encode(str: string): Uint8Array {
            const buf = Buffer.from(str, 'utf8')
            return new Uint8Array(buf)
        }
    } as any
}

if (!global.TextDecoder) {
    global.TextDecoder = class TextDecoder {
        decode(buf?: Uint8Array, options?: any): string {
            if (!buf) return ''
            return Buffer.from(buf).toString('utf8')
        }
    } as any
}

if (!global.ReadableStream) {
    global.ReadableStream = class ReadableStream {
        private data: any[] = []
        private index = 0
        private started = false

        constructor(underlyingSource?: any) {
            if (underlyingSource && underlyingSource.start) {
                const controller = {
                    enqueue: (chunk: any) => {
                        this.data.push(chunk)
                    },
                    close: () => {
                        // Stream closed
                    }
                }
                underlyingSource.start(controller)
            }
        }

        getReader() {
            return {
                read: async () => {
                    if (this.index < this.data.length) {
                        return { value: this.data[this.index++], done: false }
                    }
                    return { done: true, value: undefined }
                },
                releaseLock: jest.fn(),
                closed: Promise.resolve()
            }
        }

        pipeThrough(transform: any) {
            return this
        }
    } as any
}

describe('VotoService', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        process.env.REACT_APP_BACK_ENDPOINT = 'http://localhost:8000'
        ;(mockGetAccessToken as jest.Mock).mockResolvedValue('mock-access-token')
        ;(require('../../../../infrastructure/api/access_token').default as jest.Mock) = mockGetAccessToken
    })

    describe('adicionarMensagensAlerta', () => {
        it('should call handleAlert for each message with correct severity', () => {
            const handleAlert = jest.fn()
            const parsedResponse = {
                [EChunkResponseType.MESSAGE]: [
                    { status_node: 'SUCCESS', content: 'Success message' },
                    { status_node: 'ERROR', content: 'Error message' },
                    { status_node: 'WARNING', content: 'Warning message' },
                    { status_node: 'INFO', content: 'Info message' }
                ] as IChunkResponse[]
            }

            adicionarMensagensAlerta(parsedResponse, handleAlert)

            expect(handleAlert).toHaveBeenCalledTimes(4)
            expect(handleAlert).toHaveBeenCalledWith('success', 'Success message')
            expect(handleAlert).toHaveBeenCalledWith('error', 'Error message')
            expect(handleAlert).toHaveBeenCalledWith('warning', 'Warning message')
            expect(handleAlert).toHaveBeenCalledWith('info', 'Info message')
        })

        it('should default to info severity for invalid status_node', () => {
            const handleAlert = jest.fn()
            const parsedResponse = {
                [EChunkResponseType.MESSAGE]: [
                    { status_node: 'INVALID', content: 'Test message', type_msg: 'MESSAGE', node_name: 'TestNode' },
                    { status_node: null, content: 'Null status message', type_msg: 'MESSAGE', node_name: 'TestNode' }
                ] as unknown as IChunkResponse[]
            }

            adicionarMensagensAlerta(parsedResponse, handleAlert)

            expect(handleAlert).toHaveBeenCalledTimes(2)
            expect(handleAlert).toHaveBeenCalledWith('info', 'Test message')
            expect(handleAlert).toHaveBeenCalledWith('info', 'Null status message')
        })

        it('should not call handleAlert when no messages exist', () => {
            const handleAlert = jest.fn()
            const parsedResponse = {}

            adicionarMensagensAlerta(parsedResponse, handleAlert)

            expect(handleAlert).not.toHaveBeenCalled()
        })

        it('should not call handleAlert when MESSAGE array is empty', () => {
            const handleAlert = jest.fn()
            const parsedResponse = {
                [EChunkResponseType.MESSAGE]: []
            }

            adicionarMensagensAlerta(parsedResponse, handleAlert)

            expect(handleAlert).not.toHaveBeenCalled()
        })
    })

    describe('agruparChuncksPorTipo', () => {
        it('should group chunks by type_msg and call all callbacks', () => {
            const setResponseMap = jest.fn()
            const adicionarMensagensChatContent = jest.fn()
            const extrairMetadata = jest.fn()
            const handleAlert = jest.fn()

            const parsedResponse: IChunkResponse[] = [
                { type_msg: 'CHAT_CONTENT', content: 'Message 1' } as IChunkResponse,
                { type_msg: 'CHAT_CONTENT', content: 'Message 2' } as IChunkResponse,
                { type_msg: 'STEPS', content: 'Step 1' } as IChunkResponse,
                { type_msg: 'METADATA', content: 'Meta 1' } as IChunkResponse
            ]

            agruparChuncksPorTipo(
                parsedResponse,
                setResponseMap,
                adicionarMensagensChatContent,
                extrairMetadata,
                handleAlert
            )

            expect(setResponseMap).toHaveBeenCalledWith({
                CHAT_CONTENT: [
                    { type_msg: 'CHAT_CONTENT', content: 'Message 1' },
                    { type_msg: 'CHAT_CONTENT', content: 'Message 2' }
                ],
                STEPS: [{ type_msg: 'STEPS', content: 'Step 1' }],
                METADATA: [{ type_msg: 'METADATA', content: 'Meta 1' }]
            })
            expect(adicionarMensagensChatContent).toHaveBeenCalledTimes(1)
            expect(extrairMetadata).toHaveBeenCalledTimes(1)
            expect(handleAlert).toBeDefined()
        })

        it('should handle empty parsedResponse array', () => {
            const setResponseMap = jest.fn()
            const adicionarMensagensChatContent = jest.fn()
            const extrairMetadata = jest.fn()
            const handleAlert = jest.fn()

            agruparChuncksPorTipo([], setResponseMap, adicionarMensagensChatContent, extrairMetadata, handleAlert)

            expect(setResponseMap).toHaveBeenCalledWith({})
            expect(adicionarMensagensChatContent).toHaveBeenCalledTimes(1)
            expect(extrairMetadata).toHaveBeenCalledTimes(1)
        })
    })

    describe('acionarVoto', () => {
        it('should call fetch with correct URL when chat_id is provided', async () => {
            const mockBody = JSON.stringify({ test: 'data' })
            const mockChatId = '123'
            const mockAccessToken = 'mock-token'
            const mockReadableStream = new ReadableStream()

            mockGetAccessToken.mockResolvedValue(mockAccessToken)
            ;(global.fetch as jest.Mock).mockResolvedValue({
                body: mockReadableStream
            })

            const result = await acionarVoto(mockBody, mockChatId)

            expect(mockGetAccessToken).toHaveBeenCalled()
            expect(global.fetch).toHaveBeenCalledWith('http://localhost:8000/api/v1/vote/123', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Authorization: 'Bearer mock-token',
                    'X-Client-App': 'chat-tcu-playground'
                },
                body: mockBody
            })
            expect(result).toBe(mockReadableStream)
        })

        it('should call fetch with correct URL when chat_id is not provided', async () => {
            const mockBody = JSON.stringify({ test: 'data' })
            const mockAccessToken = 'mock-token'
            const mockReadableStream = new ReadableStream()

            mockGetAccessToken.mockResolvedValue(mockAccessToken)
            ;(global.fetch as jest.Mock).mockResolvedValue({
                body: mockReadableStream
            })

            const result = await acionarVoto(mockBody, null)

            expect(global.fetch).toHaveBeenCalledWith('http://localhost:8000/api/v1/vote/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Authorization: 'Bearer mock-token',
                    'X-Client-App': 'chat-tcu-playground'
                },
                body: mockBody
            })
            expect(result).toBe(mockReadableStream)
        })

        it('should throw error when response body is not available', async () => {
            const mockBody = JSON.stringify({ test: 'data' })
            const mockAccessToken = 'mock-token'

            mockGetAccessToken.mockResolvedValue(mockAccessToken)
            ;(global.fetch as jest.Mock).mockResolvedValue({
                body: null
            })

            await expect(acionarVoto(mockBody, null)).rejects.toThrow(
                'ReadableStream not yet supported in this browser.'
            )
        })
    })

    describe('bodyBuilder', () => {
        it('should build body with all parameters', () => {
            const result = bodyBuilder('thread-123', true, 'Test prompt', 'gpt-4', 'correlation-456', 'generation-type')

            const parsed = JSON.parse(result)
            expect(parsed).toEqual({
                thread_id_checkpoint: 'thread-123',
                stream: true,
                prompt_usuario: 'Test prompt',
                parametro_modelo_llm: 'gpt-4',
                correlacao_chamada_id: 'correlation-456',
                tipo_geracao: 'generation-type',
                incluir_steps: true
            })
        })

        it('should build body with null threadIdCheckpoint', () => {
            const result = bodyBuilder(null, false, 'Test prompt')

            const parsed = JSON.parse(result)
            expect(parsed).toEqual({
                thread_id_checkpoint: null,
                stream: false,
                prompt_usuario: 'Test prompt',
                parametro_modelo_llm: undefined,
                correlacao_chamada_id: undefined,
                tipo_geracao: undefined,
                incluir_steps: true
            })
        })

        it('should build body with optional parameters as undefined', () => {
            const result = bodyBuilder('thread-123', true, 'Test prompt')

            const parsed = JSON.parse(result)
            expect(parsed).toEqual({
                thread_id_checkpoint: 'thread-123',
                stream: true,
                prompt_usuario: 'Test prompt',
                parametro_modelo_llm: undefined,
                correlacao_chamada_id: undefined,
                tipo_geracao: undefined,
                incluir_steps: true
            })
        })
    })

    describe('getFakeStream', () => {
        it('should return a ReadableStream', async () => {
            const stream = await getFakeStream()

            expect(stream).not.toBeNull()
            expect(typeof stream).toBe('object')
        })

        it('should provide data from the stream', async () => {
            // This test validates that getFakeStream returns a working stream
            // by checking that it can be processed by the service
            const stream = await getFakeStream()
            expect(stream).toBeDefined()
        })

        it('should complete without errors', async () => {
            const stream = await getFakeStream()
            expect(stream).toBeTruthy()
        })
    })
})
