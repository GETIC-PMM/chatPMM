import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import EditPromptModal from 'src/components/sidebar/prompts/edit-prompt-modal/EditPromptModal'
import { IUpdatePromptData } from 'src/infrastructure/utils/types'

jest.mock('src/context/AlertContext', () => ({
    useAlert: () => ({
        handleAlert: jest.fn()
    })
}))

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: jest.fn((key: string) => {
        const messages: { [key: string]: string } = {
            'label.editarPrompt': 'Editar prompt',
            'label.tituloPrompt': 'Título do prompt',
            'label.salvar': 'Salvar',
            'label.cancelar': 'Cancelar',
            'label.validacaoTitulo': 'O título é obrigatório',
            'label.validacaoConteudo': 'O conteúdo do prompt é obrigatório'
        }
        return messages[key] || key
    })
}))

jest.mock('src/components/dialog-generic/DialogGeneric', () => {
    return function MockDialogGeneric({
        open,
        titulo,
        conteudoAsReactNode,
        onConfirm,
        onCancel,
        isDisabled,
        confirmText
    }: any) {
        return open ? (
            <div data-testid='modal'>
                <h1>{titulo}</h1>
                {conteudoAsReactNode}
                <button
                    onClick={onConfirm}
                    disabled={isDisabled}>
                    {confirmText}
                </button>
                <button onClick={onCancel}>Cancelar</button>
            </div>
        ) : null
    }
})

describe('EditPromptModal', () => {
    const mockPrompt: IUpdatePromptData = {
        id: '1',
        title: 'Prompt Original',
        description: 'Descrição original',
        content: 'Conteúdo original',
        isPublic: true,
        category: 'Categoria',
        tags: ['tag1']
    }

    const defaultProps = {
        open: true,
        onClose: jest.fn(),
        onEdit: jest.fn(),
        prompt: mockPrompt,
        isCloning: false
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('renderiza o modal quando aberto', () => {
        render(<EditPromptModal {...defaultProps} />)

        expect(screen.getByTestId('modal')).toBeInTheDocument()
        expect(screen.getByText('Editar prompt')).toBeInTheDocument()
    })

    it('não renderiza quando fechado', () => {
        render(
            <EditPromptModal
                {...defaultProps}
                open={false}
            />
        )

        expect(screen.queryByTestId('modal')).not.toBeInTheDocument()
    })

    it('carrega dados do prompt para edição', () => {
        render(<EditPromptModal {...defaultProps} />)

        expect(screen.getByDisplayValue('Prompt Original')).toBeInTheDocument()
        expect(screen.getByDisplayValue('Descrição original')).toBeInTheDocument()
        expect(screen.getByDisplayValue('Conteúdo original')).toBeInTheDocument()
    })

    it('mostra título correto para clonagem', () => {
        render(
            <EditPromptModal
                {...defaultProps}
                isCloning={true}
            />
        )

        expect(screen.getByText('Clonar Prompt')).toBeInTheDocument()
        expect(screen.getByText('Clonar')).toBeInTheDocument()
    })

    it('prefixar título com Cópia ao clonar', () => {
        render(
            <EditPromptModal
                {...defaultProps}
                isCloning={true}
            />
        )

        expect(screen.getByDisplayValue('Cópia - Prompt Original')).toBeInTheDocument()
    })

    it('valida campos obrigatórios', async () => {
        render(<EditPromptModal {...defaultProps} />)

        const titleInput = screen.getByDisplayValue('Prompt Original')
        fireEvent.change(titleInput, { target: { value: '' } })

        const descInput = screen.getByDisplayValue('Descrição original')
        fireEvent.change(descInput, { target: { value: '' } })

        const contentInput = screen.getByDisplayValue('Conteúdo original')
        fireEvent.change(contentInput, { target: { value: '' } })

        fireEvent.click(screen.getByText('Salvar'))

        await waitFor(() => {
            expect(screen.getByText('O título é obrigatório')).toBeInTheDocument()
            expect(screen.getByText('A descrição é obrigatória')).toBeInTheDocument()
            expect(screen.getByText('O conteúdo do prompt é obrigatório')).toBeInTheDocument()
        })

        expect(defaultProps.onEdit).not.toHaveBeenCalled()
    })

    it('chama onEdit ao salvar edição', async () => {
        render(<EditPromptModal {...defaultProps} />)

        const titleInput = screen.getByDisplayValue('Prompt Original')
        fireEvent.change(titleInput, { target: { value: 'Prompt Editado' } })

        fireEvent.click(screen.getByText('Salvar'))

        await waitFor(() => {
            expect(defaultProps.onEdit).toHaveBeenCalledWith({
                id: '1',
                title: 'Prompt Editado',
                description: 'Descrição original',
                content: 'Conteúdo original',
                isPublic: true,
                category: 'Categoria',
                tags: ['tag1']
            })
        })
    })

    it('chama onClone ao salvar clone', async () => {
        const mockOnClone = jest.fn()
        render(
            <EditPromptModal
                {...defaultProps}
                isCloning={true}
                onClone={mockOnClone}
            />
        )

        fireEvent.click(screen.getByText('Clonar'))

        await waitFor(() => {
            expect(mockOnClone).toHaveBeenCalledWith({
                title: 'Cópia - Prompt Original',
                description: 'Descrição original',
                content: 'Conteúdo original',
                isPublic: true,
                category: 'Categoria',
                tags: ['tag1']
            })
        })
    })

    it('chama onClose quando cancelar é clicado', () => {
        render(<EditPromptModal {...defaultProps} />)

        fireEvent.click(screen.getByText('Cancelar'))

        expect(defaultProps.onClose).toHaveBeenCalled()
    })

    it('permite alterar dados do prompt', () => {
        render(<EditPromptModal {...defaultProps} />)

        const titleInput = screen.getByDisplayValue('Prompt Original')
        const descInput = screen.getByDisplayValue('Descrição original')
        const contentInput = screen.getByDisplayValue('Conteúdo original')

        fireEvent.change(titleInput, { target: { value: 'Novo Título' } })
        fireEvent.change(descInput, { target: { value: 'Nova Descrição' } })
        fireEvent.change(contentInput, { target: { value: 'Novo Conteúdo' } })

        expect(titleInput).toHaveValue('Novo Título')
        expect(descInput).toHaveValue('Nova Descrição')
        expect(contentInput).toHaveValue('Novo Conteúdo')
    })

    it('alterna o switch público/privado', () => {
        render(<EditPromptModal {...defaultProps} />)

        const switchElement = screen.getByRole('checkbox')
        expect(switchElement).toBeChecked()

        fireEvent.click(switchElement)
        expect(switchElement).not.toBeChecked()
    })

    it('limpa erros quando usuário digita', async () => {
        render(<EditPromptModal {...defaultProps} />)

        // Limpar campo para gerar erro
        const titleInput = screen.getByDisplayValue('Prompt Original')
        fireEvent.change(titleInput, { target: { value: '' } })

        fireEvent.click(screen.getByText('Salvar'))

        await waitFor(() => {
            expect(screen.getByText('O título é obrigatório')).toBeInTheDocument()
        })

        fireEvent.change(titleInput, { target: { value: 'T' } })

        expect(screen.queryByText('O título é obrigatório')).not.toBeInTheDocument()
    })
})
