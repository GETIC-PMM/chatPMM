import { render, screen, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import PromptsLibrary from 'src/components/sidebar/prompts/prompt-library/PromptsLibrary'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IPrompt } from 'src/infrastructure/utils/types'

jest.mock('src/context/AlertContext', () => ({
    useAlert: () => ({
        alerts: []
    })
}))

jest.mock('src/infrastructure/utils/util', () => ({
    getSidebarTabClassName: (isMobile: boolean, isShow: boolean) =>
        `sidebar-tab ${isMobile ? 'mobile' : 'desktop'} ${isShow ? 'show' : 'hide'}`
}))

jest.mock('src/components/sidebar/prompts/prompt-content/PromptContent', () => {
    return function MockPromptsContent({ profile, onPromptSelect }: any) {
        const mockPrompt: IPrompt = {
            id: '1',
            title: 'Prompt Teste',
            description: 'Descrição',
            content: 'Conteúdo',
            author: 'Autor',
            createdAt: '2024-01-01',
            isFavorito: false,
            isPublic: true,
            authorId: 'author1',
            category: 'Categoria',
            timesUsed: 5,
            tags: ['tag1']
        }

        return (
            <div data-testid='prompts-content'>
                <p>Usuário: {profile.name}</p>
                <button
                    onClick={() => onPromptSelect && onPromptSelect(mockPrompt)}
                    data-testid='select-prompt'>
                    Selecionar Prompt
                </button>
            </div>
        )
    }
})

jest.mock('src/components/message-toast/MessageToast', () => {
    return function MockMessageToast({ severity, msg, index }: any) {
        return (
            <div data-testid={`toast-${index}`}>
                <span>{severity}</span>: {msg}
            </div>
        )
    }
})

describe('PromptsLibrary', () => {
    const mockProfile: IUserInfo = {
        name: 'João Silva',
        login: 'joao.silva',
        initialLetters: 'JS',
        perfilDev: false,
        perfilDevOrPreview: false,
        perfilPreview: false
    }

    const mockOnPromptSelect = jest.fn()
    const mockHideSidebar = jest.fn()

    const defaultProps = {
        profile: mockProfile,
        isShow: true,
        isMobile: false,
        onPromptSelect: mockOnPromptSelect,
        hideSidebar: mockHideSidebar
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('renderiza a biblioteca de prompts', () => {
        render(<PromptsLibrary {...defaultProps} />)

        expect(screen.getByTestId('prompts-content')).toBeInTheDocument()
        expect(screen.getByText('Usuário: João Silva')).toBeInTheDocument()
    })

    it('aplica classe CSS correta para desktop visível', () => {
        render(<PromptsLibrary {...defaultProps} />)

        const sidebarElement = screen.getByTestId('prompts-content').closest('.sidebar-tab')
        expect(sidebarElement).toHaveClass('sidebar-tab desktop show')
    })

    it('aplica classe CSS correta para mobile oculto', () => {
        render(
            <PromptsLibrary
                {...defaultProps}
                isMobile={true}
                isShow={false}
            />
        )

        const sidebarElement = screen.getByTestId('prompts-content').closest('.sidebar-tab')
        expect(sidebarElement).toHaveClass('sidebar-tab mobile hide')
    })

    it('chama onPromptSelect e hideSidebar ao selecionar prompt', () => {
        render(<PromptsLibrary {...defaultProps} />)

        const selectButton = screen.getByTestId('select-prompt')
        fireEvent.click(selectButton)

        expect(mockOnPromptSelect).toHaveBeenCalledWith({
            id: '1',
            title: 'Prompt Teste',
            description: 'Descrição',
            content: 'Conteúdo',
            author: 'Autor',
            createdAt: '2024-01-01',
            isFavorito: false,
            isPublic: true,
            authorId: 'author1',
            category: 'Categoria',
            timesUsed: 5,
            tags: ['tag1']
        })
        expect(mockHideSidebar).toHaveBeenCalled()
    })

    it('funciona sem onPromptSelect opcional', () => {
        render(
            <PromptsLibrary
                {...defaultProps}
                onPromptSelect={undefined}
            />
        )

        const selectButton = screen.getByTestId('select-prompt')
        fireEvent.click(selectButton)

        expect(mockHideSidebar).toHaveBeenCalled()
    })

    it('renderiza área de toasts', () => {
        render(<PromptsLibrary {...defaultProps} />)

        expect(screen.getByTestId('message-toast')).toBeInTheDocument()
    })

    it('passa profile correto para PromptsContent', () => {
        const customProfile = {
            ...mockProfile,
            name: 'Maria Santos'
        }

        render(
            <PromptsLibrary
                {...defaultProps}
                profile={customProfile}
            />
        )

        expect(screen.getByText('Usuário: Maria Santos')).toBeInTheDocument()
    })

    it('renderiza corretamente em diferentes estados de visibilidade', () => {
        const { rerender } = render(<PromptsLibrary {...defaultProps} />)

        let sidebarElement = screen.getByTestId('prompts-content').closest('.sidebar-tab')
        expect(sidebarElement).toHaveClass('show')

        rerender(
            <PromptsLibrary
                {...defaultProps}
                isShow={false}
            />
        )
        sidebarElement = screen.getByTestId('prompts-content').closest('.sidebar-tab')
        expect(sidebarElement).toHaveClass('hide')
    })

    it('renderiza corretamente para mobile vs desktop', () => {
        const { rerender } = render(<PromptsLibrary {...defaultProps} />)

        let sidebarElement = screen.getByTestId('prompts-content').closest('.sidebar-tab')
        expect(sidebarElement).toHaveClass('desktop')

        rerender(
            <PromptsLibrary
                {...defaultProps}
                isMobile={true}
            />
        )
        sidebarElement = screen.getByTestId('prompts-content').closest('.sidebar-tab')
        expect(sidebarElement).toHaveClass('mobile')
    })

    it('estrutura HTML está correta', () => {
        render(<PromptsLibrary {...defaultProps} />)

        expect(screen.getByTestId('prompts-content').closest('.prompts-library__container')).toBeInTheDocument()
        expect(screen.getByTestId('message-toast').closest('.prompts-library__alert')).toBeInTheDocument()
        expect(screen.getByTestId('prompts-content').closest('.prompts-library')).toBeInTheDocument()
    })
})
