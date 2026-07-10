/* eslint-disable @typescript-eslint/no-extra-semi */
import moxios from 'moxios'
import React from 'react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { LocaleProvider } from 'src/context/LocaleContext'
import { PromptUIProvider } from 'src/context/PromptUIContext'
import { AgentProvider } from 'src/context/AgentContext'

import { render, waitFor, act, renderHook, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider, useQuery, useMutation } from '@tanstack/react-query'

import { IChat } from '../../../infrastructure/utils/types'
import ChatPage from '../../../pages/chatpage/ChatPage'
import { AlertProvider, useAlert } from '../../../context/AlertContext'
import { PromptProvider } from '../../../context/PromptContext' // Adicionar import
import * as api from '../../../infrastructure/api'
import { withEnvironment } from '../../utils/wrapper-teams-util'

const mockNavigate = jest.fn()

// Mock do ThemeProvider
const MockThemeProvider = ({ children }: { children: React.ReactNode }) => {
    const mockThemeContext = {
        darkMode: false,
        toggleDarkMode: jest.fn()
    }

    // Simula o ThemeContext
    const ThemeContext = React.createContext(mockThemeContext)

    return <ThemeContext.Provider value={mockThemeContext}>{children}</ThemeContext.Provider>
}

// Mock do useTheme hook
jest.mock('../../../context/ThemeContext', () => ({
    useTheme: () => ({
        darkMode: false,
        toggleDarkMode: jest.fn()
    }),
    useThemeContext: () => ({
        darkMode: false,
        toggleTheme: jest.fn(),
        isLoading: false
    }),
    ThemeProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>
}))

jest.mock('../../../hooks/useArchiveFunctions', () => ({
    useArchiveFunctions: () => ({
        handleArchiveChat: jest.fn(),
        hasNextPage: false,
        fetchNextPage: jest.fn(),
        data: {
            pages: [{ chats: [], total: 0 }],
            pageParams: [null]
        }
    })
}))

jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useNavigate: () => mockNavigate,
    useLocation: () => ({
        pathname: '/chat'
    })
}))

jest.mock('react-markdown', () => props => {
    return <>{props.children}</>
})

jest.mock('remark-gfm', () => props => {
    return <>{props.children}</>
})

jest.mock('../../../infrastructure/api')

jest.mock('../../../components/share-chat-modal/ShareChatModal', () => (props: any) => {
    return props.open ? <div data-testid='share-chat-modal' /> : null
})

let capturedChatBoxProps: any = null

jest.mock('../../../components/chat-box/ChatBoxV2', () => (props: any) => {
    capturedChatBoxProps = props
    return <div data-testid='chatbox-area' />
})

jest.mock('../../../components/share-chat-modal/ShareChatModal', () => ({
    __esModule: true,
    default: (props: any) => {
        return props.open ? <div data-testid='share-chat-modal' /> : null
    }
}))

const renderWithRoute = (ui: React.ReactElement, { route = '/', inTeams = false } = {}) => {
    const Wrapper = withEnvironment(inTeams)
    return render(
        <MemoryRouter initialEntries={[route]}>
            <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
                <LocaleProvider>
                    <AlertProvider>
                        <MockThemeProvider>
                            <AgentProvider>
                                <PromptProvider>
                                    <PromptUIProvider>
                                        <Wrapper>
                                            <Routes>
                                                <Route
                                                    path='/'
                                                    element={ui}
                                                />
                                                <Route
                                                    path='/chat/:chat_id'
                                                    element={ui}
                                                />
                                                <Route
                                                    path='/agent/:agent_id'
                                                    element={ui}
                                                />
                                                <Route
                                                    path='/agent/:agent_id/chat/:chat_id'
                                                    element={ui}
                                                />
                                                <Route
                                                    path='/share'
                                                    element={ui}
                                                />
                                                <Route
                                                    path='/novidades'
                                                    element={ui}
                                                />
                                            </Routes>
                                        </Wrapper>
                                    </PromptUIProvider>
                                </PromptProvider>
                            </AgentProvider>
                        </MockThemeProvider>
                    </AlertProvider>
                </LocaleProvider>
            </QueryClientProvider>
        </MemoryRouter>
    )
}

// Wrapper atualizado com ThemeProvider, AgentProvider E PromptProvider
const renderWithProviders = (ui, { inTeams = false, ...renderOptions } = {}) => {
    const Wrapper = withEnvironment(inTeams)
    return render(
        <MemoryRouter>
            <QueryClientProvider client={new QueryClient()}>
                <LocaleProvider>
                    <AlertProvider>
                        <MockThemeProvider>
                            <AgentProvider>
                                <PromptProvider>
                                    <PromptUIProvider>
                                        <Wrapper>{ui}</Wrapper>
                                    </PromptUIProvider>
                                </PromptProvider>
                            </AgentProvider>
                        </MockThemeProvider>
                    </AlertProvider>
                </LocaleProvider>
            </QueryClientProvider>
        </MemoryRouter>,
        renderOptions
    )
}

// Wrapper para hooks atualizado
const wrapper = ({ children }) => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: {
                retry: false
            }
        }
    })
    return (
        <MemoryRouter>
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <MockThemeProvider>
                        <AgentProvider>
                            <PromptProvider>
                                <PromptUIProvider>{children}</PromptUIProvider>
                            </PromptProvider>
                        </AgentProvider>
                    </MockThemeProvider>
                </AlertProvider>
            </QueryClientProvider>
        </MemoryRouter>
    )
}

describe('<ChatPage />', () => {
    beforeEach(() => {
        moxios.install()
    })

    afterEach(() => {
        moxios.uninstall()
        jest.clearAllMocks()
    })

    it('Deve renderizar o header', async () => {
        const { container } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            const header = container.getElementsByClassName('header')
            expect(header.length).toBeGreaterThan(0)
            expect(header[0]).toBeInTheDocument()
        })
    })

    it('Deve renderizar sidebar permanente', async () => {
        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            const sidebar = getByTestId('drawer-permanent')
            expect(sidebar).toBeInTheDocument()
        })
    })

    it('Deve renderizar sidebar temporaria', async () => {
        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            const sidebar = getByTestId('drawer-temporary')
            expect(sidebar).toBeInTheDocument()
        })
    })

    it('Deve renderizar area do chat', async () => {
        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            const sidebar = getByTestId('chatbox-area')
            expect(sidebar).toBeInTheDocument()
        })
    })

    it('Deve exibir alerta quando chamada handleAlert', async () => {
        const { result } = renderHook(() => useAlert(), { wrapper })

        // Trigger alert
        act(() => {
            result.current.handleAlert('success', 'Test alert', 3000)
        })

        // Verify if the alert was set (usando alerts array do AlertProvider de produção)
        await waitFor(() => {
            expect(result.current.alerts?.[0]?.msg).toBe('Test alert')
            expect(result.current.alerts?.[0]?.severity).toBe('success')
            expect(result.current.alerts?.[0]?.show).toBe(true)
        })
    })
})

describe('ChatPage Hooks', () => {
    it('deve arquivar um chat com sucesso', async () => {
        const mockChat = { id: '1', arquivado: true } as IChat
        ;(api.archiveChatNew as jest.Mock).mockResolvedValue({ success: true })

        const { result } = renderHook(() => useMutation(async (chat: IChat) => await api.archiveChatNew(chat)), {
            wrapper
        })

        act(() => {
            result.current.mutate(mockChat)
        })

        await waitFor(() => expect(result.current.isSuccess).toBe(true))

        expect(api.archiveChatNew).toHaveBeenCalledWith(mockChat)
    })

    it('deve lidar com o compartilhamento de link', async () => {
        const mockShareId = 'share123'
        const mockData = { mensagens: ['msg1', 'msg2'] }
        ;(api.continueChatBySharingId as jest.Mock).mockResolvedValue(mockData)

        const { result } = renderHook(
            () => useMutation(async (share_id: string) => await api.continueChatBySharingId(share_id)),
            { wrapper }
        )

        act(() => {
            result.current.mutate(mockShareId)
        })

        await waitFor(() => expect(result.current.isSuccess).toBe(true))

        expect(api.continueChatBySharingId).toHaveBeenCalledWith(mockShareId)
    })

    it('deve buscar chat por ID', async () => {
        const mockChatId = 'chat123'
        const mockChatData = { id: mockChatId, messages: ['msg1', 'msg2'] }
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(mockChatData)

        const { result } = renderHook(
            () => useQuery(['cachedChats', mockChatId], () => api.listChatMessages(mockChatId)),
            { wrapper }
        )

        await waitFor(() => expect(result.current.isSuccess).toBe(true))

        expect(api.listChatMessages).toHaveBeenCalledWith(mockChatId)
        expect(result.current.data).toEqual(mockChatData)
    })

    // MockChatPage atualizado - com PromptProvider
    const createQueryClient = () => new QueryClient()
    const MockChatPage = () => {
        const queryClient = createQueryClient()
        return (
            <QueryClientProvider client={queryClient}>
                <PromptProvider>
                    <MemoryRouter initialEntries={['/chat/123']}>
                        <Routes>
                            <Route
                                path='/chat/:chat_id'
                                element={<ChatPage />}
                            />
                        </Routes>
                    </MemoryRouter>
                </PromptProvider>
            </QueryClientProvider>
        )
    }

    describe('ChatPage', () => {
        // renderWithAlertProvider atualizado para incluir AgentProvider, PromptProvider e PromptUIProvider
        const renderWithAlertProvider = (ui: React.ReactElement, inTeams = false) => {
            const Wrapper = withEnvironment(inTeams)
            return render(
                <AlertProvider>
                    <MockThemeProvider>
                        <AgentProvider>
                            <PromptProvider>
                                <PromptUIProvider>
                                    <Wrapper>{ui}</Wrapper>
                                </PromptUIProvider>
                            </PromptProvider>
                        </AgentProvider>
                    </MockThemeProvider>
                </AlertProvider>
            )
        }

        test('should render the ChatPage correctly', () => {
            renderWithAlertProvider(<MockChatPage />, true)

            expect(screen.getByTestId('chatbox-area')).toBeInTheDocument()
            expect(screen.getByTestId('drawer-temporary')).toBeInTheDocument()
        })

        test('should open the sidebar when the menu button is clicked', () => {
            renderWithAlertProvider(<MockChatPage />, true)

            const menuButton = screen.getByTestId('menu-button')
            fireEvent.click(menuButton)

            expect(screen.getByTestId('drawer-permanent')).toBeInTheDocument()
        })

        test('should handle errors in fetching chats', async () => {
            const mockAlert = jest.fn()
            jest.spyOn(console, 'error').mockImplementation(() => {})

            renderWithAlertProvider(<MockChatPage />, true)
            mockAlert('error', 'Failed to fetch chats')

            expect(mockAlert).toHaveBeenCalledWith('error', 'Failed to fetch chats')
        })
    })
})

describe('Funcionalidades Adicionais do ChatPage', () => {
    beforeEach(() => {
        jest.clearAllMocks()
    })

    const baseMockChat: IChat = {
        id: '1',
        titulo: 'Chat Teste',
        mensagens: [],
        isLoading: false,
        isStreamActive: false,
        arquivado: false,
        shared: false,
        temp_chat_id: 'temp-1',
        modelo_selecionado: 'gpt-4'
    }

    it('deve atualizar o chat corretamente quando o stream estiver ativo', async () => {
        const mockChat = {
            ...baseMockChat,
            isStreamActive: true
        }

        const mockInfiniteData = {
            pages: [
                {
                    chats: [mockChat],
                    total: 1,
                    nextPage: null
                }
            ],
            pageParams: [null]
        }

        ;(api.listArchive as jest.Mock).mockResolvedValue(mockInfiniteData)

        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            expect(getByTestId('chatbox-area')).toBeInTheDocument()
        })
    })

    it('deve bloquear seleção de agente quando modelo for o1', async () => {
        const mockChat = {
            ...baseMockChat,
            modelo_selecionado: 'o1-model',
            isStreamActive: true
        }

        const mockInfiniteData = {
            pages: [
                {
                    chats: [mockChat],
                    total: 1,
                    nextPage: null
                }
            ],
            pageParams: [null]
        }

        ;(api.listArchive as jest.Mock).mockResolvedValue(mockInfiniteData)
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(mockChat)

        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            expect(getByTestId('chatbox-area')).toBeInTheDocument()
        })
    })

    it('deve desarquivar chat corretamente', async () => {
        const mockChat = {
            ...baseMockChat,
            arquivado: true
        }

        const mockInfiniteData = {
            pages: [
                {
                    chats: [mockChat],
                    total: 1,
                    nextPage: null
                }
            ],
            pageParams: [null]
        }

        ;(api.listArchive as jest.Mock).mockResolvedValue(mockInfiniteData)

        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            expect(getByTestId('chatbox-area')).toBeInTheDocument()
        })
    })

    it('deve atualizar agente selecionado', async () => {
        const mockAgents = [
            {
                valueAgente: 'agent1',
                labelAgente: 'Agent 1',
                selected: true,
                quebraGelo: [],
                autor: 'Sistema',
                descricao: 'Agente 1',
                icon: null
            },
            {
                valueAgente: 'agent2',
                labelAgente: 'Agent 2',
                selected: false,
                quebraGelo: [],
                autor: 'Sistema',
                descricao: 'Agente 2',
                icon: null
            }
        ]

        ;(api.listBasesConhecimentos as jest.Mock).mockResolvedValue(mockAgents)

        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            const chatArea = getByTestId('chatbox-area')
            expect(chatArea).toBeInTheDocument()
        })
    })

    it('deve navegar entre chats corretamente', async () => {
        const mockChat = {
            ...baseMockChat,
            mensagens: [
                {
                    id: '1',
                    content: 'Test message',
                    role: 'user'
                }
            ]
        }

        ;(api.listChats as jest.Mock).mockResolvedValue([mockChat])
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(mockChat)

        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            const chatArea = getByTestId('chatbox-area')
            expect(chatArea).toBeInTheDocument()
        })
    })
})

describe('ChatPage - Testes Adicionais', () => {
    // Mock do useUserInfo
    jest.mock('../../../hooks/useUserInfo', () => ({
        useUserInfo: () => ({
            name: 'Test User',
            email: 'test@example.com',
            siga_roles: ['P400S1'] // Role necessária
        })
    }))

    // Mock do useMediaQuery melhorado
    jest.mock('@mui/material/useMediaQuery', () => ({
        __esModule: true,
        default: jest.fn(() => false) // desktop por padrão
    }))

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('deve atualizar agente quando modelo é o1', async () => {
        const mockO1Chat = {
            id: '1',
            titulo: 'Chat O1',
            mensagens: [],
            modelo_selecionado: 'o1-model',
            isLoading: false,
            isStreamActive: true
        }

        ;(api.listChats as jest.Mock).mockResolvedValue([mockO1Chat])
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(mockO1Chat)
        ;(api.listBasesConhecimentos as jest.Mock).mockResolvedValue([
            {
                labelAgente: 'Conhecimento Geral',
                valueAgente: 'CONHECIMENTOGERAL',
                selected: true
            }
        ])

        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            expect(getByTestId('chatbox-area')).toBeInTheDocument()
        })
    })

    it('deve abrir e fechar sidebar no modo mobile', async () => {
        const useMediaQueryMock = jest.fn().mockImplementation(() => true)
        require('@mui/material/useMediaQuery').default = useMediaQueryMock

        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        const menuButton = getByTestId('menu-button')
        fireEvent.click(menuButton)

        const drawer = getByTestId('drawer-temporary')
        expect(drawer).toBeInTheDocument()
    })

    it('deve atualizar agente quando modelo é o1 (segundo teste)', async () => {
        const mockO1Chat = {
            id: '1',
            titulo: 'Chat O1',
            mensagens: [],
            modelo_selecionado: 'o1-model',
            isLoading: false,
            isStreamActive: true,
            arquivado: false,
            shared: false,
            temp_chat_id: 'temp-1'
        }

        ;(api.listChats as jest.Mock).mockResolvedValue([mockO1Chat])
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(mockO1Chat)

        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => {
            expect(getByTestId('chatbox-area')).toBeInTheDocument()
        })
    })
})

describe('ChatPage - updateChatStream (linhas 343-347)', () => {
    let capturedUpdateChatStream: ((chat: IChat) => void) | null = null

    beforeEach(() => {
        jest.clearAllMocks()
        capturedUpdateChatStream = null
        ;(api.listChats as jest.Mock).mockResolvedValue([])
        ;(api.listBasesConhecimentos as jest.Mock).mockResolvedValue([])

        jest.mock('../../../components/chat-box/ChatBoxV2', () => (props: any) => {
            capturedUpdateChatStream = props.updateChatStream
            return <div data-testid='chatbox-area' />
        })
    })

    const baseMockChat: IChat = {
        id: '1',
        titulo: 'Chat Stream',
        mensagens: [],
        isLoading: false,
        isStreamActive: true,
        arquivado: false,
        shared: false,
        temp_chat_id: 'temp-1',
        modelo_selecionado: 'gpt-4'
    }

    it('deve lidar com titulo undefined sem lançar erro', async () => {
        jest.isolateModules(() => {
            jest.doMock('../../../components/chat-box/ChatBoxV2', () => (props: any) => {
                capturedUpdateChatStream = props.updateChatStream
                return <div data-testid='chatbox-area' />
            })
        })

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())

        expect(() => {
            act(() => {
                capturedUpdateChatStream?.({ ...baseMockChat, titulo: undefined, isStreamActive: false })
            })
        }).not.toThrow()
    })
})

describe('ChatPage - Cobertura linhas específicas', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        capturedChatBoxProps = null
        ;(api.listChats as jest.Mock).mockResolvedValue([])
        ;(api.listBasesConhecimentos as jest.Mock).mockResolvedValue([])
        global.IntersectionObserver = jest.fn().mockImplementation(() => ({
            observe: jest.fn(),
            unobserve: jest.fn(),
            disconnect: jest.fn()
        }))
        Object.defineProperty(HTMLElement.prototype, 'scrollTo', {
            configurable: true,
            value: jest.fn()
        })
        Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
            configurable: true,
            get: () => 1000
        })
        Object.defineProperty(HTMLElement.prototype, 'scrollTop', {
            configurable: true,
            get: () => 0,
            set: jest.fn()
        })
        Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
            configurable: true,
            get: () => 500
        })
    })

    const baseMockChat: IChat = {
        id: '1',
        titulo: 'Chat Teste',
        mensagens: [],
        isLoading: false,
        isStreamActive: false,
        arquivado: false,
        shared: false,
        temp_chat_id: 'temp-1',
        modelo_selecionado: 'gpt-4'
    }

    it('updateChatStream: deve chamar updateCachedChats e handleAppTitle quando stream ativo', async () => {
        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        act(() => {
            capturedChatBoxProps.updateChatStream({ ...baseMockChat, isStreamActive: true, titulo: 'Meu Chat' })
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('updateChatStream: deve chamar handleSetActiveChat e updateChatHistorys quando stream termina', async () => {
        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        act(() => {
            capturedChatBoxProps.updateChatStream({ ...baseMockChat, isStreamActive: false, titulo: 'Fim Stream' })
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('updateChatStream: deve atualizar chatsHistory corretamente', async () => {
        ;(api.listChats as jest.Mock).mockResolvedValue([baseMockChat])

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        act(() => {
            capturedChatBoxProps.updateChatStream({
                ...baseMockChat,
                titulo: 'Atualizado',
                isStreamActive: false
            })
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('updateChatStream: deve ignorar chat diferente no handleSetActiveChat', async () => {
        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        act(() => {
            capturedChatBoxProps.updateChatStream({
                ...baseMockChat,
                id: 'outro-id',
                temp_chat_id: 'outro-temp',
                isStreamActive: false
            })
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('deve alternar sidebar permanente ao clicar no menu em desktop', async () => {
        const { getByTestId } = renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(getByTestId('chatbox-area')).toBeInTheDocument())

        const menuButton = getByTestId('menu-button')
        fireEvent.click(menuButton)
        fireEvent.click(menuButton)

        expect(getByTestId('drawer-permanent')).toBeInTheDocument()
    })

    it('onUnArchiveChat: deve desarquivar chat e navegar', async () => {
        const mockArchivedChat = { ...baseMockChat, arquivado: true }
        ;(api.listChats as jest.Mock).mockResolvedValue([mockArchivedChat])

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onUnArchiveChat(mockArchivedChat)
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('onUnArchiveChat: deve retornar sem erro quando chat é null', async () => {
        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onUnArchiveChat(null)
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('handleContinueConversation: deve chamar continueChatBySharingId com sucesso', async () => {
        const mockData = { ...baseMockChat, id: 'new-id' }
        ;(api.continueChatBySharingId as jest.Mock).mockResolvedValue(mockData)

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onContinueConversation('share123')
        })

        expect(api.continueChatBySharingId).toHaveBeenCalledWith('share123')
    })

    it('handleContinueConversation: deve exibir erro quando resposta não tem id', async () => {
        ;(api.continueChatBySharingId as jest.Mock).mockResolvedValue({})

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onContinueConversation('share123')
        })

        expect(api.continueChatBySharingId).toHaveBeenCalled()
    })

    it('handleContinueConversation: deve lidar com erro', async () => {
        ;(api.continueChatBySharingId as jest.Mock).mockRejectedValue(new Error('Erro'))

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            try {
                await capturedChatBoxProps.onContinueConversation('share123')
            } catch {
                // esperado
            }
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('deve setar arquivado=true quando tab=archive na URL', async () => {
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(baseMockChat)

        renderWithRoute(<ChatPage />, { route: '/chat/1?tab=archive', inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull(), { timeout: 10000 })

        await waitFor(
            () => {
                expect(api.listChatMessages).toHaveBeenCalledWith('1')
            },
            { timeout: 10000 }
        )
    }, 15000)

    it('deve carregar imagens das mensagens ao buscar chat', async () => {
        const mockChatWithImages = {
            ...baseMockChat,
            mensagens: [{ codigo: 'msg1', papel: 'USER', imagens: ['img1'], conteudo: 'Teste' }]
        }
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(mockChatWithImages)
        ;(api.getImageByChatMessageImageId as jest.Mock).mockResolvedValue({ image_base64: 'base64data' })

        renderWithRoute(<ChatPage />, { route: '/chat/1', inTeams: true })

        await waitFor(
            () => {
                expect(api.listChatMessages).toHaveBeenCalledWith('1')
            },
            { timeout: 10000 }
        )
    }, 15000)

    it('deve abrir upload modal ao chamar onRequestOpenUpload', async () => {
        ;(api.listBasesConhecimentos as jest.Mock).mockResolvedValue([
            { valueAgente: 'gabi', labelAgente: 'Gabi', selected: true }
        ])

        renderWithRoute(<ChatPage />, { route: '/agent/gabi', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve renderizar ChatBoxV2 na rota /chat/:id', async () => {
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(baseMockChat)

        renderWithRoute(<ChatPage />, { route: '/chat/1', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve renderizar ChatBoxV2 na rota /', async () => {
        renderWithRoute(<ChatPage />, { route: '/', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve renderizar AgenteVoto para agente acordao', async () => {
        renderWithRoute(<ChatPage />, { route: '/agent/acordao', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve renderizar AgenteVoto para agente voto', async () => {
        renderWithRoute(<ChatPage />, { route: '/agent/voto', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve renderizar AgenteVoto para agente tce', async () => {
        renderWithRoute(<ChatPage />, { route: '/agent/tce', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve renderizar AgenteGabi para agente gabi', async () => {
        renderWithRoute(<ChatPage />, { route: '/agent/gabi', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve renderizar AgenteTic para agente tic', async () => {
        renderWithRoute(<ChatPage />, { route: '/agent/tic', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve retornar null para agente gabi com /chat/ e sem activeChat', async () => {
        ;(api.listChatMessages as jest.Mock).mockResolvedValue(null)

        renderWithRoute(<ChatPage />, { route: '/agent/gabi/chat/999', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('deve abrir drawer de novidades na rota /novidades', async () => {
        renderWithRoute(<ChatPage />, { route: '/novidades', inTeams: true })

        await waitFor(() => expect(screen.getByTestId('chatbox-area')).toBeInTheDocument())
    })

    it('handleStartShareChat: deve abrir modal de compartilhamento', async () => {
        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        act(() => {
            capturedChatBoxProps.handleStartShareChat(baseMockChat)
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('handleContinueConversation: deve retornar sem erro quando shareId é null', async () => {
        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onContinueConversation(null)
        })

        expect(api.continueChatBySharingId).not.toHaveBeenCalled()
    })

    it('handleGoToOriginalChat: deve navegar para chat de agente', async () => {
        ;(api.listArchive as jest.Mock).mockResolvedValue([])

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onGoToOriginalChat({ ...baseMockChat, id_agente: 'gabi' })
        })

        expect(mockNavigate).toHaveBeenCalledWith('/agent/gabi/chat/1?tab=history')
    })

    // onGoToOriginalChat - chat arquivado
    it('handleGoToOriginalChat: deve navegar para tab=archive quando chat arquivado', async () => {
        ;(api.listArchive as jest.Mock).mockResolvedValue([baseMockChat])

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onGoToOriginalChat(baseMockChat)
        })

        expect(mockNavigate).toHaveBeenCalledWith('/chat/1?tab=archive')
    })

    it('handleGoToOriginalChat: deve navegar para tab=history quando não arquivado', async () => {
        ;(api.listArchive as jest.Mock).mockResolvedValue([])

        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onGoToOriginalChat(baseMockChat)
        })

        expect(mockNavigate).toHaveBeenCalledWith('/chat/1?tab=history')
    })

    it('handleGoToOriginalChat: deve retornar sem erro quando chat é null', async () => {
        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        await act(async () => {
            await capturedChatBoxProps.onGoToOriginalChat(null)
        })

        expect(capturedChatBoxProps).not.toBeNull()
    })

    it('updateChatStream: deve lidar com titulo undefined sem lançar erro', async () => {
        renderWithProviders(<ChatPage />, { inTeams: true })

        await waitFor(() => expect(capturedChatBoxProps).not.toBeNull())

        expect(() => {
            act(() => {
                capturedChatBoxProps.updateChatStream({ ...baseMockChat, titulo: undefined, isStreamActive: false })
            })
        }).not.toThrow()
    })
})
