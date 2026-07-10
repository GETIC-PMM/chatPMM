import { QueryClient } from '@tanstack/react-query'
import { GabiService } from '../../../../../../src/pages/agent-page/agente-gabi-v2/services/GabiService'
import { createFetchRequest } from '../../../../../../src/infrastructure/api/fetch'
import { bodyContructor } from '../../../../../../src/pages/agent-page/agente-gabi-v2/utils/GabiUtils'
import { v4 as uuidv4 } from 'uuid'
import { ModelChat } from '../../../../../../src/shared/interfaces/ModelChat'
import { IAudioVideoFile, IMessage } from '../../../../../../src/pages/agent-page/agente-gabi-v2/types/GabiTypes'
import { ReadableStream } from 'node:stream/web'

jest.mock('../../../../../../src/infrastructure/api/fetch')
jest.mock('../../../../../../src/pages/agent-page/agente-gabi-v2/utils/GabiUtils')
jest.mock('uuid')

const mockCreateFetchRequest = createFetchRequest as jest.Mock
const mockBodyContructor = bodyContructor as jest.Mock
const mockUuidv4 = uuidv4 as jest.Mock

describe('GabiService', () => {
    let gabiService: GabiService
    let mockQueryClient: QueryClient

    beforeEach(() => {
        jest.clearAllMocks()
        mockQueryClient = {
            getQueryData: jest.fn()
        } as any
        gabiService = new GabiService(mockQueryClient)
    })

    describe('constructor', () => {
        it('should initialize with QueryClient', () => {
            expect(gabiService['queryClient']).toBe(mockQueryClient)
        })
    })

    describe('acionaGabi', () => {
        const mockBody = { test: 'data' }
        const mockReadableStream = new ReadableStream()

        beforeEach(() => {
            mockCreateFetchRequest.mockResolvedValue({
                body: mockReadableStream
            })
        })

        it('should call API without chat_id', async () => {
            const result = await gabiService.acionaGabi(mockBody)

            expect(mockCreateFetchRequest).toHaveBeenCalledWith(
                mockBody,
                '/api/v2/agentes/GABI',
                expect.any(AbortSignal)
            )
            expect(result).toBe(mockReadableStream)
        })

        it('should call API with chat_id', async () => {
            const chatId = 'test-chat-id'
            const result = await gabiService.acionaGabi(mockBody, chatId)

            expect(mockCreateFetchRequest).toHaveBeenCalledWith(
                mockBody,
                `/api/v2/agentes/GABI/${chatId}/${chatId}`,
                expect.any(AbortSignal)
            )

            expect(result).toBe(mockReadableStream)
        })

        it('should use provided AbortController', async () => {
            const controller = new AbortController()
            await gabiService.acionaGabi(mockBody, undefined, controller)

            expect(mockCreateFetchRequest).toHaveBeenCalledWith(mockBody, '/api/v2/agentes/GABI', controller.signal)
        })

        it('should throw error when response has no body', async () => {
            mockCreateFetchRequest.mockResolvedValue({ body: null })

            await expect(gabiService.acionaGabi(mockBody)).rejects.toThrow(
                'ReadableStream not yet supported in this browser.'
            )
        })
    })

    describe('getSelectedModel', () => {
        it('should return selected model', async () => {
            const mockModels: ModelChat[] = [
                {
                    name: 'GPT-4',
                    description: 'Test model',
                    icon: 'icon',
                    is_beta: false,
                    max_words: 60000,
                    inputs: {
                        audio: true,
                        image: true,
                        text: true,
                        video: false
                    },
                    outputs: {
                        audio: false,
                        image: false,
                        text: true,
                        video: false
                    }
                } as ModelChat
            ]

            mockQueryClient.getQueryData = jest.fn().mockReturnValue(mockModels)

            const result = await gabiService.getSelectedModel()

            expect(mockQueryClient.getQueryData).toHaveBeenCalledWith(['modelChats'])
            expect(result).toEqual(mockModels[1])
        })

        it('should return undefined when no model is selected', async () => {
            const mockModels: ModelChat[] = [
                {
                    name: 'GPT-4',
                    description: 'Test model',
                    icon: 'icon',
                    is_beta: false,
                    max_words: 60000,
                    inputs: {
                        audio: true,
                        image: true,
                        text: true,
                        video: false
                    },
                    outputs: {
                        audio: false,
                        image: false,
                        text: true,
                        video: false
                    }
                } as ModelChat,
                {
                    name: 'Claude Sonnet 4',
                    selected: false,
                    icon: 'icon-claude',
                    inputs: { image: false }
                } as ModelChat
            ]

            mockQueryClient.getQueryData = jest.fn().mockReturnValue(mockModels)

            const result = await gabiService.getSelectedModel()

            expect(result).toBeUndefined()
        })

        it('should return undefined when no models exist', async () => {
            mockQueryClient.getQueryData = jest.fn().mockReturnValue(undefined)

            const result = await gabiService.getSelectedModel()

            expect(result).toBeUndefined()
        })
    })

    describe('getSelectedModelFromActiveChat', () => {
        it('should return model from last message', () => {
            const activeChat = {
                mensagens: [{ parametro_modelo_llm: 'model1' }, { parametro_modelo_llm: 'model2' }]
            }

            const result = gabiService.getSelectedModelFromActiveChat(activeChat)

            expect(result).toBe('model2')
        })

        it('should return undefined when no messages', () => {
            const activeChat = { mensagens: [] }

            const result = gabiService.getSelectedModelFromActiveChat(activeChat)

            expect(result).toBeUndefined()
        })

        it('should return undefined when activeChat is null', () => {
            const result = gabiService.getSelectedModelFromActiveChat(null)

            expect(result).toBeUndefined()
        })
    })

    describe('handleFileSelect', () => {
        const mockSetSelectedFile = jest.fn()
        const mockAvailableFiles: IAudioVideoFile[] = [
            { id: 'file1', name: 'File 1' } as IAudioVideoFile,
            { id: 'file2', name: 'File 2' } as IAudioVideoFile
        ]

        beforeEach(() => {
            jest.clearAllMocks()
            jest.spyOn(console, 'log').mockImplementation(() => {})
        })

        it('should select file when fileId is provided', () => {
            const event = { target: { value: 'file1' } }

            gabiService.handleFileSelect(event, mockAvailableFiles, mockSetSelectedFile)

            expect(mockSetSelectedFile).toHaveBeenCalledWith(mockAvailableFiles[0])
        })

        it('should not select file when fileId is empty', () => {
            const event = { target: { value: '' } }

            gabiService.handleFileSelect(event, mockAvailableFiles, mockSetSelectedFile)

            expect(mockSetSelectedFile).not.toHaveBeenCalled()
        })

        it('should not select file when file is not found', () => {
            const event = { target: { value: 'nonexistent' } }

            gabiService.handleFileSelect(event, mockAvailableFiles, mockSetSelectedFile)

            expect(mockSetSelectedFile).not.toHaveBeenCalled()
        })
    })

    describe('handleFileTypeSelect', () => {
        const mockSetFileType = jest.fn()
        const mockHandleRequestAndStreamData = jest.fn()
        const mockSelectedFile: IAudioVideoFile = { id: 'file1', name: 'File 1' } as IAudioVideoFile

        beforeEach(() => {
            jest.clearAllMocks()
            jest.spyOn(console, 'error').mockImplementation(() => {})
        })

        it('should process file type selection with valid file', async () => {
            const type = 'audio'

            await gabiService.handleFileTypeSelect(
                type,
                mockSelectedFile,
                mockSetFileType,
                mockHandleRequestAndStreamData
            )

            expect(mockSetFileType).toHaveBeenCalledWith(type)
            expect(mockHandleRequestAndStreamData).toHaveBeenCalledWith(type, mockSelectedFile.id)
        })

        it('should handle missing file gracefully', async () => {
            const type = 'audio'

            await gabiService.handleFileTypeSelect(type, null, mockSetFileType, mockHandleRequestAndStreamData)

            expect(mockSetFileType).toHaveBeenCalledWith(type)
            expect(console.error).toHaveBeenCalledWith('ERRO: Tentando processar sem arquivo selecionado!')
            expect(mockHandleRequestAndStreamData).not.toHaveBeenCalled()
        })

        it('should handle file without id', async () => {
            const type = 'audio'
            const fileWithoutId = { name: 'File 1' } as IAudioVideoFile

            await gabiService.handleFileTypeSelect(type, fileWithoutId, mockSetFileType, mockHandleRequestAndStreamData)

            expect(mockSetFileType).toHaveBeenCalledWith(type)
            expect(console.error).toHaveBeenCalledWith('ERRO: Tentando processar sem arquivo selecionado!')
            expect(mockHandleRequestAndStreamData).not.toHaveBeenCalled()
        })
    })

    describe('createMessage', () => {
        beforeEach(() => {
            mockUuidv4.mockReturnValue('test-uuid')
        })

        it('should create message with default USER role', () => {
            const content = 'Test message'
            const result = gabiService.createMessage(content)

            expect(result).toEqual({
                codigo: 'test-uuid',
                conteudo: content,
                papel: 'USER',
                data_envio: expect.any(Date)
            })

            expect(mockUuidv4).toHaveBeenCalled()
        })

        it('should create message with ASSISTANT role', () => {
            const content = 'Assistant response'
            const result = gabiService.createMessage(content, 'ASSISTANT')

            expect(result).toEqual({
                codigo: 'test-uuid',
                conteudo: content,
                papel: 'ASSISTANT',
                data_envio: expect.any(Date)
            })
        })
    })

    describe('buildRequestBody', () => {
        it('should call bodyContructor with correct parameters', () => {
            const prompt = 'Test prompt'
            const arquivo_selecionado = 'file1'
            const selectedModel = {
                name: 'GPT-4',
                description: 'Test model',
                icon: 'icon',
                is_beta: false,
                max_words: 60000,
                inputs: {
                    audio: true,
                    image: true,
                    text: true,
                    video: false
                },
                outputs: {
                    audio: false,
                    image: false,
                    text: true,
                    video: false
                }
            } as ModelChat

            const temperatura = 0.7
            const contextualizacao = 5
            const promptSistema = 'System prompt'
            const mockBody = { test: 'body' }

            mockBodyContructor.mockReturnValue(mockBody)

            const result = gabiService.buildRequestBody(
                prompt,
                arquivo_selecionado,
                selectedModel,
                temperatura,
                contextualizacao,
                promptSistema,
                undefined
            )

            expect(mockBodyContructor).toHaveBeenCalledWith(
                prompt,
                arquivo_selecionado,
                selectedModel,
                temperatura,
                contextualizacao,
                promptSistema,
                undefined
            )

            expect(result).toBe(mockBody)
        })

        it('should work without optional promptSistema parameter', () => {
            const prompt = 'Test prompt'
            const arquivo_selecionado = 'file1'
            const selectedModel = {
                name: 'GPT-4',
                description: 'Test model',
                icon: 'icon',
                is_beta: false,
                max_words: 60000,
                inputs: {
                    audio: true,
                    image: true,
                    text: true,
                    video: false
                },
                outputs: {
                    audio: false,
                    image: false,
                    text: true,
                    video: false
                }
            } as ModelChat

            const temperatura = 0.7
            const contextualizacao = 5
            const mockBody = { test: 'body' }

            mockBodyContructor.mockReturnValue(mockBody)

            const result = gabiService.buildRequestBody(
                prompt,
                arquivo_selecionado,
                selectedModel,
                temperatura,
                contextualizacao
            )

            expect(mockBodyContructor).toHaveBeenCalledWith(
                prompt,
                arquivo_selecionado,
                selectedModel,
                temperatura,
                contextualizacao,
                undefined,
                undefined
            )

            expect(result).toBe(mockBody)
        })
    })
})
