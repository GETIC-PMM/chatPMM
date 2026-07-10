import axios from 'axios'
import * as api from '../../../infrastructure/api/index'
import getAccesToken from '../../../infrastructure/api/access_token'
import { Environments } from '../../../infrastructure/environments/Environments'

jest.mock('axios')
jest.mock('../../../infrastructure/api/access_token')
jest.mock('../../../shared/utils/Chat')

const mockedAxios = axios as jest.Mocked<typeof axios>
const mockedGetAccesToken = getAccesToken as jest.MockedFunction<typeof getAccesToken>

describe('API Functions', () => {
    const mockAccessToken = 'mock-access-token'
    const mockAxiosInstance = {
        get: jest.fn(),
        post: jest.fn(),
        put: jest.fn(),
        delete: jest.fn(),
        patch: jest.fn()
    }

    beforeEach(() => {
        jest.clearAllMocks()
        mockedGetAccesToken.mockResolvedValue(mockAccessToken)
        mockedAxios.create.mockReturnValue(mockAxiosInstance as any)
        process.env.REACT_APP_BACK_ENDPOINT = 'http://localhost:3000'
    })

    afterEach(() => {
        jest.restoreAllMocks()
    })

    describe('createAxiosInstance', () => {
        it('deve criar instância do axios com configurações corretas', async () => {
            const instance = await api.createAxiosInstance()

            expect(mockedGetAccesToken).toHaveBeenCalled()
            expect(mockedAxios.create).toHaveBeenCalledWith({
                baseURL: process.env.REACT_APP_BACK_ENDPOINT,
                headers: {
                    'Content-Type': 'application/json; charset=utf-8',
                    Authorization: `Bearer ${mockAccessToken}`,
                    'X-Client-App': 'chat-tcu-playground'
                },
                maxContentLength: Infinity,
                maxBodyLength: Infinity
            })
            expect(instance).toBe(mockAxiosInstance)
        })

        it('deve criar instância do axios com configurações customizadas', async () => {
            const customConfig = {
                timeout: 5000,
                headers: { 'Custom-Header': 'value' }
            }

            await api.createAxiosInstance(customConfig)

            expect(mockedAxios.create).toHaveBeenCalledWith(
                expect.objectContaining({
                    timeout: 5000,
                    baseURL: process.env.REACT_APP_BACK_ENDPOINT,
                    maxContentLength: Infinity,
                    maxBodyLength: Infinity
                })
            )
        })

        it('deve lidar com erro ao obter access token', async () => {
            mockedGetAccesToken.mockRejectedValue(new Error('Token error'))

            await expect(api.createAxiosInstance()).rejects.toThrow('Token error')
        })
    })

    describe('recuperarInformacoesUsuario', () => {
        it('deve recuperar informações do usuário', async () => {
            const mockUserData = { id: '123', nome: 'Test User' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockUserData })

            const result = await api.recuperarInformacoesUsuario()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlUserInfo)
            expect(result).toEqual(mockUserData)
        })

        it('deve lidar com erro ao recuperar informações do usuário', async () => {
            mockAxiosInstance.get.mockRejectedValue(new Error('Network error'))

            await expect(api.recuperarInformacoesUsuario()).rejects.toThrow('Network error')
        })
    })

    describe('sendMsgChat', () => {
        const mockPreferences = {
            prompt_sistema: 'System prompt',
            temperature: 0.7,
            trechos_contextualizacao: 10
        }

        beforeEach(() => {
            mockAxiosInstance.get.mockResolvedValue({ data: mockPreferences })
        })

        it('deve enviar mensagem com preferências do usuário', async () => {
            const mockPrompt = {
                chat_id: 'chat123',
                conteudo: 'Test message',
                arquivos_selecionados: [],
                arquivos_selecionados_prontos: [],
                tool_selecionada: null,
                parametro_modelo_llm: null,
                correlacao_chamada_id: null,
                imagens: []
            }

            const mockResponse = { id: 'msg123', conteudo: 'Response' }
            mockAxiosInstance.post.mockResolvedValue({ data: mockResponse })

            const result = await api.sendMsgChat(mockPrompt as any)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlChat, {
                chat_id: 'chat123',
                prompt_usuario: 'Test message',
                prompt_sistema: 'System prompt',
                temperature: 0.7,
                top_documentos: 10,
                arquivos_selecionados: [],
                arquivos_selecionados_prontos: [],
                tool_selecionada: null,
                parametro_modelo_llm: null,
                correlacao_chamada_id: null,
                imagens: [],
                permitir_truncamento: true
            })
            expect(result).toEqual(mockResponse)
        })

        it('deve usar valores padrão quando preferências não existem', async () => {
            mockAxiosInstance.get.mockResolvedValue({ data: {} })

            const mockPrompt = { chat_id: 'chat123', conteudo: 'Test message' }
            mockAxiosInstance.post.mockResolvedValue({ data: {} })

            await api.sendMsgChat(mockPrompt as any)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(
                Environments.urlChat,
                expect.objectContaining({
                    prompt_sistema: null,
                    temperature: 0,
                    top_documentos: 15
                })
            )
        })

        it('deve lidar com erro ao enviar mensagem', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            const mockPrompt = { chat_id: 'chat123', conteudo: 'Test' }
            const error = new Error('Send error')

            mockAxiosInstance.post.mockRejectedValue(error)

            await expect(api.sendMsgChat(mockPrompt as any)).rejects.toThrow('Send error')
            expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao enviar mensagem:', error)

            consoleErrorSpy.mockRestore()
        })
    })

    describe('sendStopChatProcess', () => {
        it('deve enviar requisição para parar processo do chat', async () => {
            const mockData = { success: true }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.sendStopChatProcess('corr123')

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(`${Environments.urlChatStop}/corr123`)
            expect(result).toEqual(mockData)
        })

        it('deve lidar com correlacao_chamada_id undefined', async () => {
            mockAxiosInstance.post.mockResolvedValue({ data: {} })

            await api.sendStopChatProcess()

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(`${Environments.urlChatStop}/undefined`)
        })
    })

    describe('listChats', () => {
        it('deve listar todos os chats', async () => {
            const mockChats = [{ id: '1', titulo: 'Chat 1' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockChats })

            const result = await api.listChats()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlChat}/`)
            expect(result).toEqual(mockChats)
        })
    })

    describe('listArchive', () => {
        it('deve listar chats arquivados', async () => {
            const mockArchived = { chats: [{ id: '1', arquivado: true }] }
            mockAxiosInstance.get.mockResolvedValue({ data: mockArchived })

            const result = await api.listArchive()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlChat}/`, {
                params: { per_page: 15, page: 1, fixados: false, arquivados: true }
            })
            expect(result).toEqual(mockArchived.chats)
        })
    })

    describe('listChatMessages', () => {
        it('deve listar mensagens de um chat', async () => {
            const mockMessages = [{ id: 'msg1', conteudo: 'Hello' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockMessages })

            const result = await api.listChatMessages('chat123')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlChat}/chat123`)
            expect(result).toEqual(mockMessages)
        })
    })

    describe('listAllModels', () => {
        it('deve listar todos os modelos disponíveis', async () => {
            const mockModels = [{ id: 'model1', nome: 'GPT-4' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockModels })

            const result = await api.listAllModels()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlListarModelsChats)
            expect(result).toEqual(mockModels)
        })
    })

    describe('renameChat', () => {
        it('deve renomear um chat', async () => {
            const mockChat = { chat_id: 'chat123', novo_nome: 'New Name' }
            const mockResponse = { success: true }
            mockAxiosInstance.put.mockResolvedValue({ data: mockResponse })

            const result = await api.renameChat(mockChat as any)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlChat}/chat123`, {
                titulo: 'New Name'
            })
            expect(result).toEqual(mockResponse)
        })
    })

    describe('apagarChat', () => {
        it('deve apagar um chat', async () => {
            const mockResponse = { success: true }
            mockAxiosInstance.delete.mockResolvedValue({ data: mockResponse })

            const result = await api.apagarChat('chat123')

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(`${Environments.urlChat}/chat123`)
            expect(result).toEqual(mockResponse)
        })
    })

    describe('arquivarChat', () => {
        it('deve arquivar um chat não arquivado', async () => {
            const mockChat = { id: 'chat123', arquivado: false }
            const mockResponse = { success: true }
            mockAxiosInstance.put.mockResolvedValue({ data: mockResponse })

            const result = await api.archiveChatNew(mockChat as any)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlChat}/chat123`, {
                arquivado: true
            })
            expect(result).toEqual(mockResponse)
        })

        it('deve desarquivar um chat arquivado', async () => {
            const mockChat = { id: 'chat123', arquivado: true }
            mockAxiosInstance.put.mockResolvedValue({ data: {} })

            await api.archiveChatNew(mockChat as any)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlChat}/chat123`, {
                arquivado: false
            })
        })
    })

    describe('Bulk Operations - Chats', () => {
        it('apagarTodosChatsRecentes deve deletar chats recentes', async () => {
            mockAxiosInstance.delete.mockResolvedValue({ data: { deleted: 5 } })

            const result = await api.apagarTodosChatsRecentes()

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(`${Environments.urlChat}/bulk-delete/`, {
                data: { fixados: false, arquivados: false }
            })
            expect(result).toEqual({ deleted: 5 })
        })

        it('apagarTodosChatsFixados deve deletar chats fixados', async () => {
            mockAxiosInstance.delete.mockResolvedValue({ data: { deleted: 3 } })

            const result = await api.apagarTodosChatsFixados()

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(`${Environments.urlChat}/bulk-delete/`, {
                data: { fixados: true, arquivados: false }
            })
            expect(result).toEqual({ deleted: 3 })
        })

        it('desafixarTodosChats deve desafixar todos os chats', async () => {
            mockAxiosInstance.put.mockResolvedValue({ data: { updated: 5 } })

            const result = await api.desafixarTodosChats()

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlChat}/bulk-update/`, {
                fixados: true,
                arquivados: false
            })
            expect(result).toEqual({ updated: 5 })
        })

        it('fixarChat deve fixar/desafixar um chat', async () => {
            const mockChat = { id: 'chat123', fixado: true }
            mockAxiosInstance.put.mockResolvedValue({ data: { success: true } })

            const result = await api.fixarChat(mockChat as any)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlChat}/chat123`, {
                fixado: true
            })
            expect(result).toEqual({ success: true })
        })
    })

    describe('enviarFeedback', () => {
        it('deve enviar feedback completo', async () => {
            const mockFeedback = {
                chat_id: 'chat123',
                cod_mensagem: 'msg456',
                reacao: 'like',
                conteudo: 'Great!',
                ofensivo: false,
                inveridico: false,
                nao_ajudou: false,
                desatualizado: false,
                ajudou: false,
                clara: false,
                atualizada: false,
                exata: false,
                outra: false,
                ponto_critico: false,
                observacoes_ponto_critico: null
            }

            mockAxiosInstance.put.mockResolvedValue({ data: { success: true } })

            const result = await api.enviarFeedback(mockFeedback as any)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(
                `${Environments.urlChat}/chat123/mensagem/msg456/feedback`,
                {
                    reacao: 'like',
                    conteudo: 'Great!',
                    ofensivo: false,
                    inveridico: false,
                    nao_ajudou: false,
                    desatualizado: false,
                    ajudou: false,
                    clara: false,
                    atualizada: false,
                    exata: false,
                    outra: false,
                    ponto_critico: false,
                    observacoes_ponto_critico: null,
                    autoriza_acesso_interacao: null
                }
            )
            expect(result).toEqual({ success: true })
        })

        it('deve enviar feedback positivo com motivo "ajudou"', async () => {
            const mockFeedback = {
                chat_id: 'chat123',
                cod_mensagem: 'msg456',
                reacao: 'LIKED',
                conteudo: 'Perfeito!',
                ofensivo: false,
                inveridico: false,
                nao_ajudou: false,
                desatualizado: false,
                ajudou: true,
                clara: false,
                atualizada: false,
                exata: false,
                outra: false,
                ponto_critico: false,
                observacoes_ponto_critico: null
            }

            mockAxiosInstance.put.mockResolvedValue({ data: { success: true } })

            await api.enviarFeedback(mockFeedback as any)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(
                `${Environments.urlChat}/chat123/mensagem/msg456/feedback`,
                expect.objectContaining({
                    reacao: 'LIKED',
                    ajudou: true
                })
            )
        })

        it('deve enviar feedback negativo com motivo "ofensivo"', async () => {
            const mockFeedback = {
                chat_id: 'chat123',
                cod_mensagem: 'msg456',
                reacao: 'DISLIKED',
                conteudo: 'Resposta inadequada',
                ofensivo: true,
                inveridico: false,
                nao_ajudou: false,
                desatualizado: false,
                ajudou: false,
                clara: false,
                atualizada: false,
                exata: false,
                outra: false,
                ponto_critico: false,
                observacoes_ponto_critico: null
            }

            mockAxiosInstance.put.mockResolvedValue({ data: { success: true } })

            await api.enviarFeedback(mockFeedback as any)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(
                `${Environments.urlChat}/chat123/mensagem/msg456/feedback`,
                expect.objectContaining({
                    reacao: 'DISLIKED',
                    ofensivo: true
                })
            )
        })
    })

    describe('Funções de Arquivo e Pasta', () => {
        it('listFolders deve listar todas as pastas', async () => {
            mockAxiosInstance.get.mockResolvedValue({ data: [{ id: 'folder1' }] })

            const result = await api.listFolders()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlFolder)
            expect(result).toEqual([{ id: 'folder1' }])
        })

        it('listFilesByIds deve listar arquivos por IDs', async () => {
            mockAxiosInstance.post.mockResolvedValue({ data: [{ id: 'file1' }] })

            const result = await api.listFilesByIds(['file1', 'file2'])

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlFile, { ids: ['file1', 'file2'] })
            expect(result).toEqual([{ id: 'file1' }])
        })

        it('listFilesByIds deve retornar undefined para array vazio', async () => {
            const result = await api.listFilesByIds([])
            expect(result).toBeUndefined()
        })

        it('listFilesByIds deve retornar undefined para [null]', async () => {
            const result = await api.listFilesByIds([null] as any)
            expect(result).toBeUndefined()
        })

        it('deleteFolder deve deletar uma pasta', async () => {
            mockAxiosInstance.delete.mockResolvedValue({ data: { success: true } })

            const result = await api.deleteFolder('folder123')

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(`${Environments.urlFolder}/folder123`)
            expect(result).toEqual({ success: true })
        })

        it('createFolder deve criar pasta', async () => {
            const mockData = { nome: 'Nova Pasta' }
            mockAxiosInstance.post.mockResolvedValue({ data: { id: 'folder123' } })

            const result = await api.createFolder(mockData)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(`${Environments.urlFolder}`, mockData)
            expect(result).toEqual({ data: { id: 'folder123' } })
        })

        it('editFolder deve editar pasta', async () => {
            const mockData = { nome: 'Pasta Atualizada' }
            mockAxiosInstance.put.mockResolvedValue({ data: { success: true } })

            const result = await api.editFolder('folder123', mockData)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlFolder}/folder123`, mockData)
            expect(result).toEqual({ data: { success: true } })
        })

        it('editFile deve editar arquivo', async () => {
            const mockData = { nome: 'Arquivo Atualizado' }
            mockAxiosInstance.put.mockResolvedValue({ data: { success: true } })

            const result = await api.editFile('file123', mockData)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlFile}/file123`, mockData)
            expect(result).toEqual({ data: { success: true } })
        })

        it('deleteFile deve deletar múltiplos arquivos', async () => {
            mockAxiosInstance.delete.mockResolvedValue({ data: { deleted: 2 } })

            const result = await api.deleteFile(['file1', 'file2'])

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(Environments.urlFile + '/bulk-delete', {
                data: { ids: ['file1', 'file2'] }
            })
            expect(result).toEqual({ deleted: 2 })
        })
    })

    describe('Operações de Download', () => {
        it('downloadFile deve fazer download simples', async () => {
            const mockBlob = new Blob(['test'])
            mockAxiosInstance.get.mockResolvedValue({ data: mockBlob })

            const result = await api.downloadFile('file123')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlDownload}/file123`, {
                responseType: 'blob'
            })
            expect(result).toEqual(mockBlob)
        })

        it('downloadFile deve fazer download de transcrição', async () => {
            const mockBlob = new Blob(['transcription'])
            mockAxiosInstance.get.mockResolvedValue({ data: mockBlob })

            await api.downloadFile('file123', true)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlDownload}/file123?transcricao=true`, {
                responseType: 'blob'
            })
        })

        it('downloadFolder deve fazer download de pasta', async () => {
            const mockBlob = new Blob(['folder'])
            mockAxiosInstance.get.mockResolvedValue({ data: mockBlob })

            const result = await api.downloadFolder('folder123')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlDownload}/folder123`, {
                responseType: 'blob'
            })
            expect(result).toEqual(mockBlob)
        })
    })

    describe('Operações de Movimentação', () => {
        it('moveFile deve mover arquivos com sucesso', async () => {
            mockAxiosInstance.put.mockResolvedValue({ status: 200, data: { success: true } })

            const result = await api.moveFile(['file1'], 'folder123')

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlFolder}/folder123/files`, {
                acao: 'MOVE',
                ids_itens: ['file1']
            })
            expect(result).toEqual({ success: true })
        })

        it('moveFile deve retornar false em caso de erro', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            mockAxiosInstance.put.mockRejectedValue(new Error('Move error'))

            const result = await api.moveFile(['file1'], 'folder123')

            expect(result).toBe(false)
            consoleErrorSpy.mockRestore()
        })

        it('moveFile deve lançar erro quando status não é 200 ou 201', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            mockAxiosInstance.put.mockResolvedValue({ status: 400, data: {} })

            const result = await api.moveFile(['file1'], 'folder123')

            expect(result).toBe(false)
            consoleErrorSpy.mockRestore()
        })
    })

    describe('linkLogin', () => {
        it('deve gerar link de login com parâmetros corretos', async () => {
            const mockData = { url: 'http://login.url' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.linkLogin('http://origin.com', '/path')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlLinkLogin, {
                params: {
                    origin: 'http://origin.com',
                    pathname: '/path',
                    context: false
                }
            })
            expect(result).toEqual(mockData)
        })
    })

    describe('uploadFileToAnalysis', () => {
        it('deve fazer upload de arquivo com progresso', async () => {
            const mockData = new FormData()
            const onProgressMock = jest.fn()
            mockAxiosInstance.post.mockResolvedValue({ data: { id: 'file123' } })

            const result = await api.uploadFileToAnalysis('folder123', 'file456', mockData, onProgressMock)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(
                `${Environments.urlFolder}/folder123/files`,
                mockData,
                expect.objectContaining({
                    onUploadProgress: expect.any(Function)
                })
            )
            expect(result).toEqual({ data: { id: 'file123' } })
        })

        it('deve chamar onProgress durante o upload', async () => {
            const mockData = new FormData()
            const onProgressMock = jest.fn()
            let capturedCallback: any

            mockAxiosInstance.post.mockImplementation((url, data, config) => {
                capturedCallback = config.onUploadProgress
                return Promise.resolve({ data: { id: 'file123' } })
            })

            await api.uploadFileToAnalysis('folder123', 'file456', mockData, onProgressMock)

            capturedCallback({ loaded: 50, total: 100 })
            expect(onProgressMock).toHaveBeenCalledWith('file456', { progress: 50 })

            capturedCallback({ loaded: 100, total: 100 })
            expect(onProgressMock).toHaveBeenCalledWith('file456', { progress: 100 })
        })
    })

    describe('checkHealth', () => {
        it('deve verificar status de saúde da API', async () => {
            const mockData = { status: 'healthy' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.checkHealth()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlCheckHealth)
            expect(result).toEqual(mockData)
        })
    })

    describe('downloadFile - casos adicionais', () => {
        it('deve fazer download de ata', async () => {
            const mockBlob = new Blob(['ata'])
            mockAxiosInstance.get.mockResolvedValue({ data: mockBlob })

            await api.downloadFile('file123', false, true)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlDownload}/file123?ata=true`, {
                responseType: 'blob'
            })
        })

        it('deve fazer download com chat_id', async () => {
            const mockBlob = new Blob(['file'])
            mockAxiosInstance.get.mockResolvedValue({ data: mockBlob })

            await api.downloadFile('file123', false, false, 'chat456')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlDownload}/file123&chat=chat456`, {
                responseType: 'blob'
            })
        })

        it('deve fazer download com transcrição, ata e chatid combinados', async () => {
            const mockBlob = new Blob(['complete'])
            mockAxiosInstance.get.mockResolvedValue({ data: mockBlob })

            await api.downloadFile('file123', true, true, 'chat789')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(
                `${Environments.urlDownload}/file123?transcricao=true?ata=true&chat=chat789`,
                {
                    responseType: 'blob'
                }
            )
        })
    })

    describe('Compartilhamento', () => {
        it('searchDestinatariosByQuery deve buscar destinatários', async () => {
            const mockData = [{ id: '1', nome: 'Usuario 1' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.searchDestinatariosByQuery('usuario')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlShareDestinatarios, {
                params: { parametro: 'usuario' }
            })
            expect(result).toEqual(mockData)
        })

        it('shareChat deve compartilhar chat e retornar ID do compartilhamento', async () => {
            const mockData = { compartilhamento: { id: 'share123' } }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.shareChat('chat456')

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlShareChat, {
                id_chat: 'chat456'
            })
            expect(result).toBe('share123')
        })

        it('shareChat deve retornar ID direto se não houver compartilhamento nested', async () => {
            const mockData = { id: 'share789' }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.shareChat('chat456')

            expect(result).toBe('share789')
        })

        it('shareChat deve retornar shareId se disponível', async () => {
            const mockData = { shareId: 'share999' }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.shareChat('chat456')

            expect(result).toBe('share999')
        })

        it('shareChat deve capturar mensagem de erro da resposta da API', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            mockAxiosInstance.post.mockRejectedValue({
                response: { data: { mensagem: 'Erro customizado' } }
            })

            await expect(api.shareChat('chat456')).rejects.toThrow('Erro customizado')
            consoleErrorSpy.mockRestore()
        })

        it('shareChat deve usar mensagem padrão se não houver resposta de erro', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            mockAxiosInstance.post.mockRejectedValue(new Error('Network error'))

            await expect(api.shareChat('chat456')).rejects.toThrow('Erro ao compartilhar o chat')
            consoleErrorSpy.mockRestore()
        })

        it('getAllSharedChats deve listar todos os chats compartilhados', async () => {
            const mockData = [{ id: 'share1' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.getAllSharedChats()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlSharedBySharing)
            expect(result).toEqual(mockData)
        })

        it('SharedReceived deve listar compartilhamentos recebidos', async () => {
            const mockData = [{ id: 'received1' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.SharedReceived()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlSharedReceived)
            expect(result).toEqual(mockData)
        })

        it('deleteAllSharingChats deve deletar todos os compartilhamentos', async () => {
            const mockData = { deleted: 5 }
            mockAxiosInstance.delete.mockResolvedValue({ data: mockData })

            const result = await api.deleteAllSharingChats()

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(Environments.urlSharedBySharing)
            expect(result).toEqual(mockData)
        })

        it('deleteSharingChat deve deletar compartilhamento específico', async () => {
            const mockData = { success: true }
            mockAxiosInstance.delete.mockResolvedValue({ data: mockData })

            const result = await api.deleteSharingChat('share123')

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(`${Environments.urlSharedBySharing}/share123`)
            expect(result).toEqual(mockData)
        })

        it('getSharedChatBySharingId deve buscar chat compartilhado', async () => {
            const mockData = { id: 'share123', chat: {} }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.getSharedChatBySharingId('share123')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlSharedBySharing}/share123`)
            expect(result).toEqual(mockData)
        })

        it('continueChatBySharingId deve continuar chat compartilhado', async () => {
            const mockData = { chat_id: 'newChat123' }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.continueChatBySharingId('share123')

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(`${Environments.urlSharedBySharing}/share123/continue`)
            expect(result).toEqual(mockData)
        })

        it('updateShared deve atualizar compartilhamento', async () => {
            mockAxiosInstance.patch.mockResolvedValue({ data: {} })

            const result = await api.updateShared('share123')

            expect(mockAxiosInstance.patch).toHaveBeenCalledWith(`${Environments.urlShareChat}/share123`)
            expect(result).toBe('share123')
        })

        it('SharedSent deve listar compartilhamentos enviados', async () => {
            const mockData = [{ id: 'sent1' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.SharedSent()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlSharedBySharing)
            expect(result).toEqual(mockData)
        })
    })

    describe('UnArchiveDeleteAll', () => {
        it('deve desarquivar todos os chats', async () => {
            const mockData = { updated: 10 }
            mockAxiosInstance.put.mockResolvedValue({ data: mockData })

            const result = await api.UnArchiveDeleteAll()

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlChat}/bulk-update/`, {
                arquivados: true
            })
            expect(result).toEqual(mockData)
        })
    })

    describe('getImageByChatMessageImageId', () => {
        it('deve buscar imagem de mensagem do chat', async () => {
            const mockData = { image_url: 'http://image.url' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.getImageByChatMessageImageId('chat123', 'msg456', 'img789')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(
                `${Environments.urlChat}/chat123/mensagem/msg456/imagem/img789`
            )
            expect(result).toEqual(mockData)
        })
    })

    describe('listChatsPaginado', () => {
        it('deve listar chats paginados com parâmetros', async () => {
            const mockData = { chats: [], total: 0 }
            const params = { per_page: 20, page: 2 }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listChatsPaginado(params)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlChat}/`, {
                params: params
            })
            expect(result).toEqual(mockData)
        })
    })

    describe('Bases de Conhecimento e Categorias', () => {
        it('listBasesConhecimentos deve listar bases de conhecimento', async () => {
            const mockData = [{ id: 'base1', nome: 'Base 1' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listBasesConhecimentos()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlListBasesConhecimentos)
            expect(result).toEqual(mockData)
        })

        it('listCategorias deve listar categorias', async () => {
            const mockData = [{ id: 'cat1', nome: 'Categoria 1' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listCategorias()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlStore}/categorias`)
            expect(result).toEqual(mockData)
        })

        it('listTotaisAgentesPorTipo deve listar totais de agentes', async () => {
            const mockData = { publicos: 10, privados: 5 }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listTotaisAgentesPorTipo()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlStore}/agentes/totais`)
            expect(result).toEqual(mockData)
        })
    })

    describe('Agentes CRUD', () => {
        it('inserirAgente deve criar novo agente', async () => {
            const mockAgente = { label: 'Novo Agente', descricao: 'Descrição' }
            const mockData = { id: 'agente123' }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.inserirAgente(mockAgente)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlStore + '/agente', mockAgente)
            expect(result).toEqual(mockData)
        })

        it('deleteAgente deve deletar agente', async () => {
            const mockData = { success: true }
            mockAxiosInstance.delete.mockResolvedValue({ data: mockData })

            const result = await api.deleteAgente('agente123')

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(`${Environments.urlStore}/agente/agente123`)
            expect(result).toEqual(mockData)
        })

        it('findAgenteById deve buscar agente por ID', async () => {
            const mockData = { id: 'agente123', label: 'Agente' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.findAgenteById('agente123')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlStore}/agente/agente123`)
            expect(result).toEqual(mockData)
        })

        it('updateAgente deve atualizar agente', async () => {
            const mockAgente = {
                id: 'agente123',
                label: 'Agente Atualizado',
                autor: 'Autor',
                descricao: 'Nova descrição',
                instrucoes: 'Instruções',
                icon: 'icon.png',
                categoria: { nome: 'Categoria' },
                quebra_gelo: ['Olá']
            }
            const mockData = { success: true }
            mockAxiosInstance.put.mockResolvedValue({ data: mockData })

            const result = await api.updateAgente(mockAgente)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlStore}/agente/agente123`, {
                id: mockAgente.id,
                label: mockAgente.label,
                autor: mockAgente.autor,
                descricao: mockAgente.descricao,
                instrucoes: mockAgente.instrucoes,
                selected: false,
                icon: mockAgente.icon,
                categoria: mockAgente.categoria,
                quebra_gelo: mockAgente.quebra_gelo,
                data_criacao: null
            })
            expect(result).toEqual(mockData)
        })

        it('listAgentesPaginado deve listar agentes paginados', async () => {
            const mockData = { agentes: [], total: 0 }
            const params = { per_page: 10, page: 1 }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listAgentesPaginado(params)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlStore}/agentes`, {
                params: params
            })
            expect(result).toEqual(mockData)
        })
    })

    describe('process_link_yt', () => {
        it('deve processar link do YouTube', async () => {
            const mockData = { url: 'https://youtube.com/watch?v=123' }
            const mockResponse = { data: { id: 'video123' } }
            mockAxiosInstance.post.mockResolvedValue(mockResponse)

            const result = await api.process_link_yt('folder123', mockData)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(`${Environments.urlFolder}/folder123/links`, mockData)
            expect(result).toEqual(mockResponse)
        })
    })

    describe('sendCommandComponentConfig', () => {
        it('deve enviar comando de configuração de componente', async () => {
            const mockCommand = {
                comando: 'SAVE',
                agente_id: 'agente123',
                config: {}
            }
            const mockData = { success: true }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.sendCommandComponentConfig(mockCommand as any)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlCommandComponentConfig, mockCommand)
            expect(result).toEqual(mockData)
        })

        it('deve lidar com erro ao enviar comando', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            const mockCommand = { comando: 'SAVE' }
            const error = new Error('Command error')
            mockAxiosInstance.post.mockRejectedValue(error)

            await expect(api.sendCommandComponentConfig(mockCommand as any)).rejects.toThrow('Command error')
            expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao enviar o commando component config:', error)
            consoleErrorSpy.mockRestore()
        })
    })

    describe('Tema do Usuário', () => {
        it('getUserTheme deve buscar tema do usuário', async () => {
            const mockData = { theme: 'dark', user_id: 'user123' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.getUserTheme()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlListThemeUser)
            expect(result).toEqual(mockData)
        })

        it('saveUserTheme deve salvar tema do usuário', async () => {
            const mockData = { theme: 'light', user_id: 'user123' }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.saveUserTheme('light')

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlListThemeUser, { theme: 'light' })
            expect(result).toEqual(mockData)
        })
    })

    describe('Preferências do Usuário', () => {
        it('getUserPreferences deve buscar preferências', async () => {
            const mockData = {
                prompt_sistema: 'System',
                temperature: 0.7,
                trechos_contextualizacao: 10
            }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.getUserPreferences()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlUserPreferences)
            expect(result).toEqual(mockData)
        })

        it('updateUserPreferences deve atualizar preferências', async () => {
            const updates = { temperature: 0.8 }
            const mockData = {
                prompt_sistema: 'System',
                temperature: 0.8,
                trechos_contextualizacao: 10
            }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.updateUserPreferences(updates as any)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlUserPreferences, updates)
            expect(result).toEqual(mockData)
        })
    })

    describe('Prompts CRUD', () => {
        it('criarPrompt deve criar novo prompt', async () => {
            const mockPrompt = {
                title: 'Título',
                description: 'Descrição',
                content: 'Conteúdo',
                isPublic: true,
                category: 'Categoria',
                tags: ['tag1', 'tag2']
            }
            const mockData = { id: 'prompt123' }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.criarPrompt(mockPrompt as any)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlPrompts, {
                titulo: 'Título',
                descricao: 'Descrição',
                conteudo: 'Conteúdo',
                publico: true,
                categoria: 'Categoria',
                tags: ['tag1', 'tag2']
            })
            expect(result).toEqual(mockData)
        })

        it('criarPrompt deve usar valores padrão quando não fornecidos', async () => {
            const mockPrompt = {
                title: 'Título',
                description: 'Descrição',
                content: 'Conteúdo',
                isPublic: false
            }
            mockAxiosInstance.post.mockResolvedValue({ data: {} })

            await api.criarPrompt(mockPrompt as any)

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(
                Environments.urlPrompts,
                expect.objectContaining({
                    categoria: 'Geral',
                    tags: []
                })
            )
        })

        it('listarPrompts deve listar prompts', async () => {
            const mockData = { prompts: [], total: 0 }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listarPrompts()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlPrompts, { params: {} })
            expect(result).toEqual(mockData)
        })

        it('listarPrompts deve converter query para texto_pesquisa', async () => {
            const params = { query: 'busca', page: 1 }
            mockAxiosInstance.get.mockResolvedValue({ data: {} })

            await api.listarPrompts(params)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(
                Environments.urlPrompts,
                expect.objectContaining({
                    params: expect.objectContaining({
                        texto_pesquisa: 'busca',
                        page: 1
                    })
                })
            )
            expect(mockAxiosInstance.get).toHaveBeenCalledWith(
                Environments.urlPrompts,
                expect.objectContaining({
                    params: expect.not.objectContaining({
                        query: expect.anything()
                    })
                })
            )
        })

        it('buscarPromptPorId deve buscar prompt específico', async () => {
            const mockData = { id: 'prompt123', titulo: 'Prompt' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.buscarPromptPorId('prompt123')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlPrompts}/prompt123`)
            expect(result).toEqual(mockData)
        })

        it('excluirPrompts deve deletar múltiplos prompts', async () => {
            const mockData = { deleted: 3 }
            mockAxiosInstance.delete.mockResolvedValue({ data: mockData })

            const result = await api.excluirPrompts(['prompt1', 'prompt2', 'prompt3'])

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(`${Environments.urlPrompts}/bulk-delete`, {
                data: { ids: ['prompt1', 'prompt2', 'prompt3'] }
            })
            expect(result).toEqual(mockData)
        })

        it('usarPrompt deve registrar uso do prompt', async () => {
            const mockData = { success: true }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.usarPrompt('prompt123')

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(`${Environments.urlPrompts}/prompt123/usar`)
            expect(result).toEqual(mockData)
        })
    })

    describe('Central de Ajuda - Solicitações', () => {
        it('criarSolicitacao deve criar nova solicitação', async () => {
            const mockData = { id: 'sol123' }
            mockAxiosInstance.post.mockResolvedValue({ data: mockData })

            const result = await api.criarSolicitacao('BUG', 'Descrição do bug')

            expect(mockAxiosInstance.post).toHaveBeenCalledWith(Environments.urlCentralAjuda, expect.any(FormData))
            expect(result).toEqual(mockData)
        })

        it('criarSolicitacao deve lidar com erro', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            const error = new Error('Create error')
            mockAxiosInstance.post.mockRejectedValue(error)

            await expect(api.criarSolicitacao('BUG', 'Descrição')).rejects.toThrow('Create error')
            expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao criar solicitação:', error)
            consoleErrorSpy.mockRestore()
        })

        it('listarMinhasSolicitacoes deve listar solicitações do usuário', async () => {
            const mockData = { solicitacoes: [], total: 0 }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listarMinhasSolicitacoes(2, 30)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlMinhasSolicitacoes, {
                params: { pagina: 2, por_pagina: 30 }
            })
            expect(result).toEqual(mockData)
        })

        it('listarMinhasSolicitacoes deve usar valores padrão', async () => {
            mockAxiosInstance.get.mockResolvedValue({ data: {} })

            await api.listarMinhasSolicitacoes()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlMinhasSolicitacoes, {
                params: { pagina: 1, por_pagina: 20 }
            })
        })

        it('buscarSolicitacao deve buscar solicitação específica', async () => {
            const mockData = { id: 'sol123', tipo: 'BUG' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.buscarSolicitacao('sol123')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlCentralAjuda}/sol123`)
            expect(result).toEqual(mockData)
        })

        it('listarTodasSolicitacoes deve listar todas as solicitações', async () => {
            const mockData = { solicitacoes: [], total: 0 }
            const filtros = { tipo: 'BUG', status: 'ABERTA' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listarTodasSolicitacoes(filtros as any)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlTodasSolicitacoes, {
                params: filtros
            })
            expect(result).toEqual(mockData)
        })

        it('listarTodasSolicitacoes deve funcionar sem filtros', async () => {
            mockAxiosInstance.get.mockResolvedValue({ data: {} })

            await api.listarTodasSolicitacoes()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlTodasSolicitacoes, {
                params: {}
            })
        })

        it('obterEstatisticasSolicitacoes deve obter estatísticas sem ano', async () => {
            const mockData = { total: 100, abertas: 20, fechadas: 80 }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.obterEstatisticasSolicitacoes()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlEstatisticasSolicitacoes, {
                params: {}
            })
            expect(result).toEqual(mockData)
        })

        it('listarSolicitacoesRecentes deve listar solicitações recentes', async () => {
            const mockData = [{ id: 'sol1' }, { id: 'sol2' }]
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.listarSolicitacoesRecentes(10)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlSolicitacoesRecentes, {
                params: { limite: 10 }
            })
            expect(result).toEqual(mockData)
        })

        it('listarSolicitacoesRecentes deve usar limite padrão', async () => {
            mockAxiosInstance.get.mockResolvedValue({ data: [] })

            await api.listarSolicitacoesRecentes()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlSolicitacoesRecentes, {
                params: { limite: 5 }
            })
        })

        it('atualizarSolicitacao deve atualizar solicitação', async () => {
            const mockData = { id: 'sol123', status: 'RESOLVIDA' }
            const updates = { status: 'RESOLVIDA' }
            mockAxiosInstance.put.mockResolvedValue({ data: mockData })

            const result = await api.atualizarSolicitacao('sol123', updates as any)

            expect(mockAxiosInstance.put).toHaveBeenCalledWith(`${Environments.urlCentralAjuda}/sol123`, updates)
            expect(result).toEqual(mockData)
        })

        it('excluirSolicitacao deve deletar solicitação', async () => {
            mockAxiosInstance.delete.mockResolvedValue({})

            await api.excluirSolicitacao('sol123')

            expect(mockAxiosInstance.delete).toHaveBeenCalledWith(`${Environments.urlCentralAjuda}/sol123`)
        })
    })

    describe('buscarImagemB64Agp', () => {
        it('deve buscar imagem em base64 do AGP', async () => {
            const mockData = { image_base64: 'base64string' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.buscarImagemB64Agp('hash123')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlBuscarImagemB64Agp}/hash123`)
            expect(result).toBe('base64string')
        })
    })

    describe('Avaliações - Métricas', () => {
        it('obterContadorAvaliacaoPorReacaoApi deve buscar com ano e reação', async () => {
            const mockData = { total: 5 }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.obterContadorAvaliacaoPorReacaoApi(2024, 'LIKED')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlAvaliacoesTodos, {
                params: { ano: 2024, reacao: 'LIKED' }
            })
            expect(result).toEqual(mockData)
        })

        it('obterContadorAvaliacaoPorReacaoApi deve buscar somente com ano', async () => {
            const mockData = { total: 3 }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.obterContadorAvaliacaoPorReacaoApi(2023)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlAvaliacoesTodos, {
                params: { ano: 2023 }
            })
            expect(result).toEqual(mockData)
        })
    })

    describe('Avaliações - Gráficos', () => {
        it('obterGraficoMensalPorAnoApi deve buscar gráfico com ano', async () => {
            const mockData = { dados: [1, 2, 3] }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.obterGraficoMensalPorAnoApi(2022)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlAvaliacoesGraficosMensal, {
                params: { ano: 2022 }
            })
            expect(result).toEqual(mockData)
        })

        it('obterGraficoMensalPorAnoApi deve buscar gráfico sem ano', async () => {
            const mockData = { dados: [] }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.obterGraficoMensalPorAnoApi()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlAvaliacoesGraficosMensal, {
                params: {}
            })
            expect(result).toEqual(mockData)
        })

        it('obterGraficoBarraPorAnoApi deve buscar gráfico de barra com reação', async () => {
            const mockData = { barras: [] }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.obterGraficoBarraPorAnoApi(2025, 1, 'DISLIKED')

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlAvaliacoesGraficosBarra, {
                params: { ano: 2025, mes: 1, reacao_filtro: 'DISLIKED' }
            })
            expect(result).toEqual(mockData)
        })

        it('obterGraficoBarraPorAnoApi deve buscar gráfico de barra com ano e mes', async () => {
            const mockData = { barras: [1] }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.obterGraficoBarraPorAnoApi(2026, 1)

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(Environments.urlAvaliacoesGraficosBarra, {
                params: { ano: 2026, mes: 1 }
            })
            expect(result).toEqual(mockData)
        })
    })

    describe('buscarAvatar', () => {
        it('deve buscar avatar em base64', async () => {
            const mockData = { imagem_base64: 'avatarb64' }
            mockAxiosInstance.get.mockResolvedValue({ data: mockData })

            const result = await api.buscarAvatar()

            expect(mockAxiosInstance.get).toHaveBeenCalledWith(`${Environments.urlBuscarImagens}/avatar`)
            expect(result).toBe('avatarb64')
        })
    })
})
