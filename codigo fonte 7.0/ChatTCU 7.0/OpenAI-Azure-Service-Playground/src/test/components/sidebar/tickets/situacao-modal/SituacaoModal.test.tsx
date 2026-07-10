import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import '@testing-library/jest-dom'
import SituacaoModal from 'src/components/sidebar/tickets/situacao-modal/SituacaoModal'
import { ISolicitacao, IComentario } from 'src/infrastructure/utils/types'

describe('SituacaoModal', () => {
    const mockSolicitacao: ISolicitacao = {
        id: 'sol-1',
        tipo: 'bug',
        descricao: 'Descrição da solicitação',
        arquivos: [],
        usuario_id: 'user-1',
        usuario_nome: 'João Silva',
        data_criacao: '2024-01-01',
        is_critical: false,
        observacoes_equipe: undefined,
        resolvido: false
    }

    const mockComentario: IComentario = {
        id: 'com-1',
        avaliacao: 'positivo',
        chatId: 'chat-1',
        mensagemId: 'msg-1',
        pontoCritico: false,
        observacoesPontoCritico: null,
        usuario: 'Maria Silva',
        data: '2024-01-01',
        motivo: 'teste',
        acao: 'criada',
        resolvido: false,
        observacoes_equipe: undefined
    }

    const mockOnClose = jest.fn()
    const mockOnSave = jest.fn().mockResolvedValue(undefined)

    beforeEach(() => {
        jest.clearAllMocks()
    })

    describe('Renderização', () => {
        it('deveriaRetornarNuloQuandoModalEstaFechado', () => {
            const { container } = render(
                <SituacaoModal
                    open={false}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            expect(container.firstChild).toBeNull()
        })

        it('deveriaRetornarNuloQuandoItemENulo', () => {
            const { container } = render(
                <SituacaoModal
                    open={true}
                    item={null as any}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            expect(container.firstChild).toBeNull()
        })

        it('deveriaRenderizarModalComSolicitacao', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            expect(screen.getByText('Situação')).toBeInTheDocument()
            expect(screen.getByText('Escreva um texto para explicar o que está acontecendo.')).toBeInTheDocument()
            expect(screen.getByText('Nota de análise (opcional)')).toBeInTheDocument()
        })

        it('deveriaRenderizarModalComComentario', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockComentario}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            expect(screen.getByText('Situação')).toBeInTheDocument()
            expect(screen.getByText('Nota de análise (opcional)')).toBeInTheDocument()
        })

        it('deveriaExibirTodasAsOpcoesDeSituacao', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                    showResolvido={true}
                />
            )

            expect(screen.getByLabelText('Pendente')).toBeInTheDocument()
            expect(screen.getByLabelText('Verificado')).toBeInTheDocument()
            expect(screen.getByLabelText('Bug')).toBeInTheDocument()
            expect(screen.getByLabelText('Melhoria')).toBeInTheDocument()
        })

        it('deveriaOcultarOpcaoResolvidoQuandoShowResolvidoEFalse', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                    showResolvido={false}
                />
            )

            expect(screen.queryByLabelText('Arquivar')).not.toBeInTheDocument()
        })
    })

    describe('Comportamento dos Radio Buttons', () => {
        it('deveriaComecarcComRadioNaoAnalisado', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioNaoAnalisado = screen.getByLabelText('Pendente') as HTMLInputElement
            expect(radioNaoAnalisado.checked).toBe(true)
        })

        it('deveriaCarregarEstadoInicialComObservacoes', () => {
            const solicitacaoComObservacoes: ISolicitacao = {
                ...mockSolicitacao,
                observacoes_equipe: 'Analisando...'
            }

            render(
                <SituacaoModal
                    open={true}
                    item={solicitacaoComObservacoes}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            expect(radioEmAnalise.checked).toBe(true)
        })

        it('deveriaCarregarEstadoInicialCritico', () => {
            const solicitacaoCritica: ISolicitacao = {
                ...mockSolicitacao,
                is_critical: true
            }

            render(
                <SituacaoModal
                    open={true}
                    item={solicitacaoCritica}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioCritico = screen.getByLabelText('Bug') as HTMLInputElement
            expect(radioCritico.checked).toBe(true)
        })

        it('deveriaCarregarEstadoInicialResolvido', () => {
            const solicitacaoResolvida: ISolicitacao = {
                ...mockSolicitacao,
                resolvido: true
            }

            render(
                <SituacaoModal
                    open={true}
                    item={solicitacaoResolvida}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                    showResolvido={true}
                />
            )

            const radioResolvido = screen.getByLabelText('Arquivar') as HTMLInputElement
            expect(radioResolvido.checked).toBe(true)
        })

        it('deveriaPermitirMudarSituacao', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            expect(radioEmAnalise.checked).toBe(true)
        })
    })

    describe('Campo de Nota', () => {
        it('deveriaComecarcComNotaVazia', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaInput.value).toBe('')
        })

        it('deveriaCarregarNotaComObservacoes', () => {
            const solicitacaoComObservacoes: ISolicitacao = {
                ...mockSolicitacao,
                observacoes_equipe: 'Nota importante'
            }

            render(
                <SituacaoModal
                    open={true}
                    item={solicitacaoComObservacoes}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaInput.value).toBe('Nota importante')
        })

        it('deveriaPermitirEditarNota', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            await userEvent.click(notaInput)
            await userEvent.type(notaInput, 'Nova nota')

            expect(notaInput.value).toBe('Nova nota')
        })

        it('deveriaDesabilitarNotaQuandoSituacaoENaoAnalisado', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaInput).toBeDisabled()
        })

        it('deveriaHabilitarNotaQuandoSituacaoMudaDeNaoAnalisado', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            let notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaInput).toBeDisabled()

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaInput).not.toBeDisabled()
        })
    })

    describe('Botões de Ação', () => {
        it('deveriaDesabilitarSalvarQuandoNaoHaMudancas', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            expect(salvarButton).toBeDisabled()
        })

        it('deveriaHabilitarSalvarQuandoMudaSituacao', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            expect(salvarButton).not.toBeDisabled()
        })

        it('deveriaHabilitarSalvarQuandoMudaNota', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            await userEvent.click(notaInput)
            await userEvent.type(notaInput, 'Nota adicionada')

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            expect(salvarButton).not.toBeDisabled()
        })

        it('deveriaFecharModalAoClicarCancelar', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const cancelarButton = screen.getByRole('button', { name: /Cancelar/i })
            await userEvent.click(cancelarButton)

            expect(mockOnClose).toHaveBeenCalledTimes(1)
        })

        it('deveriaFecharModalAoClicarIconeFechar', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const closeButton = screen.getAllByRole('button')[0]
            await userEvent.click(closeButton)

            expect(mockOnClose).toHaveBeenCalledTimes(1)
        })
    })

    describe('Salvamento de Dados', () => {
        it('deveriaExecutarOnSaveComParametrosCorretos', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            await userEvent.click(notaInput)
            await userEvent.type(notaInput, 'Nota de teste')

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            await userEvent.click(salvarButton)

            // ATUALIZADO: 'em_analise' → 'verificado'
            expect(mockOnSave).toHaveBeenCalledWith(mockSolicitacao, 'verificado', 'Nota de teste')
        })

        it('deveriaFecharModalAposSalvarComSucesso', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            await userEvent.click(salvarButton)

            await waitFor(() => {
                expect(mockOnClose).toHaveBeenCalledTimes(1)
            })
        })

        it('deveriaExibirTextoSalvandoAoSalvar', async () => {
            const mockOnSaveDelayed: typeof mockOnSave = jest.fn(() => new Promise(resolve => setTimeout(resolve, 100)))

            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSaveDelayed}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            await userEvent.click(salvarButton)

            expect(screen.getByRole('button', { name: /Salvando/i })).toBeInTheDocument()
        })

        it('deveriaDesabilitarBotoesAoSalvar', async () => {
            const mockOnSaveDelayed: typeof mockOnSave = jest.fn(() => new Promise(resolve => setTimeout(resolve, 100)))

            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSaveDelayed}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            const cancelarButton = screen.getByRole('button', { name: /Cancelar/i })

            await userEvent.click(salvarButton)

            expect(salvarButton).toBeDisabled()
            expect(cancelarButton).toBeDisabled()
        })

        it('deveriaLidarComErroAoSalvar', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            const mockOnSaveWithError = jest.fn().mockRejectedValue(new Error('Erro ao salvar'))
            const mockOnCloseLocal = jest.fn()

            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnCloseLocal}
                    onSave={mockOnSaveWithError}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            await userEvent.click(radioEmAnalise)

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            await userEvent.click(salvarButton)

            await waitFor(() => {
                expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao salvar situação:', expect.any(Error))
            })

            expect(mockOnCloseLocal).not.toHaveBeenCalled()

            consoleErrorSpy.mockRestore()
        })
    })

    describe('Carregamento de Dados Iniciais', () => {
        it('deveriaCarregarDadosIniciaisAoAbrir', () => {
            const { rerender } = render(
                <SituacaoModal
                    open={false}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            rerender(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioNaoAnalisado = screen.getByLabelText('Pendente') as HTMLInputElement
            expect(radioNaoAnalisado.checked).toBe(true)
        })

        it('deveriaAtualizarDadosQuandoItemMuda', () => {
            const { rerender } = render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const solicitacaoAtualizada: ISolicitacao = {
                ...mockSolicitacao,
                is_critical: true,
                observacoes_equipe: 'Crítico'
            }

            rerender(
                <SituacaoModal
                    open={true}
                    item={solicitacaoAtualizada}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioCritico = screen.getByLabelText('Bug') as HTMLInputElement
            expect(radioCritico.checked).toBe(true)

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaInput.value).toBe('Crítico')
        })

        it('deveriaCarregarObservacoesPontoCriticoParaComentario', () => {
            const comentarioComObservacoes: IComentario = {
                ...mockComentario,
                pontoCritico: true,
                observacoesPontoCritico: 'Ponto crítico identificado'
            }

            render(
                <SituacaoModal
                    open={true}
                    item={comentarioComObservacoes}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioCritico = screen.getByLabelText('Bug') as HTMLInputElement
            expect(radioCritico.checked).toBe(true)

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaInput.value).toBe('Ponto crítico identificado')
        })

        it('deveriaCarregarObservacosEquipeParaComentario', () => {
            const comentarioComObservacoes: IComentario = {
                ...mockComentario,
                observacoesPontoCritico: null,
                observacoes_equipe: 'Observação da equipe'
            }

            render(
                <SituacaoModal
                    open={true}
                    item={comentarioComObservacoes}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioNaoAnalisado = screen.getByLabelText('Pendente') as HTMLInputElement
            expect(radioNaoAnalisado.checked).toBe(true)

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaInput.value).toBe('Observação da equipe')
        })
    })

    describe('Comportamento com showResolvido', () => {
        it('deveriaRespeitarShowResolvidoFalse', () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                    showResolvido={false}
                />
            )

            expect(screen.queryByLabelText('Arquivar')).not.toBeInTheDocument()
        })
    })

    describe('Integrações de Múltiplas Mudanças', () => {
        it('deveriaRegistrarMultiplasMudancas', async () => {
            render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioCritico = screen.getByLabelText('Bug') as HTMLInputElement
            await userEvent.click(radioCritico)

            const notaInput = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            await userEvent.click(notaInput)
            await userEvent.type(notaInput, 'Bug crítico')

            const salvarButton = screen.getByRole('button', { name: /Salvar/i })
            await userEvent.click(salvarButton)

            expect(mockOnSave).toHaveBeenCalledWith(mockSolicitacao, 'bug', 'Bug crítico')
        })

        it('deveriaDesabilitarSalvarAoDesfazerMudancas', async () => {
            const solicitacaoComObservacoes: ISolicitacao = {
                ...mockSolicitacao,
                observacoes_equipe: 'Nota original'
            }

            render(
                <SituacaoModal
                    open={true}
                    item={solicitacaoComObservacoes}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const radioEmAnalise = screen.getByLabelText('Verificado') as HTMLInputElement
            expect(radioEmAnalise.checked).toBe(true)

            const radioCritico = screen.getByLabelText('Bug') as HTMLInputElement
            await userEvent.click(radioCritico)

            let salvarButton = screen.getByRole('button', { name: /Salvar/i })
            expect(salvarButton).not.toBeDisabled()

            await userEvent.click(radioEmAnalise)

            salvarButton = screen.getByRole('button', { name: /Salvar/i })
            expect(salvarButton).toBeDisabled()
        })
    })

    describe('Funções Utilitárias - getObservacao', () => {
        it('deveriaRetornarStringVaziaQuandoItemENulo', () => {
            const { rerender } = render(
                <SituacaoModal
                    open={true}
                    item={mockSolicitacao}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            rerender(
                <SituacaoModal
                    open={true}
                    item={null as any}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
        })

        it('deveriaCarregarObservacoesDaSolicitacao', async () => {
            const solicitacaoComObs: ISolicitacao = {
                ...mockSolicitacao,
                observacoes_equipe: 'Observação da solicitação'
            }

            render(
                <SituacaoModal
                    open={true}
                    item={solicitacaoComObs}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const notaField = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaField.value).toBe('Observação da solicitação')
        })

        it('deveriaCarregarObservacoesPontoCriticoQuandoPreenchido', async () => {
            const comentarioComObsPontoCritico: IComentario = {
                ...mockComentario,
                observacoesPontoCritico: 'Observação do ponto crítico'
            }

            render(
                <SituacaoModal
                    open={true}
                    item={comentarioComObsPontoCritico}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const notaField = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaField.value).toBe('Observação do ponto crítico')
        })

        it('deveriaUsarObservacoeEquipeQuandoObsPontoCriticoENulo', async () => {
            const comentarioSemObsPontoCritico: IComentario = {
                ...mockComentario,
                observacoesPontoCritico: null,
                observacoes_equipe: 'Observação da equipe como fallback'
            }

            render(
                <SituacaoModal
                    open={true}
                    item={comentarioSemObsPontoCritico}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const notaField = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaField.value).toBe('Observação da equipe como fallback')
        })

        it('deveriaRetornarStringVaziaQuandoSemObservacoes', async () => {
            const comentarioSemObs: IComentario = {
                ...mockComentario,
                observacoesPontoCritico: null,
                observacoes_equipe: undefined
            }

            render(
                <SituacaoModal
                    open={true}
                    item={comentarioSemObs}
                    onClose={mockOnClose}
                    onSave={mockOnSave}
                />
            )

            const notaField = screen.getByPlaceholderText('Adicione sua nota aqui') as HTMLTextAreaElement
            expect(notaField.value).toBe('')
        })
    })
})
