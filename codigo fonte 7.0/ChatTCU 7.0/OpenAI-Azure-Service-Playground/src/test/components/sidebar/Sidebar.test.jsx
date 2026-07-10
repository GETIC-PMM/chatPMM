import { render, fireEvent } from '../../test-utils'
import Sidebar from '../../../components/sidebar/NewSidebar'
import { PromptProvider } from '../../../context/PromptContext'
import DialogGenerico from '../../../components/dialog-generic/DialogGeneric'
import { waitFor } from '@testing-library/react'
import { AlertProvider } from '../../../context/AlertContext'
import { LocaleProvider } from 'src/context/LocaleContext'
import { AgentProvider } from 'src/context/AgentContext'
const mockNavigate = jest.fn()

jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useNavigate: () => mockNavigate
}))

jest.mock('../../../hooks/useChatNavigation', () => ({
    useChatNavigation: () => ({
        openChatUrl: jest.fn(),
        handleDefaultNavigation: jest.fn()
    })
}))

jest.mock('src/context/AgentContext', () => {
    const React = require('react')
    const AgentContext = React.createContext({
        agentId: null,
        setAgentId: jest.fn(),
        clearAgentId: jest.fn(),
        isAgentActive: false
    })
    return {
        AgentProvider: ({ children }) => (
            <AgentContext.Provider
                value={{
                    agentId: null,
                    setAgentId: jest.fn(),
                    clearAgentId: jest.fn(),
                    isAgentActive: false
                }}>
                {children}
            </AgentContext.Provider>
        ),
        useAgent: () => ({
            agentId: null,
            setAgentId: jest.fn(),
            clearAgentId: jest.fn(),
            isAgentActive: false
        })
    }
})

jest.mock('react-markdown', () => props => {
    return <>{props.children}</>
})

jest.mock('remark-gfm', () => props => {
    return <>{props.children}</>
})

const mockProfile = {
    isError: false,
    isLoading: false,
    isSuccess: true,
    perfilDev: false,
    perfilDevOrPreview: false,
    perfilPreview: false,
    refetch: jest.fn(),
    data: {
        nome: 'teste'
    }
}

describe('Sidebar', () => {
    const hideSidebar = jest.fn()
    const onChatClick = jest.fn()
    const updateChatHistory = jest.fn()
    const handleDefaultNavigation = jest.fn()

    const chatsHistory = [
        {
            id: '1',
            titulo: 'Chat 1',
            usuario: 'Usuario 1',
            mensagens: [
                {
                    conteudo: 'Mensagem 1',
                    papel: 'USER'
                },
                {
                    conteudo: 'Mensagem 2',
                    papel: 'ASSISTANT'
                }
            ],
            apagado: false,
            fixado: false,
            deleting: false,
            editing: false,
            data_criacao: new Date(),
            data_ultima_iteracao: new Date(),
            temp_chat_id: '1'
        },
        {
            id: '2',
            titulo: 'Chat 2',
            usuario: 'Usuario 2',
            mensagens: [
                {
                    conteudo: 'Mensagem 1',
                    papel: 'USER'
                },
                {
                    conteudo: 'Mensagem 2',
                    papel: 'ASSISTANT'
                }
            ],
            apagado: false,
            fixado: false,
            deleting: false,
            editing: false,
            data_criacao: new Date(),
            data_ultima_iteracao: new Date(),
            temp_chat_id: '2'
        }
    ]

    const renderWithAlertProvider = ui => {
        return render(
            <LocaleProvider>
                <PromptProvider>
                    {' '}
                    <AlertProvider>
                        <AgentProvider>{ui}</AgentProvider>
                    </AlertProvider>
                </PromptProvider>{' '}
            </LocaleProvider>
        )
    }

    it('Deve redirecionar para a rota raiz após o click no botão nova conversa', () => {
        const { user, getByTestId } = renderWithAlertProvider(
            <Sidebar
                profile={mockProfile}
                chatsHistory={chatsHistory}
                hideSidebar={hideSidebar}
                onChatClick={onChatClick}
                updateChatHistory={updateChatHistory}
                handleAppTitle={jest.fn()}
                setIsModelLocked={jest.fn()}
                setToClearImages={jest.fn()}
                setToClearLLMSettings={jest.fn()}
                setSelectedAgent={jest.fn()}
                handleDefaultNavigation={handleDefaultNavigation}
            />
        )

        const buttonNova = getByTestId('new-chat')
        expect(buttonNova).toBeInTheDocument()

        user.click(buttonNova)

        waitFor(() => expect(window.location.pathname).toEqual('/'))
    })

    it('Deve mostrar o botão de nova conversa', () => {
        const { getByTestId } = renderWithAlertProvider(
            <Sidebar
                profile={mockProfile}
                chatsHistory={chatsHistory}
                hideSidebar={hideSidebar}
                updateChatHistory={updateChatHistory}
                handleAppTitle={jest.fn()}
                setIsModelLocked={jest.fn()}
                handleDefaultNavigation={handleDefaultNavigation}
            />
        )

        const button = getByTestId('new-chat')

        expect(button).toBeInTheDocument()
    })

    it('Deve mostrar o botão de limpar todas as conversas', () => {
        const { getByTestId } = renderWithAlertProvider(
            <Sidebar
                profile={mockProfile}
                chatsHistory={chatsHistory}
                hideSidebar={hideSidebar}
                onChatClick={onChatClick}
                updateChatHistory={updateChatHistory}
                handleAppTitle={jest.fn()}
                isLoading={false}
                isSuccess={true}
                isFetching={false}
                inTeams={undefined}
                isMobile={false}
                isShow={false}
                setIsModelLocked={jest.fn()}
                handleDefaultNavigation={handleDefaultNavigation}
            />
        )

        waitFor(() => {
            const button = getByTestId('clear-all-button')
            expect(button).toBeInTheDocument()
        })
    })

    it('Deve mostrar o botão de cancelar e chamar a função onCancel ao clicar', () => {
        const onCancel = jest.fn()

        const { getByTestId } = renderWithAlertProvider(
            <DialogGenerico
                open={true}
                onClose={jest.fn()}
                titulo='Título do Diálogo'
                subtitulo='Conteúdo do Diálogo'
                icone='icone-aqui'
                onConfirm={jest.fn()}
                onCancel={onCancel}
                confirmText='Confirmar'
                cancelText='Cancelar'
            />
        )

        const cancelButton = getByTestId('cancel-clear-all-button')
        fireEvent.click(cancelButton)

        expect(cancelButton).toBeInTheDocument()
        expect(cancelButton).toHaveTextContent('Cancelar')
        expect(onCancel).toHaveBeenCalledTimes(1)
    })

    it('Deve mostrar o botão de confirmar limpar todas as conversas na modal', () => {
        const { user, getByTestId } = renderWithAlertProvider(
            <Sidebar
                profile={mockProfile}
                chatsHistory={chatsHistory}
                hideSidebar={hideSidebar}
                onChatClick={onChatClick}
                updateChatHistory={updateChatHistory}
                handleAppTitle={jest.fn()}
                isLoading={false}
                isSuccess={true}
                isFetching={false}
                inTeams={undefined}
                isMobile={false}
                isShow={false}
                setIsModelLocked={jest.fn()}
                handleDefaultNavigation={handleDefaultNavigation}
            />
        )

        waitFor(() => {
            const button = getByTestId('clear-all-button')
            user.click(button)
        })

        waitFor(() => {
            const button = getByTestId('confirm-clear-all-button')
            expect(button).toBeInTheDocument()
        })
    })
})
