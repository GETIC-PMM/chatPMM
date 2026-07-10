import { GabiProcessor } from '../../../../../pages/agent-page/agente-gabi-v2/processors/ProcessGabi'
import { IGabiState, IGabiActions } from '../../../../../pages/agent-page/agente-gabi-v2/types/GabiTypes'
import { EChunkResponseType } from '../../../../../shared/enums/AgentPageEnums'
import { IChunkResponse } from '../../../../../shared/interfaces/AgentPageInterfaces'
import * as GabiStreamService from '../../../../../pages/agent-page/agente-gabi-v2/services/GabiStreamService'

jest.mock('../../../../../pages/agent-page/agente-gabi-v2/services/GabiStreamService')

jest.mock('uuid', () => ({
    v4: jest.fn(() => 'mock-uuid-1234')
}))

describe('GabiProcessor', () => {
    let mockState: IGabiState
    let mockActions: IGabiActions
    let mockUpdateChatStream: jest.Mock
    let mockShouldScrollToBottom: jest.Mock
    let mockHandleAlert: jest.Mock
    let mockOnInitNewChat: jest.Mock
    let processor: GabiProcessor

    const createMockServiceImplementation = (capturedCalls: any[]) => {
        return (bufferItens: any[], setResponseMap: any, adicionarMensagens: any, extrairMetadata: any) => {
            capturedCalls.push([...bufferItens])

            const itemsCopy = [...bufferItens]

            const isContentType = (item: any) => item.type_msg === EChunkResponseType.CHAT_CONTENT
            const isReasoningType = (item: any) => item.type_msg === EChunkResponseType.CHAT_REASONING
            const isMetadataType = (item: any) => item.type_msg === EChunkResponseType.METADATA

            const contentItems = itemsCopy.filter(isContentType)
            const reasoningItems = itemsCopy.filter(isReasoningType)
            const metadataItems = itemsCopy.filter(isMetadataType)

            const groupedResponse = {
                [EChunkResponseType.CHAT_CONTENT]: contentItems,
                [EChunkResponseType.CHAT_REASONING]: reasoningItems,
                [EChunkResponseType.METADATA]: metadataItems
            }

            if (contentItems.length > 0 || reasoningItems.length > 0) {
                adicionarMensagens(groupedResponse)
            }

            if (metadataItems.length > 0) {
                extrairMetadata(groupedResponse)
            }
        }
    }

    beforeEach(() => {
        mockState = {
            messages: [],
            fileType: '',
            selectedFile: null,
            inputBoxOn: false,
            selectedAgent: {} as any,
            availableFiles: [],
            groupedFiles: {},
            filesSelected: [],
            chatId: undefined,
            chat: null,
            isModelLocked: false,
            titleAlertModal: '',
            messageAlertModal: '',
            openAlertModal: false,
            controller: null,
            responseMap: {},
            streamRunning: null,
            isDownloading: false,
            isSelectedFileDisabled: false,
            promptSistema: undefined,
            temperatureChat: 1,
            contextualizationChat: 1
        }

        mockActions = {
            setMessages: jest.fn(),
            setFileType: jest.fn(),
            setSelectedFile: jest.fn(),
            setInputBoxOn: jest.fn(),
            setSelectedAgent: jest.fn(),
            setAvailableFiles: jest.fn(),
            setGroupedFiles: jest.fn(),
            setFilesSelected: jest.fn(),
            setChatId: jest.fn(),
            setChat: jest.fn(),
            setIsModelLocked: jest.fn(),
            setTitleAlertModal: jest.fn(),
            setMessageAlertModal: jest.fn(),
            setOpenAlertModal: jest.fn(),
            setController: jest.fn(),
            setResponseMap: jest.fn(),
            setStreamRunning: jest.fn(),
            setIsDownloading: jest.fn(),
            setIsSelectedFileDisabled: jest.fn(),
            setPromptSistema: jest.fn(),
            setTemperatureChat: jest.fn(),
            setContextualizationChat: jest.fn()
        }

        mockUpdateChatStream = jest.fn()
        mockShouldScrollToBottom = jest.fn()
        mockHandleAlert = jest.fn()
        mockOnInitNewChat = jest.fn()
        ;(GabiStreamService.agruparChuncksPorTipo as jest.Mock).mockImplementation(
            (bufferItens, setResponseMap, adicionarMensagens, extrairMetadata) => {
                const itemsCopy = [...bufferItens]

                const groupedResponse = {
                    [EChunkResponseType.CHAT_CONTENT]: itemsCopy.filter(
                        (item: IChunkResponse) => item.type_msg === EChunkResponseType.CHAT_CONTENT
                    ),
                    [EChunkResponseType.CHAT_REASONING]: itemsCopy.filter(
                        (item: IChunkResponse) => item.type_msg === EChunkResponseType.CHAT_REASONING
                    ),
                    [EChunkResponseType.METADATA]: itemsCopy.filter(
                        (item: IChunkResponse) => item.type_msg === EChunkResponseType.METADATA
                    )
                }

                if (
                    groupedResponse[EChunkResponseType.CHAT_CONTENT].length > 0 ||
                    groupedResponse[EChunkResponseType.CHAT_REASONING].length > 0
                ) {
                    adicionarMensagens(groupedResponse)
                }

                if (groupedResponse[EChunkResponseType.METADATA].length > 0) {
                    extrairMetadata(groupedResponse)
                }
            }
        )

        processor = new GabiProcessor(
            mockState,
            mockActions,
            mockUpdateChatStream,
            mockShouldScrollToBottom,
            mockHandleAlert,
            mockOnInitNewChat
        )
    })

    afterEach(() => {
        jest.clearAllMocks()
    })

    describe('constructor', () => {
        it('should initialize with default callbacks when not provided', () => {
            const processorWithDefaults = new GabiProcessor(mockState, mockActions)
            expect(processorWithDefaults).toBeInstanceOf(GabiProcessor)
        })
    })

    describe('processStreamDataNew', () => {
        let capturedCalls: any[] = []

        beforeEach(() => {
            capturedCalls = []
            ;(GabiStreamService.agruparChuncksPorTipo as jest.Mock).mockImplementation(
                createMockServiceImplementation(capturedCalls)
            )
        })

        it('should handle multiple chunks in single call', () => {
            const chunk =
                'data: {"type_msg":"CHAT_CONTENT","content":"Hello"}\n\n' +
                'data: {"type_msg":"METADATA","content":"Meta"}\n\n'

            processor.processStreamDataNew(chunk)

            expect(capturedCalls).toHaveLength(2)
            expect(capturedCalls[0]).toEqual(
                expect.arrayContaining([expect.objectContaining({ type_msg: 'CHAT_CONTENT', content: 'Hello' })])
            )
            expect(capturedCalls[1]).toEqual(
                expect.arrayContaining([expect.objectContaining({ type_msg: 'METADATA', content: 'Meta' })])
            )
        })

        it('should handle empty or whitespace chunks', () => {
            const chunk = 'data: \n\n'

            processor.processStreamDataNew(chunk)

            expect(capturedCalls).toHaveLength(0)
        })
    })

    const createOrderedMockServiceImplementation = () => {
        return (bufferItens: any[], setResponseMap: any, adicionarMensagens: any, extrairMetadata: any) => {
            const isContentType = (item: any) => item.type_msg === EChunkResponseType.CHAT_CONTENT
            const isReasoningType = (item: any) => item.type_msg === EChunkResponseType.CHAT_REASONING
            const isMetadataType = (item: any) => item.type_msg === EChunkResponseType.METADATA

            const contentItems = bufferItens.filter(isContentType)
            const reasoningItems = bufferItens.filter(isReasoningType)
            const metadataItems = bufferItens.filter(isMetadataType)

            const groupedResponse: any = {}
            if (reasoningItems.length > 0) {
                groupedResponse[EChunkResponseType.CHAT_REASONING] = reasoningItems
            }
            if (metadataItems.length > 0) {
                groupedResponse[EChunkResponseType.METADATA] = metadataItems
            }
            if (contentItems.length > 0) {
                groupedResponse[EChunkResponseType.CHAT_CONTENT] = contentItems
            }

            if (contentItems.length > 0 || reasoningItems.length > 0) {
                adicionarMensagens(groupedResponse)
            }

            if (metadataItems.length > 0) {
                extrairMetadata(groupedResponse)
            }
        }
    }

    describe('adicionarMensagensChatContent', () => {
        let mockSetMessagesCallback: jest.Mock

        beforeEach(() => {
            mockSetMessagesCallback = jest.fn(callback => {
                if (typeof callback === 'function') {
                    return callback([])
                }
            })
            mockActions.setMessages = mockSetMessagesCallback
            ;(GabiStreamService.agruparChuncksPorTipo as jest.Mock).mockImplementation(
                createOrderedMockServiceImplementation()
            )
        })

        it('should handle CHAT_REASONING messages correctly', () => {
            const chunk = 'data: {"type_msg":"CHAT_REASONING","content":"Reasoning content"}\n\n'
            processor.processStreamDataNew(chunk)

            expect(GabiStreamService.agruparChuncksPorTipo).toHaveBeenCalled()
        })
    })

    describe('extrairMetadata', () => {
        beforeEach(() => {
            mockActions.setMessages = jest.fn(callback => {
                if (typeof callback === 'function') {
                    return callback([])
                }
                return []
            })
            mockActions.setChat = jest.fn(callback => {
                if (typeof callback === 'function') {
                    return callback(null)
                }
                return null
            })
        })

        it('should handle trechos_utilizados metadata', () => {
            const trechosData = [{ id: 1, content: 'Trecho 1' }]
            const metadataContent = JSON.stringify({
                trechos_utilizados: trechosData
            })

            const chunk = `data: {"type_msg":"METADATA","content":"${metadataContent.replace(/"/g, '\\"')}"}\n\n`
            processor.processStreamDataNew(chunk)

            expect(mockActions.setMessages).toHaveBeenCalled()
        })

        it('should handle report metadata', () => {
            const metadataContent = JSON.stringify({
                report_filename: 'report.pdf',
                message_with_report: 'Report generated'
            })

            const chunk = `data: {"type_msg":"METADATA","content":"${metadataContent.replace(/"/g, '\\"')}"}\n\n`
            processor.processStreamDataNew(chunk)

            expect(mockActions.setInputBoxOn).toHaveBeenCalled()
        })

        it('should call updateChatStream after processing metadata', done => {
            mockState.chat = {
                id: 'test-chat',
                titulo: 'Test Chat',
                mensagens: [],
                isLoading: false
            }

            const metadataContent = JSON.stringify({
                chat_id: 'new-chat-id',
                titulo: 'New Chat'
            })

            const chunk = `data: {"type_msg":"METADATA","content":"${metadataContent.replace(/"/g, '\\"')}"}\n\n`
            processor.processStreamDataNew(chunk)

            setTimeout(() => {
                expect(mockActions.setIsSelectedFileDisabled).toHaveBeenCalledWith(true)
                done()
            }, 10)
        })
    })

    describe('resetBuffers', () => {
        it('should reset all internal buffers', () => {
            const capturedCalls: any[] = []
            ;(GabiStreamService.agruparChuncksPorTipo as jest.Mock).mockImplementation(
                createMockServiceImplementation(capturedCalls)
            )

            processor.processStreamDataNew('data: {"type_msg":"CHAT_CONTENT","content":"test"}\n\n')

            processor.resetBuffers()

            processor.processStreamDataNew('data: {"type_msg":"CHAT_CONTENT","content":"new"}\n\n')

            expect(capturedCalls).toHaveLength(2)
            expect(capturedCalls[1]).toEqual(
                expect.arrayContaining([expect.objectContaining({ type_msg: 'CHAT_CONTENT', content: 'new' })])
            )
        })
    })

    describe('adicionarMensagensChatContent - specific line coverage', () => {
        beforeEach(() => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(GabiStreamService.agruparChuncksPorTipo as jest.Mock).mockImplementation(
                createOrderedMockServiceImplementation()
            )
        })

        it('should update existing ASSISTANT message when last message is ASSISTANT (lines 102-107)', () => {
            const existingMessages = [
                {
                    codigo: 'user-1',
                    conteudo: 'User question',
                    papel: 'USER' as const,
                    arquivos_busca: '',
                    node_name: '',
                    raciocinio: ''
                },
                {
                    codigo: 'assistant-1',
                    conteudo: 'Previous response',
                    papel: 'ASSISTANT' as const,
                    arquivos_busca: 'Agente',
                    node_name: 'old-node',
                    raciocinio: 'old reasoning'
                }
            ]

            let capturedMessages: any[] = []
            mockActions.setMessages = jest.fn(callback => {
                if (typeof callback === 'function') {
                    const result = callback(existingMessages)
                    capturedMessages = result
                    return result
                }
                return []
            })

            const chunk = 'data: {"type_msg":"CHAT_CONTENT","content":"Updated content","node_name":"new-node"}\n\n'
            processor.processStreamDataNew(chunk)

            expect(capturedMessages).toHaveLength(2)
            expect(capturedMessages[1]).toEqual(
                expect.objectContaining({
                    codigo: 'assistant-1',
                    conteudo: 'Updated content',
                    papel: 'ASSISTANT',
                    arquivos_busca: 'Agente',
                    node_name: 'new-node',
                    raciocinio: ''
                })
            )
        })
    })

    describe('extrairMetadata - specific line coverage', () => {
        beforeEach(() => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(GabiStreamService.agruparChuncksPorTipo as jest.Mock).mockImplementation(
                createOrderedMockServiceImplementation()
            )
        })

        it('should handle codigo_response metadata and update message codes (lines 152-164)', () => {
            const existingMessages = [
                {
                    codigo: 'old-prompt',
                    conteudo: 'User question',
                    papel: 'USER' as const,
                    arquivos_busca: '',
                    node_name: '',
                    raciocinio: ''
                },
                {
                    codigo: 'old-response',
                    conteudo: 'Assistant response',
                    papel: 'ASSISTANT' as const,
                    arquivos_busca: 'Agente',
                    node_name: 'test',
                    raciocinio: ''
                }
            ]

            let capturedMessages: any[] = []
            mockActions.setMessages = jest.fn(callback => {
                if (typeof callback === 'function') {
                    const result = callback(existingMessages)
                    capturedMessages = result
                    return result
                }
                return []
            })

            const metadataContent = JSON.stringify({
                codigo_response: 'new-response-code',
                codigo_prompt: 'new-prompt-code'
            })

            const chunk = `data: {"type_msg":"METADATA","content":"${metadataContent.replace(/"/g, '\\"')}"}\n\n`
            processor.processStreamDataNew(chunk)

            expect(capturedMessages).toHaveLength(2)
            expect(capturedMessages[0].codigo).toBe('new-prompt-code')
            expect(capturedMessages[1].codigo).toBe('new-response-code')
        })

        it('should handle trechos_utilizados when last message is ASSISTANT (line 197)', () => {
            const existingMessages = [
                {
                    codigo: 'assistant-1',
                    conteudo: 'Assistant response',
                    papel: 'ASSISTANT' as const,
                    arquivos_busca: 'Agente',
                    node_name: 'test',
                    raciocinio: '',
                    trechos: []
                }
            ]

            let capturedMessages: any[] = []
            mockActions.setMessages = jest.fn(callback => {
                if (typeof callback === 'function') {
                    const result = callback(existingMessages)
                    capturedMessages = result
                    return result
                }
                return []
            })

            const trechosData = [
                { id: 1, content: 'Trecho 1' },
                { id: 2, content: 'Trecho 2' }
            ]
            const metadataContent = JSON.stringify({
                trechos_utilizados: trechosData
            })

            const chunk = `data: {"type_msg":"METADATA","content":"${metadataContent.replace(/"/g, '\\"')}"}\n\n`
            processor.processStreamDataNew(chunk)

            expect(capturedMessages).toHaveLength(1)
            expect(capturedMessages[0].trechos).toEqual(trechosData)
        })
    })
})
