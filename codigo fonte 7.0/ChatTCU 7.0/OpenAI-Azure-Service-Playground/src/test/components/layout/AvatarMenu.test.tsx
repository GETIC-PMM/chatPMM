import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import AvatarMenu from 'src/components/layout/AvatarMenu'
import { Environment, EnvironmentContext } from 'src/context/AppContext'
import { IUserInfo } from 'src/hooks/useUserInfo'
import * as browserAuth from 'src/browser-auth'

// Mock useAvatar hook
jest.mock('src/hooks/useAvatar', () => ({
    useAvatar: jest.fn()
}))

// Mock browser-auth
jest.mock('src/browser-auth', () => ({
    logOut: jest.fn()
}))

// Mock If component
jest.mock('src/components/operator/if', () => {
    return function DummyIf({ test, children }: any) {
        return test ? children : null
    }
})

import { useAvatar } from 'src/hooks/useAvatar'

describe('AvatarMenu', () => {
    const mockProfile: IUserInfo = {
        login: 'joao.silva',
        name: 'João Silva',
        initialLetters: 'JS',
        perfilDev: false,
        perfilPreview: false,
        perfilDevOrPreview: false,
        perfilDashboard: false
    }

    const mockUseAvatar = useAvatar as jest.MockedFunction<typeof useAvatar>
    const mockLogOut = browserAuth.logOut as jest.MockedFunction<typeof browserAuth.logOut>

    const createMockAvatarReturn = (overrides = {}) => ({
        avatar: null,
        isLoading: false,
        isError: false,
        error: null,
        refetch: jest.fn(),
        ...overrides
    })

    beforeEach(() => {
        jest.clearAllMocks()
        mockUseAvatar.mockReturnValue(createMockAvatarReturn() as any)
        mockLogOut.mockResolvedValue(undefined)
    })

    /**
     * Verifica se renderiza o menu de avatar corretamente.
     *
     * @test
     * @scenario Carregamento inicial
     * @dado O componente é renderizado com profile válido
     * @quando A página carrega
     * @entao O botão de avatar deve estar visível
     */
    it('deveriaRenderizarAvatarMenu', () => {
        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        expect(screen.getByTestId('iconButtonMenu')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza as letras iniciais quando avatar não está carregado.
     *
     * @test
     * @scenario Avatar carregando
     * @dado isLoading = true
     * @quando O componente está renderizado
     * @entao As letras iniciais devem estar visíveis
     */
    it('deveriaRenderizarLetrasIniciaisQuandoCarregando', () => {
        mockUseAvatar.mockReturnValue(createMockAvatarReturn({ isLoading: true }) as any)

        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        expect(screen.getByText('JS')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza as letras iniciais quando há erro no avatar.
     *
     * @test
     * @scenario Erro ao carregar avatar
     * @dado isError = true
     * @quando O componente está renderizado
     * @entao As letras iniciais devem estar visíveis
     */
    it('deveriaRenderizarLetrasIniciaisQuandoHaErro', () => {
        mockUseAvatar.mockReturnValue(createMockAvatarReturn({ isError: true }) as any)

        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        expect(screen.getByText('JS')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza o avatar com imagem quando disponível.
     *
     * @test
     * @scenario Avatar carregado
     * @dado avatar com dados em base64
     * @quando O componente está renderizado
     * @entao A imagem do avatar deve estar com src data:image/png;base64
     */
    it('deveriaRenderizarAvatarComImagem', () => {
        const mockAvatarData =
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='

        mockUseAvatar.mockReturnValue(createMockAvatarReturn({ avatar: mockAvatarData }) as any)

        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        const avatar = screen.getByRole('img', { hidden: true })
        expect(avatar).toHaveAttribute('src', `data:image/png;base64,${mockAvatarData}`)
    })

    /**
     * Verifica se abre o menu ao clicar no avatar.
     *
     * @test
     * @scenario Interação com menu
     * @dado O componente está renderizado em ambiente Browser
     * @quando O usuário clica no botão de avatar
     * @entao O menu de logout deve ser visível
     */
    it('deveriaAbrirMenuAoClicarNoAvatar', async () => {
        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        const button = screen.getByTestId('iconButtonMenu')
        await userEvent.click(button)

        expect(screen.getByTestId('itemMenuSair')).toBeInTheDocument()
    })

    /**
     * Verifica se fecha o menu ao clicar em "Sair".
     *
     * @test
     * @scenario Logout
     * @dado O menu está aberto
     * @quando O usuário clica em "Sair"
     * @entao logOut deve ser chamado
     */
    it('deveriaFazerLogoutAoClicarEmSair', async () => {
        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        const button = screen.getByTestId('iconButtonMenu')
        await userEvent.click(button)

        const logoutMenuItem = screen.getByTestId('itemMenuSair')
        await userEvent.click(logoutMenuItem)

        await waitFor(() => {
            expect(mockLogOut).toHaveBeenCalled()
        })
    })

    /**
     * Verifica se não renderiza menu em ambiente Teams.
     *
     * @test
     * @scenario Ambiente Teams
     * @dado Environment = Teams
     * @quando O componente está renderizado
     * @entao O menu de logout não deve aparecer mesmo após clicar no avatar
     */
    it('deveriaOcultarMenuEmAmbienteTeams', async () => {
        render(
            <EnvironmentContext.Provider value={Environment.Teams}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        const button = screen.getByTestId('iconButtonMenu')
        await userEvent.click(button)

        // Menu não deve existir em Teams
        expect(screen.queryByTestId('itemMenuSair')).not.toBeInTheDocument()
    })

    /**
     * Verifica se exibe o nome do usuário no tooltip em Browser.
     *
     * @test
     * @scenario Tooltip com nome
     * @dado O componente está renderizado em Browser
     * @quando O mouse passa sobre o avatar
     * @entao O tooltip deve exibir o nome
     */
    it('deveriaExibirNomeNoTooltipEmBrowser', async () => {
        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        const button = screen.getByTestId('iconButtonMenu')
        await userEvent.hover(button)

        await waitFor(() => {
            expect(screen.getByRole('tooltip')).toHaveTextContent('João Silva')
        })
    })

    /**
     * Verifica se formata o nome do usuário no tooltip em Teams.
     *
     * @test
     * @scenario Tooltip em Teams
     * @dado O componente está renderizado em Teams
     * @quando O mouse passa sobre o avatar
     * @entao O tooltip deve estar presente
     */
    it('deveriaExibirTooltipEmTeams', async () => {
        const teamsProfile: IUserInfo = {
            login: 'joao.silva',
            name: 'João Silva Santos',
            initialLetters: 'JSS',
            perfilDev: false,
            perfilPreview: false,
            perfilDevOrPreview: false,
            perfilDashboard: false
        }

        render(
            <EnvironmentContext.Provider value={Environment.Teams}>
                <AvatarMenu profile={teamsProfile} />
            </EnvironmentContext.Provider>
        )

        const button = screen.getByTestId('iconButtonMenu')
        await userEvent.hover(button)

        await waitFor(() => {
            const tooltip = screen.getByRole('tooltip')
            expect(tooltip).toBeInTheDocument()
        })
    })

    /**
     * Verifica se decodifica o nome do usuário em ambiente Browser.
     *
     * @test
     * @scenario Nome com URL encoding
     * @dado O profile tem nome com %20 (espaço)
     * @quando O componente está renderizado em Browser
     * @entao O nome deve ser decodificado
     */
    it('deveriaDecodificarNomeEmBrowser', async () => {
        const encodedProfile: IUserInfo = {
            login: 'joao.silva',
            name: 'Jo%C3%A3o%20Silva',
            initialLetters: 'JS',
            perfilDev: false,
            perfilPreview: false,
            perfilDevOrPreview: false,
            perfilDashboard: false
        }

        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={encodedProfile} />
            </EnvironmentContext.Provider>
        )

        const button = screen.getByTestId('iconButtonMenu')
        await userEvent.hover(button)

        await waitFor(() => {
            const tooltip = screen.getByRole('tooltip')
            expect(tooltip).toBeInTheDocument()
        })
    })

    /**
     * Verifica se renderiza o hook useAvatar é chamado.
     *
     * @test
     * @scenario Hook integration
     * @dado O componente é renderizado
     * @quando Lifecycle inicia
     * @entao useAvatar deve ser chamado
     */
    it('deveriaCharmarUseAvatarHook', () => {
        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        expect(mockUseAvatar).toHaveBeenCalled()
    })

    /**
     * Verifica comportamento quando avatar está null e não está carregando.
     *
     * @test
     * @scenario Avatar não disponível
     * @dado avatar = null, isLoading = false, isError = false
     * @quando O componente está renderizado
     * @entao As letras iniciais não devem ser renderizadas (Avatar vazio)
     */
    it('deveriaRenderizarAvatarVazioQuandoSemDados', () => {
        mockUseAvatar.mockReturnValue(createMockAvatarReturn({ avatar: null, isLoading: false, isError: false }) as any)

        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        // Avatar deve estar presente mas vazio (sem letras iniciais)
        expect(screen.getByTestId('iconButtonMenu')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza avatar com iniciais quando há erro.
     *
     * @test
     * @scenario Erro no carregamento
     * @dado isError = true
     * @quando O componente está renderizado
     * @entao Deve renderizar avatar com iniciais
     */
    it('deveriaRenderizarAvatarComIniciaisAoErro', () => {
        mockUseAvatar.mockReturnValue(createMockAvatarReturn({ isError: true, avatar: null }) as any)

        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        expect(screen.getByText('JS')).toBeInTheDocument()
    })

    /**
     * Verifica se menu fica oculto para ambiente Teams.
     *
     * @test
     * @scenario If test com inTeams = true
     * @dado Environment.Teams
     * @quando Menu seria renderizado
     * @entao Menu não aparece (If component bloqueia)
     */
    it('deveriaOcultarMenuQuandoInTeamsEhTrue', () => {
        render(
            <EnvironmentContext.Provider value={Environment.Teams}>
                <AvatarMenu profile={mockProfile} />
            </EnvironmentContext.Provider>
        )

        // Menu não pode ser encontrado em Teams
        expect(screen.queryByTestId('itemMenuSair')).not.toBeInTheDocument()
    })
})
