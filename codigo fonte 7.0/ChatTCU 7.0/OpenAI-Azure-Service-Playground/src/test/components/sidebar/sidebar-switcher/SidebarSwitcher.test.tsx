import { render, screen, fireEvent, act } from '@testing-library/react'
import SidebarSwitcher from '../../../../components/sidebar/sidebar-switcher/SidebarSwitcher'
import { ContentType } from '../../../../shared/types/content-type'
import { LocaleProvider } from 'src/context/LocaleContext'

jest.mock(
    '../../../../components/sidebar/sidebar-switcher/SidebarSwitcherItem',
    () =>
        ({ label, contentType, onContentTypeChange }) =>
            (
                // eslint-disable-next-line jsx-a11y/click-events-have-key-events,jsx-a11y/no-static-element-interactions
                <div
                    data-testid={`sidebar-switcher-item-${contentType}`}
                    onClick={() => onContentTypeChange(contentType)}>
                    {label}
                </div>
            )
)

describe('SidebarSwitcher', () => {
    const mockOnClickNewChat = jest.fn()
    const mockOnContentTypeChange = jest.fn()
    const mockSidebarSwitcher = jest.fn()
    const mockHideSidebar = jest.fn()

    const defaultProfile: {
        login: string
        perfilDev: boolean
        perfilDevOrPreview: boolean
        perfilPreview: boolean
        name: string
        initialLetters: string
    } = {
        login: 'teste',
        perfilDev: false,
        perfilDevOrPreview: true,
        perfilPreview: false,
        name: '',
        initialLetters: ''
    }

    const defaultPerfilDevTrueProfile: {
        login: string
        perfilDev: boolean
        perfilDevOrPreview: boolean
        perfilPreview: boolean
        name: string
        initialLetters: string
    } = {
        login: 'teste',
        perfilDev: true,
        perfilDevOrPreview: true,
        perfilPreview: false,
        name: '',
        initialLetters: ''
    }

    const renderComponent = (profile = defaultProfile, selected: ContentType = 'history') =>
        render(
            <LocaleProvider>
                <SidebarSwitcher
                    profile={profile}
                    selected={selected}
                    onClickNewChat={mockOnClickNewChat}
                    onContentTypeChange={mockOnContentTypeChange}
                    handleTabAgent={mockSidebarSwitcher}
                    hideSidebar={mockHideSidebar}
                    isMenuClose={false}
                />
            </LocaleProvider>
        )

    it('deve renderizar corretamente', () => {
        renderComponent()
        expect(screen.getByTestId('new-chat')).toBeInTheDocument()
        expect(screen.getByTestId('sidebar-switcher-item-history')).toBeInTheDocument()
        expect(screen.getByTestId('sidebar-switcher-item-share')).toBeInTheDocument()
        expect(screen.getByTestId('sidebar-switcher-item-archive')).toBeInTheDocument()
    })

    it('deve chamar a função de novo chat ao clicar no botão correspondente', () => {
        renderComponent()
        fireEvent.click(screen.getByTestId('new-chat'))
        expect(mockOnClickNewChat).toHaveBeenCalled()
    })

    it('não deve exibir a aba Store para usuários normais', () => {
        renderComponent(defaultProfile, 'history')
        expect(screen.queryByTestId('sidebar-switcher-item-store')).not.toBeInTheDocument()
    })

    it('deve atualizar o estado isLargeScreen ao redimensionar a janela', () => {
        renderComponent()
        expect(screen.getByTestId('new-chat')).toBeInTheDocument()

        act(() => {
            global.innerWidth = 1200
            global.dispatchEvent(new Event('resize'))
        })
        expect(screen.getByTestId('new-chat')).toBeInTheDocument()

        act(() => {
            global.innerWidth = 1400
            global.dispatchEvent(new Event('resize'))
        })
        expect(screen.getByTestId('new-chat')).toBeInTheDocument()
    })

    it('deve exibir os itens Gabi e Voto apenas para perfilDev', () => {
        renderComponent(defaultPerfilDevTrueProfile, 'history')
        expect(screen.getByTestId('sidebar-switcher-item-gabi')).toBeInTheDocument()
        expect(screen.getByTestId('sidebar-switcher-item-voto')).toBeInTheDocument()
    })

    it('deve chamar handleTabAgent e hideSidebar ao clicar no item Gabi', () => {
        renderComponent(defaultPerfilDevTrueProfile, 'history')
        fireEvent.click(screen.getByTestId('sidebar-switcher-item-gabi'))
        expect(mockSidebarSwitcher).toHaveBeenCalledWith('gabi')
        expect(mockHideSidebar).toHaveBeenCalled()
    })

    it('deve chamar handleTabAgent e hideSidebar ao clicar no item Voto', () => {
        renderComponent(defaultPerfilDevTrueProfile, 'history')
        fireEvent.click(screen.getByTestId('sidebar-switcher-item-voto'))
        expect(mockSidebarSwitcher).toHaveBeenCalledWith('voto')
        expect(mockHideSidebar).toHaveBeenCalled()
    })
})
