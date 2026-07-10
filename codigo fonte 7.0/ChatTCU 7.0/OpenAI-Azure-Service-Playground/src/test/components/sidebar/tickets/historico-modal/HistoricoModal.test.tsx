import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import HistoricoModal from 'src/components/sidebar/tickets/historico-modal/HistoricoModal'
import { IHistoricoAcao } from 'src/infrastructure/utils/types'

describe('HistoricoModal', () => {
    const mockOnClose = jest.fn()

    const renderComponent = ({
        open = true,
        historico = []
    }: {
        open?: boolean
        historico?: IHistoricoAcao[]
    } = {}) => {
        return render(
            <HistoricoModal
                open={open}
                solicitacaoId='sol-123'
                historico={historico}
                onClose={mockOnClose}
            />
        )
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('renderiza estrutura principal do modal quando aberto', () => {
        renderComponent()

        expect(screen.getByText('Histórico de Ações')).toBeInTheDocument()
        expect(screen.getByText('Timeline de eventos do sistema')).toBeInTheDocument()
    })

    it('não renderiza conteúdo quando open=false', () => {
        renderComponent({ open: false })

        expect(screen.queryByText('Histórico de Ações')).not.toBeInTheDocument()
    })

    it('exibe estado vazio quando não há histórico', () => {
        renderComponent({ historico: [] })

        expect(screen.getByText('Nenhuma ação registrada ainda')).toBeInTheDocument()
    })

    it('chama onClose ao clicar no botão de fechar', () => {
        renderComponent()

        const closeButton = document.querySelector('.historico-modal__close-button')
        expect(closeButton).toBeInTheDocument()

        fireEvent.click(closeButton as Element)

        expect(mockOnClose).toHaveBeenCalledTimes(1)
    })

    it('renderiza item do histórico com dados formatados e campos opcionais', () => {
        const historico: IHistoricoAcao[] = [
            {
                id: 'h1',
                entidade_tipo: 'solicitacao',
                entidade_id: 'sol-123',
                acao: 'update',
                descricao: 'observacao_equipe',
                usuario_nome: 'Maria Silva',
                data_acao: '2026-03-18T14:35:00',
                observacoes_equipe: 'Observação de teste',
                motivo_resolucao: 'Problema solucionado'
            }
        ]

        renderComponent({ historico })

        expect(screen.getByText('Observacao Equipe')).toBeInTheDocument()
        expect(screen.getByText('Enviado por:')).toBeInTheDocument()
        expect(screen.getByText('Maria Silva')).toBeInTheDocument()
        expect(screen.getByText('Observação de teste')).toBeInTheDocument()
        expect(screen.getByText('Motivo da resolução:')).toBeInTheDocument()
        expect(screen.getByText('Problema solucionado')).toBeInTheDocument()

        expect(screen.getByText('18/03/2026')).toBeInTheDocument()
        expect(screen.getByText('14:35')).toBeInTheDocument()
    })

    it('não renderiza blocos opcionais quando observacoes_equipe e motivo_resolucao não existem', () => {
        const historico: IHistoricoAcao[] = [
            {
                id: 'h2',
                entidade_tipo: 'solicitacao',
                entidade_id: 'sol-123',
                acao: 'update',
                descricao: 'ajuste_padrao',
                usuario_nome: 'João Souza',
                data_acao: '2026-03-18T09:00:00'
            }
        ]

        renderComponent({ historico })

        expect(screen.getByText('Ajuste Padrao')).toBeInTheDocument()
        expect(screen.queryByText('Motivo da resolução:')).not.toBeInTheDocument()
    })

    it('aplica classes corretas de dot por tipo de ação', () => {
        const historico: IHistoricoAcao[] = [
            {
                id: 'h-critico',
                entidade_tipo: 'solicitacao',
                entidade_id: 'sol-123',
                acao: 'update',
                descricao: "status alterado para 'Crítico'",
                usuario_nome: 'Usuário 1',
                data_acao: '2026-03-18T10:00:00'
            },
            {
                id: 'h-resolvido',
                entidade_tipo: 'solicitacao',
                entidade_id: 'sol-123',
                acao: 'update',
                descricao: 'ticket_resolvido',
                usuario_nome: 'Usuário 2',
                data_acao: '2026-03-18T11:00:00',
                motivo_resolucao: 'Resolvido com sucesso'
            },
            {
                id: 'h-observacao',
                entidade_tipo: 'solicitacao',
                entidade_id: 'sol-123',
                acao: 'update',
                descricao: 'ajuste_documentacao',
                usuario_nome: 'Usuário 3',
                data_acao: '2026-03-18T12:00:00'
            }
        ]

        renderComponent({ historico })

        expect(document.querySelectorAll('.historico-modal__dot--critico')).toHaveLength(1)
        expect(document.querySelectorAll('.historico-modal__dot--resolvido')).toHaveLength(1)
        expect(document.querySelectorAll('.historico-modal__dot--observacao')).toHaveLength(1)
    })
})
