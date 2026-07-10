import VisualizarPromptModal from 'src/components/sidebar/prompts/visualizar-prompt-modal/VisualizarPromptModal'
import { IPrompt } from 'src/infrastructure/utils/types'
import { render, screen, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'

jest.mock('remove-markdown', () => jest.fn((text: string) => text.replace(/\*\*/g, '')))

jest.mock('src/context/AlertContext', () => ({
    useAlert: () => ({
        handleAlert: jest.fn()
    })
}))

jest.mock('src/hooks/usePromptLibraryFunctions', () => ({
    usePromptsLibraryFunctions: () => ({
        editPrompt: jest.fn(),
        toggleFavorite: jest.fn(),
        createPromptFromClone: jest.fn()
    })
}))

jest.mock('src/context/PromptContext', () => ({
    usePromptContext: () => ({
        setPromptContent: jest.fn()
    })
}))

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: jest.fn((key: string) => key)
}))

jest.mock('src/components/dialog-generic/DialogGeneric', () => {
    return function MockDialogGeneric({
        open,
        titulo,
        subtitulo,
        conteudoAsReactNode,
        onConfirm,
        onCustom,
        confirmText,
        customText,
        showCancelButton,
        showConfirmButton,
        showCustomButton
    }: any) {
        return open ? (
            <div data-testid='modal'>
                <h1>{titulo}</h1>
                {subtitulo && <div data-testid='subtitle'>{subtitulo}</div>}
                {conteudoAsReactNode}

                {showCustomButton && (
                    <button
                        onClick={onCustom}
                        data-testid='custom-button'>
                        {customText}
                    </button>
                )}

                {showConfirmButton && (
                    <button
                        onClick={onConfirm}
                        data-testid='confirm-button'>
                        {confirmText}
                    </button>
                )}

                {showCancelButton && <button data-testid='cancel-button'>Cancelar</button>}
            </div>
        ) : null
    }
})

jest.mock('src/components/sidebar/prompts/visualizar-prompt-modal/prompt-actions/PromptActions', () => {
    return function MockPromptActions({ onEdit, onClone, onFavoritar, onCopy, prompt }: any) {
        return (
            <div data-testid='prompt-actions'>
                <button
                    onClick={onEdit}
                    data-testid='edit-button'>
                    Editar
                </button>

                {onClone && (
                    <button
                        onClick={onClone}
                        data-testid='clone-button'>
                        Clonar
                    </button>
                )}

                <button
                    onClick={onFavoritar}
                    data-testid='favorite-button'>
                    {prompt.isFavorito ? 'Desfavoritar' : 'Favoritar'}
                </button>

                <button
                    onClick={onCopy}
                    data-testid='copy-button'>
                    Copiar
                </button>
            </div>
        )
    }
})

jest.mock('src/components/sidebar/prompts/edit-prompt-modal/EditPromptModal', () => {
    return function MockEditPromptModal({ open, onClose, isCloning }: any) {
        return open ? (
            <div data-testid='edit-modal'>
                <p>{isCloning ? 'Clonando prompt' : 'Editando prompt'}</p>
                <button
                    onClick={onClose}
                    data-testid='close-edit-modal'>
                    Fechar
                </button>
            </div>
        ) : null
    }
})

Object.assign(navigator, {
    clipboard: {
        writeText: jest.fn().mockResolvedValue(undefined)
    }
})

describe('VisualizarPromptModal', () => {
    const mockPrompt: IPrompt = {
        id: '1',
        title: 'Prompt de Teste',
        description: 'Descrição do prompt',
        content: 'Conteúdo do prompt **com markdown**',
        author: 'João Silva',
        createdAt: '2024-01-01T00:00:00Z',
        isFavorito: false,
        isPublic: true,
        authorId: 'author1',
        category: 'Categoria',
        timesUsed: 5,
        tags: ['tag1']
    }

    const defaultProps = {
        open: true,
        onClose: jest.fn(),
        prompt: mockPrompt
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('renderiza o modal quando aberto', () => {
        render(<VisualizarPromptModal {...defaultProps} />)

        expect(screen.getByTestId('modal')).toBeInTheDocument()
        expect(screen.getByText('Prompt de Teste')).toBeInTheDocument()
    })

    it('abre modal de edição ao clicar em editar e mantém o visualizar aberto', () => {
        render(<VisualizarPromptModal {...defaultProps} />)

        fireEvent.click(screen.getByTestId('edit-button'))

        expect(screen.getByTestId('edit-modal')).toBeInTheDocument()
        expect(defaultProps.onClose).not.toHaveBeenCalled()
    })

    it('abre modal de clone ao clicar em clonar', () => {
        render(<VisualizarPromptModal {...defaultProps} />)

        fireEvent.click(screen.getByTestId('clone-button'))

        expect(screen.getByTestId('edit-modal')).toBeInTheDocument()
        expect(screen.getByText('Clonando prompt')).toBeInTheDocument()
    })

    it('não exibe o botão cancelar', () => {
        render(<VisualizarPromptModal {...defaultProps} />)

        expect(screen.queryByTestId('cancel-button')).not.toBeInTheDocument()
    })

    it('alterna estado de favorito localmente', () => {
        render(<VisualizarPromptModal {...defaultProps} />)

        const favButton = screen.getByTestId('favorite-button')
        expect(favButton).toHaveTextContent('Favoritar')

        fireEvent.click(favButton)
        expect(screen.getByText('Desfavoritar')).toBeInTheDocument()
    })

    it('fecha modal de edição corretamente', () => {
        render(<VisualizarPromptModal {...defaultProps} />)

        fireEvent.click(screen.getByTestId('edit-button'))
        fireEvent.click(screen.getByTestId('close-edit-modal'))

        expect(screen.queryByTestId('edit-modal')).not.toBeInTheDocument()
    })

    it('atualiza prompt local quando props mudam', () => {
        const { rerender } = render(<VisualizarPromptModal {...defaultProps} />)

        rerender(
            <VisualizarPromptModal
                {...defaultProps}
                prompt={{ ...mockPrompt, title: 'Título Atualizado' }}
            />
        )

        expect(screen.getByText('Título Atualizado')).toBeInTheDocument()
    })
})
