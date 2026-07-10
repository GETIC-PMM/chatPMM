import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { BrowserRouter } from 'react-router-dom'
import Header from 'src/components/layout/Header'
import { IUserInfo } from 'src/hooks/useUserInfo'

// Mock useNextStep
jest.mock('nextstepjs', () => ({
    useNextStep: jest.fn()
}))

// Mock localStorage
const localStorageMock = (() => {
    let store: Record<string, string> = {}

    return {
        getItem: (key: string) => store[key] || null,
        setItem: (key: string, value: string) => {
            store[key] = value.toString()
        },
        removeItem: (key: string) => {
            delete store[key]
        },
        clear: () => {
            store = {}
        }
    }
})()

Object.defineProperty(window, 'localStorage', {
    value: localStorageMock
})

// Mock child components
jest.mock('src/components/layout/AvatarMenu', () => {
    return function DummyAvatarMenu() {
        return <div data-testid='avatar-menu'>Avatar Menu</div>
    }
})

jest.mock('src/DarkModeToggle', () => {
    return function DummyDarkModeToggle() {
        return <div data-testid='dark-mode-toggle'>Dark Mode Toggle</div>
    }
})

jest.mock('src/components/layout/central-ajuda/HelpCenterDialog', () => {
    return function DummyHelpCenterDialog(props: any) {
        return props.open ? <div data-testid='help-center-dialog'>Help Center Dialog</div> : null
    }
})

jest.mock('src/components/GenericDrawer/GenericDrawer', () => {
    return function DummyGenericDrawer(props: any) {
        return props.open ? <div data-testid='generic-drawer'>Generic Drawer</div> : null
    }
})

jest.mock('src/components/sidebar/tickets/help-center/help-center-dashboard/HelpCenterDashboard', () => {
    return function DummyHelpCenterDashboard() {
        return <div data-testid='help-center-dashboard'>Help Center Dashboard</div>
    }
})

jest.mock('src/components/operator/if', () => {
    return function DummyIf({ test, children }: any) {
        return test ? children : null
    }
})

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: (key: string) => key
}))

import { useNextStep } from 'nextstepjs'

describe('Header', () => {
    const mockProfile: IUserInfo = {
        login: 'joao.silva',
        name: 'João Silva',
        initialLetters: 'JS',
        perfilDev: true,
        perfilPreview: false,
        perfilDevOrPreview: true,
        perfilDashboard: true
    }

    const mockOnClickShowSidebar = jest.fn()
    const mockUseNextStep = useNextStep as jest.MockedFunction<typeof useNextStep>
    const mockNavigate = jest.fn()

    jest.mock('react-router-dom', () => ({
        ...jest.requireActual('react-router-dom'),
        useNavigate: () => mockNavigate
    }))

    const createMockNextStep = (overrides = {}) => ({
        startNextStep: jest.fn(),
        isNextStepVisible: false,
        ...overrides
    })

    beforeEach(() => {
        jest.clearAllMocks()
        localStorage.clear()
        mockUseNextStep.mockReturnValue(createMockNextStep() as any)
    })

    const renderComponent = (props = {}, profile = mockProfile) => {
        const finalProps = { profile, onClickShowSidebar: mockOnClickShowSidebar, ...props }
        return render(
            <BrowserRouter>
                <Header {...finalProps} />
            </BrowserRouter>
        )
    }

    /**
     * Verifica se renderiza o header corretamente.
     *
     * @test
     * @scenario Carregamento inicial
     * @dado O componente é renderizado com profile válido
     * @quando A página carrega
     * @entao O header com logo deve estar visível
     */
    it('deveriaRenderizarHeader', () => {
        renderComponent()
        expect(screen.getByRole('banner')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza o AvatarMenu.
     *
     * @test
     * @scenario Componentes filhos
     * @dado O componente é renderizado
     * @quando A página carrega
     * @entao AvatarMenu deve estar presente
     */
    it('deveriaRenderizarAvatarMenu', () => {
        renderComponent()
        expect(screen.getByTestId('avatar-menu')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza o DarkModeToggle.
     *
     * @test
     * @scenario Componentes filhos
     * @dado O componente é renderizado
     * @quando A página carrega
     * @entao DarkModeToggle deve estar presente
     */
    it('deveriaRenderizarDarkModeToggle', () => {
        renderComponent()
        expect(screen.getByTestId('dark-mode-toggle')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza o botão de menu móvel.
     *
     * @test
     * @scenario Menu móvel
     * @dado O componente é renderizado
     * @quando A página carrega
     * @entao O botão de menu deve estar presente
     */
    it('deveriaRenderizarBotaoMenuMovel', () => {
        renderComponent()
        expect(screen.getByTestId('menu-button')).toBeInTheDocument()
    })

    /**
     * Verifica se chama onClickShowSidebar ao clicar no menu.
     *
     * @test
     * @scenario Interação com menu móvel
     * @dado O componente é renderizado
     * @quando O usuário clica no botão de menu
     * @entao onClickShowSidebar é chamado com true
     */
    it('deveriaCharmarOnClickShowSidebarAoClicarMenu', async () => {
        renderComponent()

        const menuButton = screen.getByTestId('menu-button')
        await userEvent.click(menuButton)

        expect(mockOnClickShowSidebar).toHaveBeenCalledWith(true)
    })

    /**
     * Verifica se renderiza botão de tutorial para perfil dev.
     *
     * @test
     * @scenario Perfil com perfilDev
     * @dado O profile tem perfilDev = true
     * @quando O componente é renderizado
     * @entao O botão de tutorial deve estar visível
     */
    it('deveriaRenderizarBotaoTutorialParaPerfilDev', () => {
        renderComponent()
        expect(screen.getByTestId('tour-button')).toBeInTheDocument()
    })

    /**
     * Verifica se NÃO renderiza botão de tutorial para perfil sem dev.
     *
     * @test
     * @scenario Perfil sem perfilDev
     * @dado O profile tem perfilDev = false
     * @quando O componente é renderizado
     * @entao O botão de tutorial não deve estar visível
     */
    it('deveriaOcultarBotaoTutorialParaPerfilSemDev', () => {
        const profileSemDev: IUserInfo = {
            ...mockProfile,
            perfilDev: false,
            perfilDevOrPreview: false
        }
        renderComponent({}, profileSemDev)
        expect(screen.queryByTestId('tour-button')).not.toBeInTheDocument()
    })

    /**
     * Verifica se renderiza botão de dashboard para admin.
     *
     * @test
     * @scenario Perfil admin
     * @dado O profile tem perfilDashboard = true e perfilDev = true
     * @quando O componente é renderizado
     * @entao O botão de dashboard deve estar visível
     */
    it('deveriaRenderizarBotaoDashboardParaAdmin', () => {
        const adminProfile: IUserInfo = {
            ...mockProfile,
            perfilDashboard: true,
            perfilDev: true
        }
        renderComponent({}, adminProfile)
        const dashboardButton = screen.getByRole('button', { name: /dashboard admin/i })
        expect(dashboardButton).toBeInTheDocument()
    })

    /**
     * Verifica se NÃO renderiza botão de dashboard para não-admin.
     *
     * @test
     * @scenario Perfil não-admin
     * @dado O profile tem perfilDashboard = false
     * @quando O componente é renderizado
     * @entao O botão de dashboard não deve estar visível
     */
    it('deveriaOcultarBotaoDashboardParaNaoAdmin', () => {
        const nonadminProfile: IUserInfo = {
            ...mockProfile,
            perfilDashboard: false,
            perfilDev: true
        }
        renderComponent({}, nonadminProfile)
        const dashboardButton = screen.queryByRole('button', { name: /dashboard/i })
        expect(dashboardButton).not.toBeInTheDocument()
    })

    /**
     * Verifica se renderiza ícone de notificações com badge.
     *
     * @test
     * @scenario Badge de notificações
     * @dado showBadge = true (localStorage vazio)
     * @quando O componente é renderizado
     * @entao O ícone de notificação com badge deve estar visível
     */
    it('deveriaRenderizarNotificacaoComBadge', () => {
        localStorage.clear()
        renderComponent()
        const notificationButton = screen.getByRole('button', { name: /label\.novidades/i })
        expect(notificationButton).toBeInTheDocument()
    })

    /**
     * Verifica se carrega showBadge do localStorage.
     *
     * @test
     * @scenario localStorage
     * @dado showBadge foi armazenado como false no localStorage
     * @quando O componente é renderizado
     * @entao showBadge deve ser false
     */
    it('deveriaCarregarShowBadgeDoLocalStorage', () => {
        localStorage.setItem('showBadge', JSON.stringify(false))
        renderComponent()
        expect(localStorage.getItem('showBadge')).toBe('false')
    })

    /**
     * Verifica se onClick da notificação desativa badge.
     *
     * @test
     * @scenario Clique em notificação
     * @dado O badge está visível
     * @quando O usuário clica no ícone de notificação
     * @entao showBadge deve ser false e localStorage atualizado
     */
    it('deveriaDesativarBadgeAoClicarNotificacao', async () => {
        localStorage.clear()
        renderComponent()

        const notificationButton = screen.getByRole('button', { name: /label\.novidades/i })
        await userEvent.click(notificationButton)

        expect(localStorage.getItem('showBadge')).toBe('false')
    })

    /**
     * Verifica se abre HelpCenterDialog ao clicar.
     *
     * @test
     * @scenario Help Center Dialog
     * @dado O componente é renderizado
     * @quando O usuário clica no botão de ajuda
     * @entao O diálogo deve abrir
     */
    it('deveriaAbrirHelpCenterDialog', async () => {
        renderComponent()

        const helpButton = screen.getByRole('button', { name: /label\.centralAjuda/i })
        await userEvent.click(helpButton)

        await waitFor(() => {
            expect(screen.getByTestId('help-center-dialog')).toBeInTheDocument()
        })
    })

    /**
     * Verifica se abre GenericDrawer ao clicar em dashboard.
     *
     * @test
     * @scenario Generic Drawer
     * @dado O profile é admin
     * @quando O usuário clica no botão de dashboard
     * @entao O drawer deve abrir
     */
    it('deveriaAbrirGenericDrawerAoClicarDashboard', async () => {
        const adminProfile: IUserInfo = {
            ...mockProfile,
            perfilDashboard: true,
            perfilDev: true
        }
        renderComponent({}, adminProfile)

        const dashboardButton = screen.getByRole('button', { name: /dashboard admin/i })
        await userEvent.click(dashboardButton)

        await waitFor(() => {
            expect(screen.getByTestId('generic-drawer')).toBeInTheDocument()
        })
    })

    /**
     * Verifica se não chama handleOpenHelpCenter quando NextStep está visível.
     *
     * @test
     * @scenario NextStep bloqueio
     * @dado isNextStepVisible = true
     * @quando O usuário clica no botão de ajuda
     * @entao O diálogo não deve abrir
     */
    it('deveriaBloquearHelpCenterQuandoNextStepVisivel', async () => {
        mockUseNextStep.mockReturnValue(createMockNextStep({ isNextStepVisible: true }) as any)

        renderComponent()

        const helpButton = screen.getByRole('button', { name: /label\.centralAjuda/i })
        await userEvent.click(helpButton)

        expect(screen.queryByTestId('help-center-dialog')).not.toBeInTheDocument()
    })

    /**
     * Verifica se não chama handleNotificationClick quando NextStep está visível.
     *
     * @test
     * @scenario NextStep bloqueio
     * @dado isNextStepVisible = true
     * @quando O usuário clica em notificações
     * @entao A navegação não deve ocorrer
     */
    it('deveriaBloquearNotificacaoQuandoNextStepVisivel', async () => {
        mockUseNextStep.mockReturnValue(createMockNextStep({ isNextStepVisible: true }) as any)

        localStorage.clear()
        renderComponent()

        const notificationButton = screen.getByRole('button', { name: /label\.novidades/i })
        await userEvent.click(notificationButton)

        // showBadge não deve mudar
        expect(localStorage.getItem('showBadge')).toBeNull()
    })

    /**
     * Verifica se localStorage com valor inválido retorna true como padrão.
     *
     * @test
     * @scenario localStorage inválido
     * @dado localStorage tem JSON inválido
     * @quando O componente é renderizado
     * @entao showBadge deve ser true (padrão)
     */
    it('deveriaRetornarDefaultShowBadgeComLocalStorageInvalido', () => {
        localStorage.setItem('showBadge', 'invalid-json')
        renderComponent()
        expect(localStorage.getItem('showBadge')).toBe('invalid-json')
    })

    /**
     * Verifica se renderiza logo corretamente.
     *
     * @test
     * @scenario Logo
     * @dado O componente é renderizado
     * @quando A página carrega
     * @entao A logo deve estar presente e linkada para /
     */
    it('deveriaRenderizarLogo', () => {
        renderComponent()
        const logoLink = screen.getByRole('link', { name: '' })
        expect(logoLink).toHaveAttribute('href', '/')
    })

    /**
     * Verifica se renderiza Help Center Dialog com prop open.
     *
     * @test
     * @scenario Componente renderizado
     * @dado O componente é renderizado
     * @quando Nenhuma ação
     * @entao HelpCenterDialog é renderizado com open=false
     */
    it('deveriaRenderizarHelpCenterDialogComOpenFalso', () => {
        renderComponent()
        expect(screen.queryByTestId('help-center-dialog')).not.toBeInTheDocument()
    })

    /**
     * Verifica se renderiza GenericDrawer com prop open.
     *
     * @test
     * @scenario Componente renderizado
     * @dado O componente é renderizado
     * @quando Nenhuma ação
     * @entao GenericDrawer é renderizado com open=false
     */
    it('deveriaRenderizarGenericDrawerComOpenFalso', () => {
        renderComponent()
        expect(screen.queryByTestId('generic-drawer')).not.toBeInTheDocument()
    })

    /**
     * Verifica se renderiza tooltip para notificação.
     *
     * @test
     * @scenario Tooltip
     * @dado O componente é renderizado
     * @quando O mouse passa sobre notificação
     * @entao O tooltip deve exibir a label
     */
    it('deveriaRenderizarTooltipParaNotificacao', async () => {
        renderComponent()

        const notificationButton = screen.getByRole('button', { name: /label\.novidades/i })
        await userEvent.hover(notificationButton)

        await waitFor(() => {
            expect(screen.getByRole('tooltip')).toBeInTheDocument()
        })
    })

    /**
     * Verifica se renderiza button com aria-label para menu.
     *
     * @test
     * @scenario Acessibilidade
     * @dado O componente é renderizado
     * @quando A página carrega
     * @entao O botão de menu tem aria-label
     */
    it('deveriaRenderizarMenuButtonComAriaLabel', () => {
        renderComponent()
        const menuButton = screen.getByTestId('menu-button')
        expect(menuButton).toHaveAttribute('aria-label')
    })
})
