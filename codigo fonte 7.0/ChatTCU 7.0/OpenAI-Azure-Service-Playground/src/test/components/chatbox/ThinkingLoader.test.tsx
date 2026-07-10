import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ThinkingLoader from '../../../components/chat-box/ThinkingLoader'

describe('ThinkingLoader', () => {
    /**
     * Renderiza cabeçalho de raciocínio quando não está carregando.
     * @test @scenario Exibe raciocínio completo
     * @dado Componente com raciocinio e isAssistant=true, isLoading=false
     * @quando Renderiza o componente
     * @entao Exibe botão com texto 'Raciocínio'
     */
    it('deveriaExibirCabeçalhoDeRaciocínioQuandoNãoEstaCarregando', () => {
        render(
            <ThinkingLoader
                isLoading={false}
                isAssistant={true}
                raciocinio='Test reasoning'
            />
        )

        expect(screen.getByText('Raciocínio')).toBeInTheDocument()
        expect(screen.getByRole('button')).toBeInTheDocument()
    })

    /**
     * Não renderiza nada quando não está no contexto de assistente.
     * @test @scenario Contexto não-assistente
     * @dado isAssistant=false, isLoading=false, raciocinio vazio
     * @quando Renderiza o componente
     * @entao Não renderiza nenhum elemento
     */
    it('deveriaRetornarNuloQuandoNãoÉAssistenteESemRaciocinio', () => {
        const { container } = render(
            <ThinkingLoader
                isLoading={false}
                isAssistant={false}
                raciocinio=''
            />
        )

        expect(container.firstChild).toBeNull()
    })

    /**
     * Renderiza estado de carregamento com pontos animados.
     * @test @scenario Estado de carregamento
     * @dado isLoading=true, raciocinio vazio
     * @quando Renderiza o componente durante o carregamento
     * @entao Exibe 'Raciocinando' com três pontos
     */
    it('deveriaExibirEstadoDeCarregamentoComPontos', () => {
        render(
            <ThinkingLoader
                isLoading={true}
                isAssistant={false}
                raciocinio=''
            />
        )

        expect(screen.getByText('Raciocinando')).toBeInTheDocument()
        expect(screen.getAllByText('.').length).toBe(3)
    })

    /**
     * Renderiza raciocínio expandido durante carregamento.
     * @test @scenario Raciocínio em progresso
     * @dado isLoading=true com raciocinio em progresso
     * @quando Renderiza o componente
     * @entao Exibe título 'Raciocinando' com expansão ativa
     */
    it('deveriaExibirRaciocínioEmProgressoQuandoCarregando', () => {
        render(
            <ThinkingLoader
                isLoading={true}
                isAssistant={true}
                raciocinio='Test reasoning'
            />
        )

        expect(screen.getByText('Raciocinando')).toBeInTheDocument()
    })

    /**
     * Não renderiza raciocínio quando estiver vazio.
     * @test @scenario Raciocinio vazio
     * @dado isAssistant=true, isLoading=false, raciocinio vazio
     * @quando Renderiza o componente
     * @entao Não renderiza elemento com texto 'Raciocínio'
     */
    it('deveriaOcultarRaciocínioQuandoEstaVazio', () => {
        render(
            <ThinkingLoader
                isLoading={false}
                isAssistant={true}
                raciocinio=''
            />
        )

        expect(screen.queryByText('Raciocínio')).not.toBeInTheDocument()
    })

    /**
     * Alterna expansão ao clicar no cabeçalho.
     * @test @scenario Toggle de expansão
     * @dado Componente com raciocinio (inicia expandido)
     * @quando Clica no botão cabeçalho
     * @entao Alterna aria-expanded entre true e false
     */
    it('deveriaAlternarExpansãoAoClicarNoCabeçalho', async () => {
        render(
            <ThinkingLoader
                isLoading={false}
                isAssistant={true}
                raciocinio='Test reasoning'
            />
        )

        const header = screen.getByRole('button')

        expect(header.getAttribute('aria-expanded')).toBe('true')

        await userEvent.click(header)
        expect(header.getAttribute('aria-expanded')).toBe('false')

        await userEvent.click(header)
        expect(header.getAttribute('aria-expanded')).toBe('true')
    })

    /**
     * Exibe parágrafos de raciocínio quando expandido.
     * @test @scenario Expansão de conteúdo
     * @dado Componente com raciocinio multilinhas
     * @quando Expandido por padrão
     * @entao Renderiza todos os parágrafos
     */
    it('deveriaExibirParágrafosDeRaciocínioQuandoExpandido', () => {
        const reasoningText = 'Line 1\nLine 2\nLine 3'
        render(
            <ThinkingLoader
                isLoading={false}
                isAssistant={true}
                raciocinio={reasoningText}
            />
        )

        reasoningText.split('\n').forEach(line => {
            expect(screen.getByText(line)).toBeInTheDocument()
        })
    })

    /**
     * Alterna expansão ao pressionar teclas Enter ou Espaço.
     * @test @scenario Navegação por teclado
     * @dado Componente com raciocinio com foco no botão
     * @quando Pressiona Enter ou Espaço
     * @entao Alterna aria-expanded
     */
    it('deveriaAlternarExpansãoAoPressionarEnterOuEspaço', async () => {
        render(
            <ThinkingLoader
                isLoading={false}
                isAssistant={true}
                raciocinio='Test reasoning'
            />
        )

        const header = screen.getByRole('button')

        expect(header.getAttribute('aria-expanded')).toBe('true')

        header.focus()
        await userEvent.keyboard(' ')
        expect(header.getAttribute('aria-expanded')).toBe('false')

        await userEvent.keyboard('{Enter}')
        expect(header.getAttribute('aria-expanded')).toBe('true')
    })

    /**
     * Não altera expansão para outras teclas.
     * @test @scenario Teclas inválidas
     * @dado Componente com raciocinio
     * @quando Pressiona tecla 'a'
     * @entao Não altera estado de expansão
     */
    it('deveriaManterEstadoParaTeclasInválidas', async () => {
        render(
            <ThinkingLoader
                isLoading={false}
                isAssistant={true}
                raciocinio='Test reasoning'
            />
        )

        const header = screen.getByRole('button')
        const initialState = header.getAttribute('aria-expanded')

        await userEvent.keyboard('a')
        expect(header.getAttribute('aria-expanded')).toBe(initialState)
    })

    /**
     * Renderiza múltiplas linhas de raciocínio corretamente.
     * @test @scenario Raciocínio multilinha
     * @dado Componente com raciocinio de múltiplas linhas
     * @quando Renderiza expandido
     * @entao Renderiza todas as linhas separadamente
     */
    it('deveriaRenderizarMúltiplasLinhasDeRaciocínioCorretamente', async () => {
        const reasoningText = 'First line\nSecond line\nThird line'
        render(
            <ThinkingLoader
                isLoading={false}
                isAssistant={true}
                raciocinio={reasoningText}
            />
        )

        const header = screen.getByRole('button')
        expect(screen.getByText('Raciocínio')).toBeInTheDocument()

        reasoningText.split('\n').forEach(line => {
            expect(screen.getByText(line)).toBeInTheDocument()
        })

        await userEvent.click(header)
        expect(screen.queryByText('First line')).not.toBeInTheDocument()

        await userEvent.click(header)
        reasoningText.split('\n').forEach(line => {
            expect(screen.getByText(line)).toBeInTheDocument()
        })
    })
})
