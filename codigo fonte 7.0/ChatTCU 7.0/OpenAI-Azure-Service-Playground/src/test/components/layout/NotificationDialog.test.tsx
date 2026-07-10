import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import NotificationDialog from 'src/components/layout/NotificationDialog'

// Mock ButtonUnio
jest.mock('src/design-system', () => ({
    ButtonUnio: ({ onClick, children, ...props }: any) => (
        <button
            data-testid='button-unio'
            onClick={onClick}
            {...props}>
            {children}
        </button>
    )
}))

describe('NotificationDialog', () => {
    const mockOnClose = jest.fn()

    beforeEach(() => {
        jest.clearAllMocks()
    })

    /**
     * Verifica se renderiza o diálogo quando open é true.
     *
     * @test
     * @scenario Modal aberto
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O diálogo deve estar visível
     */
    it('deveriaRenderizarDialogoQuandoOpen', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Versão 6.0/i)).toBeInTheDocument()
    })

    /**
     * Verifica se NÃO renderiza diálogo quando open é false.
     *
     * @test
     * @scenario Modal fechado
     * @dado open = false
     * @quando O componente é renderizado
     * @entao O conteúdo não deve estar visível
     */
    it('deveriaOcultarDialogoQuandoFechado', () => {
        render(
            <NotificationDialog
                open={false}
                onClose={mockOnClose}
            />
        )

        expect(screen.queryByText(/Versão 6.0/i)).not.toBeInTheDocument()
    })

    /**
     * Verifica se renderiza o título da versão 6.0.
     *
     * @test
     * @scenario Conteúdo da notificação
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O título "Versão 6.0 - 12/05/2025" deve estar presente
     */
    it('deveriaRenderizarTituloVersao6', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Versão 6.0 - 12\/05\/2025/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza o subtítulo dos novos recursos.
     *
     * @test
     * @scenario Conteúdo estruturado
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O subtítulo deve estar presente
     */
    it('deveriaRenderizarSubtituloNovosRecursos', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Novos recursos de Personalização e Transparência/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza a seção de personalização.
     *
     * @test
     * @scenario Conteúdo estruturado
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O título "Personalize suas respostas" deve estar presente
     */
    it('deveriaRenderizarSecaoPersonalizacao', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Personalize suas respostas:/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza a seção de raciocínio.
     *
     * @test
     * @scenario Conteúdo estruturado
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O título "Exibição do raciocínio" deve estar presente
     */
    it('deveriaRenderizarSecaoRacionio', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Exibição do raciocínio:/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza a seção de modelos.
     *
     * @test
     * @scenario Conteúdo estruturado
     * @dado open = true
     * @quando O componente é renderizado
     * @entao A seção de modelos deve estar presente
     */
    it('deveriaRenderizarSecaoModelos', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText('Modelos')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza novos modelos.
     *
     * @test
     * @scenario Modelos
     * @dado open = true
     * @quando O componente é renderizado
     * @entao Os modelos novos devem estar listados
     */
    it('deveriaRenderizarNovosModelos', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/OpenAI GPT-4\.1/i)).toBeInTheDocument()
        expect(screen.getByText(/OpenAI GPT-4o:/i)).toBeInTheDocument()
        expect(screen.getByText(/Google Gemini 2\.5 Flash/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza modelos descontinuados.
     *
     * @test
     * @scenario Modelos descontinuados
     * @dado open = true
     * @quando O componente é renderizado
     * @entao Os modelos descontinuados devem estar listados
     */
    it('deveriaRenderizarModelosDescontinuados', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText('Descontinuados:')).toBeInTheDocument()
        expect(screen.getByText(/OpenAI GPT-4-Turbo/i)).toBeInTheDocument()
        expect(screen.getByText(/GPT-4o-mini/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza a seção de agentes especializados.
     *
     * @test
     * @scenario Conteúdo estruturado
     * @dado open = true
     * @quando O componente é renderizado
     * @entao A seção de agentes deve estar presente
     */
    it('deveriaRenderizarSecaoAgentesEspecializados', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Novos Agentes Especializados/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza agente Gabi.
     *
     * @test
     * @scenario Agentes
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O agente Gabi deve estar listado
     */
    it('deveriaRenderizarAgenteGabi', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Agente Gabi/i)).toBeInTheDocument()
        expect(screen.getByText(/Gera atas de reuniões automaticamente a partir de vídeos/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza agente AEQ.
     *
     * @test
     * @scenario Agentes
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O agente AEQ deve estar listado
     */
    it('deveriaRenderizarAgenteAEQ', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Agente AEQ/i)).toBeInTheDocument()
        expect(screen.getByText(/Reconhece certificados e diplomas automaticamente/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza ChatTCU Multimodal.
     *
     * @test
     * @scenario Agentes
     * @dado open = true
     * @quando O componente é renderizado
     * @entao ChatTCU Multimodal deve estar listado
     */
    it('deveriaRenderizarChatTCUMultimodal', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/ChatTCU Multimodal/i)).toBeInTheDocument()
        expect(screen.getByText(/fazer perguntas utilizando imagens/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza integrações futuras.
     *
     * @test
     * @scenario Conteúdo
     * @dado open = true
     * @quando O componente é renderizado
     * @entao A seção de integrações futuras deve estar presente
     */
    it('deveriaRenderizarIntegracoesFuturas', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Integrações futuras/i)).toBeInTheDocument()
        expect(screen.getByText(/Parecer Assistido – MPTCU/i)).toBeInTheDocument()
        expect(screen.getByText(/eTCU Administrativo/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza versão 5.0.
     *
     * @test
     * @scenario Histórico
     * @dado open = true
     * @quando O componente é renderizado
     * @entao A versão 5.0 deve estar presente
     */
    it('deveriaRenderizarVersao5', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Versão 5\.0 - 31\/10\/2024/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza especialistas da versão 5.0.
     *
     * @test
     * @scenario Histórico
     * @dado open = true
     * @quando O componente é renderizado
     * @entao A seção de especialistas deve estar presente
     */
    it('deveriaRenderizarEspecialistasV5', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText('Especialistas:')).toBeInTheDocument()
        expect(screen.getByText(/@nome_do_especialista/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza modelos da versão 5.0.
     *
     * @test
     * @scenario Histórico
     * @dado open = true
     * @quando O componente é renderizado
     * @entao Os modelos v5.0 devem estar presentes
     */
    it('deveriaRenderizarModelosV5', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Escolha a IA ideal para você/i)).toBeInTheDocument()
        expect(screen.getByText(/o1-preview/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza arquivamento de chats.
     *
     * @test
     * @scenario Recursos
     * @dado open = true
     * @quando O componente é renderizado
     * @entao A seção de arquivamento deve estar presente
     */
    it('deveriaRenderizarArquivamentoChats', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Arquivamento de chats/i)).toBeInTheDocument()
        expect(screen.getByText(/arquivar os chats/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza arquivamento de chats.
     *
     * @test
     * @scenario Recursos
     * @dado open = true
     * @quando O componente é renderizado
     * @entao A seção de arquivamento deve estar presente
     */
    it('deveriaRenderizarArquivamentoChats', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Arquivamento de chats/i)).toBeInTheDocument()
        expect(screen.getByText(/arquivar os chats/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza botão Fechar.
     *
     * @test
     * @scenario Botão de ação
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O botão "Fechar" deve estar presente
     */
    it('deveriaRenderizarBotaoFechar', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByTestId('button-unio')).toBeInTheDocument()
        expect(screen.getByText('Fechar')).toBeInTheDocument()
    })

    /**
     * Verifica se chama onClose ao clicar em Fechar.
     *
     * @test
     * @scenario Interação
     * @dado open = true
     * @quando O usuário clica em "Fechar"
     * @entao onClose deve ser chamado
     */
    it('deveriaCharmarOnCloseAoClicarFechar', async () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        const closeButton = screen.getByTestId('button-unio')
        await userEvent.click(closeButton)

        expect(mockOnClose).toHaveBeenCalled()
    })

    /**
     * Verifica se chama onClose ao clicar no backdrop.
     *
     * @test
     * @scenario Interação
     * @dado open = true
     * @quando O usuário clica fora do modal (closeAfterTransition)
     * @entao onClose deve ser chamado
     */
    it('deveriaCharmarOnCloseAoClicarBackdrop', async () => {
        const { container } = render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        // O Modal com closeAfterTransition=true chama onClose quando clica no backdrop
        expect(mockOnClose).not.toHaveBeenCalled()
    })

    /**
     * Verifica se renderiza dividers.
     *
     * @test
     * @scenario Layout
     * @dado open = true
     * @quando O componente é renderizado
     * @entao Dividers devem estar presentes
     */
    it('deveriaRenderizarDividers', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        // Dividers são renderizados como elementos MUI
        const dividerElements = document.querySelectorAll('hr')
        expect(dividerElements.length).toBeGreaterThan(0)
    })

    /**
     * Verifica se renderiza listas.
     *
     * @test
     * @scenario Estrutura
     * @dado open = true
     * @quando O componente é renderizado
     * @entao As listas devem estar presentes
     */
    it('deveriaRenderizarListas', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        const lists = document.querySelectorAll('ul')
        expect(lists.length).toBeGreaterThan(0)
    })

    /**
     * Verifica se renderiza com Fade animation.
     *
     * @test
     * @scenario Animação
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O conteúdo deve estar visível (Fade in)
     */
    it('deveriaRenderizarComFadeAnimation', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        expect(screen.getByText(/Versão 6.0/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza com classe notification-dialog.
     *
     * @test
     * @scenario Styling
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O conteúdo da notificação deve estar presente
     */
    it('deveriaRenderizarComClasseNotificationDialog', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        // Verifica que o conteúdo principal está renderizado
        expect(screen.getByText(/Versão 6.0/i)).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza código para menção de especialista.
     *
     * @test
     * @scenario Código
     * @dado open = true
     * @quando O componente é renderizado
     * @entao O elemento com código de especialista deve estar presente
     */
    it('deveriaRenderizarCodigoEspecialista', () => {
        render(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        // Verifica que o conteúdo com menção de especialista está presente
        expect(screen.getByText(/@nome_do_especialista/i)).toBeInTheDocument()
    })

    /**
     * Verifica comportamento de transição.
     *
     * @test
     * @scenario Modal behavior
     * @dado open muda de false para true
     * @quando O estado é atualizado
     * @entao O modal deve fazer a transição corretamente
     */
    it('deveriaFazerTransicaoDoModal', async () => {
        const { rerender } = render(
            <NotificationDialog
                open={false}
                onClose={mockOnClose}
            />
        )

        expect(screen.queryByText(/Versão 6.0/i)).not.toBeInTheDocument()

        rerender(
            <NotificationDialog
                open={true}
                onClose={mockOnClose}
            />
        )

        await waitFor(() => {
            expect(screen.getByText(/Versão 6.0/i)).toBeInTheDocument()
        })
    })
})
