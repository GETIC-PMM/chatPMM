import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import CreatePromptModal from 'src/components/sidebar/prompts/create-prompt-modal/CreatePromptModal'

jest.mock('src/infrastructure/api', () => ({
    criarPrompt: jest.fn().mockResolvedValue({})
}))

jest.mock('src/context/AlertContext', () => ({
    useAlert: () => ({
        handleAlert: jest.fn()
    })
}))

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: jest.fn((key: string) => {
        const messages: { [key: string]: string } = {
            'label.criarPrompt': 'Criar Prompt',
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
    return function MockDialogGeneric({ open, titulo, conteudoAsReactNode, onConfirm, onCancel, isDisabled }: any) {
        return open ? (
            <div data-testid='modal'>
                <h1>{titulo}</h1>
                {conteudoAsReactNode}
                <button
                    onClick={onConfirm}
                    disabled={isDisabled}>
                    Salvar
                </button>
                <button onClick={onCancel}>Cancelar</button>
            </div>
        ) : null
    }
})

describe('CreatePromptModal', () => {
    const defaultProps = {
        open: true,
        onClose: jest.fn(),
        onSave: jest.fn().mockResolvedValue(undefined)
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('renderiza o modal quando aberto', () => {
        render(<CreatePromptModal {...defaultProps} />)

        expect(screen.getByTestId('modal')).toBeInTheDocument()
        expect(screen.getByText('Criar Prompt')).toBeInTheDocument()
    })

    it('permite preencher os campos', () => {
        render(<CreatePromptModal {...defaultProps} />)

        const tituloInput = screen.getByPlaceholderText('Descreva um título para o seu prompt')
        const descricaoInput = screen.getByPlaceholderText('Breve descrição do contexto')
        const conteudoInput = screen.getByPlaceholderText(/Descreva a tarefa para o ChatTCU/)

        fireEvent.change(tituloInput, { target: { value: 'Teste Título' } })
        fireEvent.change(descricaoInput, { target: { value: 'Teste Descrição' } })
        fireEvent.change(conteudoInput, { target: { value: 'Teste Conteúdo' } })

        expect(tituloInput).toHaveValue('Teste Título')
        expect(descricaoInput).toHaveValue('Teste Descrição')
        expect(conteudoInput).toHaveValue('Teste Conteúdo')
    })

    it('valida campos obrigatórios', async () => {
        render(<CreatePromptModal {...defaultProps} />)

        fireEvent.click(screen.getByText('Salvar'))

        await waitFor(() => {
            expect(screen.getByText('O título é obrigatório')).toBeInTheDocument()
            expect(screen.getByText('A descrição é obrigatória')).toBeInTheDocument()
            expect(screen.getByText('O conteúdo do prompt é obrigatório')).toBeInTheDocument()
        })

        expect(defaultProps.onSave).not.toHaveBeenCalled()
    })

    it('salva quando todos os campos estão preenchidos', async () => {
        render(<CreatePromptModal {...defaultProps} />)

        fireEvent.change(screen.getByPlaceholderText('Descreva um título para o seu prompt'), {
            target: { value: 'Título' }
        })
        fireEvent.change(screen.getByPlaceholderText('Breve descrição do contexto'), {
            target: { value: 'Descrição' }
        })
        fireEvent.change(screen.getByPlaceholderText(/Descreva a tarefa para o ChatTCU/), {
            target: { value: 'Conteúdo' }
        })

        fireEvent.click(screen.getByText('Salvar'))

        await waitFor(() => {
            expect(defaultProps.onSave).toHaveBeenCalledWith({
                title: 'Título',
                description: 'Descrição',
                content: 'Conteúdo',
                isPublic: false,
                category: 'Geral',
                tags: []
            })
        })
    })

    it('chama onClose quando cancelar é clicado', () => {
        render(<CreatePromptModal {...defaultProps} />)

        fireEvent.click(screen.getByText('Cancelar'))

        expect(defaultProps.onClose).toHaveBeenCalled()
    })

    it('alterna o switch público/privado', () => {
        render(<CreatePromptModal {...defaultProps} />)

        const switchElement = screen.getByRole('checkbox')
        expect(switchElement).not.toBeChecked() // Padrão é privado

        fireEvent.click(switchElement)
        expect(switchElement).toBeChecked()
    })

    it('limpa erros quando usuário digita', async () => {
        render(<CreatePromptModal {...defaultProps} />)

        fireEvent.click(screen.getByText('Salvar'))
        await waitFor(() => {
            expect(screen.getByText('O título é obrigatório')).toBeInTheDocument()
        })

        fireEvent.change(screen.getByPlaceholderText('Descreva um título para o seu prompt'), {
            target: { value: 'T' }
        })

        expect(screen.queryByText('O título é obrigatório')).not.toBeInTheDocument()
    })
})
