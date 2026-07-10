import { act, renderHook, waitFor } from '@testing-library/react'
import { useChatNavigation } from 'src/hooks/useChatNavigation'
import { IChat } from 'src/infrastructure/utils/types'

const mockNavigate = jest.fn()
const mockSetAgentId = jest.fn()

const mockInvalidateQueries = jest.fn()
const mockQueryClient = {
    invalidateQueries: mockInvalidateQueries
}

const mockAtualizaBases = jest.fn()
const mockGetBaseByValue = jest.fn()

let mockLocation = { pathname: '/', search: '' }
let mockSearchParams = new URLSearchParams('')

jest.mock('react-router-dom', () => ({
    useNavigate: () => mockNavigate,
    useLocation: () => mockLocation,
    useSearchParams: () => [mockSearchParams, jest.fn()]
}))

jest.mock('src/context/AgentContext', () => ({
    useAgent: () => ({
        setAgentId: mockSetAgentId
    })
}))

jest.mock('@tanstack/react-query', () => ({
    useQueryClient: () => mockQueryClient
}))

jest.mock('src/components/sidebar/history/BasesConhecimentosAccordion', () => ({
    atualizaBasesConhecimentosSelecionadoNoCache: (...args: any[]) => mockAtualizaBases(...args),
    getBasesConhecimentosByValue: (...args: any[]) => mockGetBaseByValue(...args)
}))

describe('useChatNavigation', () => {
    const setActiveChat = jest.fn()
    const setSelectedAgent = jest.fn()
    const setFilesSelected = jest.fn()

    const defaultAgent = { valueAgente: null, labelAgente: 'Padrão' }

    const makeHook = (cachedChats?: IChat[]) =>
        renderHook(() =>
            useChatNavigation({
                setActiveChat,
                setSelectedAgent,
                setFilesSelected,
                cachedChats
            })
        )

    beforeEach(() => {
        jest.clearAllMocks()
        mockLocation = { pathname: '/', search: '' }
        mockSearchParams = new URLSearchParams('')
        mockGetBaseByValue.mockReturnValue(defaultAgent)
    })

    it('handleDefaultNavigation aplica base padrão, limpa estado e invalida pastas', () => {
        const { result } = makeHook()

        act(() => {
            result.current.handleDefaultNavigation()
        })

        expect(mockGetBaseByValue).toHaveBeenCalledWith(mockQueryClient, null)
        expect(setActiveChat).toHaveBeenCalledWith(null)
        expect(mockAtualizaBases).toHaveBeenCalledWith(mockQueryClient, defaultAgent)
        expect(setSelectedAgent).toHaveBeenCalledWith(defaultAgent)
        expect(setFilesSelected).toHaveBeenCalledWith([])
        expect(mockInvalidateQueries).toHaveBeenCalledWith({ queryKey: ['listFolders'] })
        expect(mockSetAgentId).toHaveBeenCalledWith(null)
    })

    it('handleRegularNavigation monta rota /chat/:id e navega quando necessário', () => {
        mockLocation = { pathname: '/', search: '' }
        const { result } = makeHook()

        const chat = {
            id: 'chat-1',
            mensagens: [],
            isLoading: false
        } as IChat

        act(() => {
            result.current.handleRegularNavigation(chat)
        })

        expect(mockNavigate).toHaveBeenCalledWith('/chat/chat-1')
    })

    it('handleRegularNavigation usa rota de agente e tab archive quando arquivado', () => {
        mockLocation = { pathname: '/chat/outro', search: '' }
        const { result } = makeHook()

        const chat = {
            id: 'chat-2',
            id_agente: 'ag-7',
            arquivado: true,
            mensagens: [],
            isLoading: false
        } as IChat

        act(() => {
            result.current.handleRegularNavigation(chat)
        })

        expect(mockNavigate).toHaveBeenCalledWith('/agent/ag-7/chat/chat-2?tab=archive')
    })

    it('handleRegularNavigation não navega se já estiver na rota alvo', () => {
        mockLocation = { pathname: '/chat/chat-3', search: '' }
        const { result } = makeHook()

        const chat = {
            id: 'chat-3',
            mensagens: [],
            isLoading: false
        } as IChat

        act(() => {
            result.current.handleRegularNavigation(chat)
        })

        expect(mockNavigate).not.toHaveBeenCalled()
    })

    it('handleRegularNavigation limpa agentId ao sair de rota /agent para chat comum', () => {
        mockLocation = { pathname: '/agent/ag-99/chat/abc', search: '' }
        const { result } = makeHook()

        const chat = {
            id: 'chat-4',
            mensagens: [],
            isLoading: false
        } as IChat

        act(() => {
            result.current.handleRegularNavigation(chat)
        })

        expect(mockSetAgentId).toHaveBeenCalledWith(null)
        expect(mockNavigate).toHaveBeenCalledWith('/chat/chat-4')
    })

    it('handleRegularNavigation usa cache e preserva/override de arquivado', () => {
        mockLocation = { pathname: '/', search: '' }

        const cached = {
            id: 'chat-5',
            arquivado: false,
            mensagens: [],
            isLoading: false
        } as IChat

        const { result } = makeHook([cached])

        const incoming = {
            id: 'chat-5',
            arquivado: true,
            mensagens: [],
            isLoading: false
        } as IChat

        act(() => {
            result.current.handleRegularNavigation(incoming)
        })

        expect(setActiveChat).toHaveBeenCalledWith(expect.objectContaining({ id: 'chat-5', arquivado: true }))
    })

    it('openChatUrl com chat delega para navegação regular', () => {
        const { result } = makeHook()

        const chat = {
            id: 'chat-6',
            mensagens: [],
            isLoading: false
        } as IChat

        act(() => {
            result.current.openChatUrl(chat)
        })

        expect(mockNavigate).toHaveBeenCalledWith('/chat/chat-6')
    })

    it('openChatUrl sem chat preserva tab archive e executa default navigation em microtask', async () => {
        mockLocation = { pathname: '/chat/algum', search: '?tab=archive' }
        mockSearchParams = new URLSearchParams('tab=archive')

        const { result } = makeHook()

        act(() => {
            result.current.openChatUrl(null, false)
        })

        expect(mockNavigate).toHaveBeenCalledWith('/?tab=archive')

        await waitFor(() => {
            expect(setActiveChat).toHaveBeenCalledWith(null)
            expect(mockSetAgentId).toHaveBeenCalledWith(null)
        })
    })

    it('openChatUrl com newChat=true sempre navega para / e executa limpeza', async () => {
        mockLocation = { pathname: '/share/abc', search: '?tab=share' }
        mockSearchParams = new URLSearchParams('tab=share')

        const { result } = makeHook()

        act(() => {
            result.current.openChatUrl(null, true)
        })

        expect(mockNavigate).toHaveBeenCalledWith('/')

        await waitFor(() => {
            expect(mockAtualizaBases).toHaveBeenCalledWith(mockQueryClient, defaultAgent)
            expect(setFilesSelected).toHaveBeenCalledWith([])
        })
    })

    it('handleRegularNavigation ignora chat sem id e sem temp_chat_id', () => {
        const { result } = makeHook()

        const chat = {
            id: undefined,
            temp_chat_id: undefined,
            mensagens: [],
            isLoading: false
        } as unknown as IChat

        act(() => {
            result.current.handleRegularNavigation(chat)
        })

        expect(mockNavigate).not.toHaveBeenCalled()
        expect(setActiveChat).not.toHaveBeenCalled()
    })
})
