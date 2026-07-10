import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import GestaoSolicitacoes from 'src/components/sidebar/tickets/help-center/gestao-solicitacoes/GestaoSolicitacoes'

import * as solicitacoesHooks from 'src/hooks/useSolicitacoes'
import * as userInfoHook from 'src/hooks/useUserInfo'
import * as filtroDataHook from 'src/components/sidebar/tickets/utils/useFiltroData'
import * as situacaoHook from 'src/components/sidebar/tickets/utils/useSituacao'
import * as exportSolicitacoesHook from 'src/components/sidebar/tickets/utils/useExportSolicitacoes'

jest.mock('src/hooks/useSolicitacoes')
jest.mock('src/hooks/useUserInfo')
jest.mock('src/components/sidebar/tickets/utils/useFiltroData')
jest.mock('src/components/sidebar/tickets/utils/useSituacao')
jest.mock('src/components/sidebar/tickets/utils/useExportSolicitacoes')

jest.mock('src/components/sidebar/tickets/help-center/help-center-details-modal/HelpCenterDetailsModal', () => ({
    __esModule: true,
    default: ({ open, onClose, onSolicitacaoUpdated }: any) =>
        open ? (
            <div data-testid='help-center-details-modal'>
                <button onClick={onClose}>Fechar Detalhes</button>
                <button onClick={onSolicitacaoUpdated}>Atualizar Solicitação</button>
            </div>
        ) : null
}))

jest.mock('src/components/sidebar/tickets/situacao-select/SituacaoSelect', () => ({
    __esModule: true,
    getSituacaoLabel: (situacao: string) => situacao,
    default: ({ item, onClick }: any) => (
        <button
            data-testid={`situacao-select-${item.id}`}
            onClick={onClick}>
            Situação
        </button>
    )
}))

jest.mock('src/components/sidebar/tickets/situacao-modal/SituacaoModal', () => ({
    __esModule: true,
    default: ({ open, onClose }: any) =>
        open ? (
            <div data-testid='situacao-modal'>
                <button onClick={onClose}>Fechar Situação</button>
            </div>
        ) : null
}))

jest.mock('src/components/sidebar/tickets/utils/dateValidation.utils', () => ({
    formatarData: (value: string) => `DATA:${value}`
}))

jest.mock('src/context/AlertContext', () => ({
    useAlert: jest.fn(() => ({
        handleAlert: jest.fn()
    }))
}))

jest.mock('src/design-system', () => ({
    ButtonUnio: ({ children, onClick, disabled }: any) => (
        <button
            onClick={onClick}
            disabled={disabled}>
            {children}
        </button>
    ),
    CheckboxUnio: ({ checked, indeterminate, onChange }: any) => (
        <input
            type='checkbox'
            checked={!!checked}
            data-indeterminate={indeterminate ? 'true' : 'false'}
            onChange={onChange}
        />
    ),
    FormControlUnio: ({ children, className }: any) => <div className={className}>{children}</div>,
    TextFieldUnio: ({ value, onChange, onKeyPress, onKeyDown, InputProps, placeholder }: any) => (
        <div>
            <input
                value={value}
                onChange={onChange}
                onKeyDown={onKeyDown || onKeyPress}
                placeholder={placeholder}
            />
            {InputProps?.endAdornment}
        </div>
    )
}))

const mockUseTodasSolicitacoes = solicitacoesHooks.useTodasSolicitacoes as jest.MockedFunction<
    typeof solicitacoesHooks.useTodasSolicitacoes
>
const mockUseSolicitacoes = solicitacoesHooks.useSolicitacoes as jest.MockedFunction<
    typeof solicitacoesHooks.useSolicitacoes
>
const mockUseUserInfo = userInfoHook.useUserInfo as jest.MockedFunction<typeof userInfoHook.useUserInfo>
const mockUseFiltroData = filtroDataHook.useFiltroData as jest.MockedFunction<typeof filtroDataHook.useFiltroData>
const mockUseSituacao = situacaoHook.useSituacao as jest.MockedFunction<typeof situacaoHook.useSituacao>
const mockUseExportSolicitacoes = exportSolicitacoesHook.useExportSolicitacoes as jest.MockedFunction<
    typeof exportSolicitacoesHook.useExportSolicitacoes
>

const renderGestaoSolicitacoes = (props: React.ComponentProps<typeof GestaoSolicitacoes> = {}) => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false }
        }
    })

    return render(
        <QueryClientProvider client={queryClient}>
            <GestaoSolicitacoes {...props} />
        </QueryClientProvider>
    )
}

describe('GestaoSolicitacoes', () => {
    const mockRefetch = jest.fn()
    const mockAtualizarSolicitacao = jest.fn()
    const mockAplicarFiltrosData = jest.fn()
    const mockHandleOpenSituacaoModal = jest.fn()
    const mockHandleCloseSituacaoModal = jest.fn()
    const mockHandleSaveSituacao = jest.fn()
    const mockOnClose = jest.fn()
    const mockHandleExport = jest.fn()

    const solicitacaoA = {
        id: 'sol-1',
        tipo: 'problema',
        descricao: 'Primeira solicitação',
        arquivos: ['arquivo-a.pdf'],
        usuario_id: 'u1',
        usuario_nome: 'Maria',
        data_criacao: '2026-03-01T10:00:00.000Z',
        is_critical: false,
        observacoes_equipe: '',
        resolvido: false,
        tem_historico: true
    }

    const solicitacaoB = {
        id: 'sol-2',
        tipo: 'elogio',
        descricao: 'Segunda solicitação',
        arquivos: [],
        usuario_id: 'u2',
        usuario_nome: 'João',
        data_criacao: '2026-03-02T10:00:00.000Z',
        is_critical: false,
        observacoes_equipe: '',
        resolvido: false,
        tem_historico: false
    }

    const setupSolicitacoes = ({
        solicitacoes = [solicitacaoA, solicitacaoB],
        total = 2,
        isLoading = false
    }: {
        solicitacoes?: any[]
        total?: number
        isLoading?: boolean
    } = {}) => {
        mockUseTodasSolicitacoes.mockImplementation(() => ({
            solicitacoes,
            total,
            pagina: 1,
            porPagina: 100,
            totalPaginas: 1,
            isLoading,
            error: null,
            refetch: mockRefetch
        }))
    }

    beforeEach(() => {
        jest.clearAllMocks()

        mockUseUserInfo.mockReturnValue({
            login: 'user@tcu.gov.br',
            name: 'User Test',
            initialLetters: 'UT',
            perfilDev: false,
            perfilDevOrPreview: false,
            perfilPreview: false,
            perfilDashboard: true
        } as any)

        mockUseSolicitacoes.mockReturnValue({
            atualizarSolicitacao: mockAtualizarSolicitacao
        } as any)

        mockUseFiltroData.mockReturnValue({
            periodoInicial: null,
            periodoFinal: null,
            periodoInicialAplicado: undefined,
            periodoFinalAplicado: undefined,
            erroDataInicial: '',
            erroDataFinal: '',
            handleChangePeriodoInicial: jest.fn(),
            handleChangePeriodoFinal: jest.fn(),
            handleLimparDataInicial: jest.fn(),
            handleLimparDataFinal: jest.fn(),
            handleAplicarFiltros: mockAplicarFiltrosData,
            filtrosDesabilitados: false
        })

        mockUseSituacao.mockReturnValue({
            isSituacaoModalOpen: false,
            selectedItemForSituacao: null,
            handleOpenSituacaoModal: mockHandleOpenSituacaoModal,
            handleCloseSituacaoModal: mockHandleCloseSituacaoModal,
            handleSaveSituacao: mockHandleSaveSituacao
        } as any)

        mockUseExportSolicitacoes.mockReturnValue({
            handleExport: mockHandleExport
        } as any)

        mockAtualizarSolicitacao.mockResolvedValue(undefined)

        setupSolicitacoes()
    })

    it('renderiza cabeçalho e botão de fechar quando onClose é informado', () => {
        renderGestaoSolicitacoes({ onClose: mockOnClose })

        expect(screen.getByText('Gestão de solicitações')).toBeInTheDocument()

        const closeIcon = document.querySelector('.icon-x')
        expect(closeIcon).toBeInTheDocument()

        const closeButton = closeIcon?.closest('button')
        expect(closeButton).toBeInTheDocument()
        fireEvent.click(closeButton as Element)
        expect(mockOnClose).toHaveBeenCalledTimes(1)
    })

    it('exibe loading quando isLoading é true', () => {
        setupSolicitacoes({ isLoading: true, solicitacoes: [] })

        renderGestaoSolicitacoes()

        expect(screen.getByText('Carregando solicitações...')).toBeInTheDocument()
    })

    it('exibe estado vazio quando não há solicitações', () => {
        setupSolicitacoes({ solicitacoes: [], total: 0 })

        renderGestaoSolicitacoes()

        expect(screen.getByText('Nenhuma solicitação encontrada')).toBeInTheDocument()
    })

    it('renderiza linhas e dados principais da tabela', () => {
        renderGestaoSolicitacoes()

        expect(screen.getByText('Relatar problemas')).toBeInTheDocument()
        expect(screen.getByText('Fazer elogio')).toBeInTheDocument()
        expect(screen.getByText('Maria')).toBeInTheDocument()
        expect(screen.getByText('João')).toBeInTheDocument()
        expect(screen.getByText('Primeira solicitação')).toBeInTheDocument()
        expect(screen.getByText('Segunda solicitação')).toBeInTheDocument()
        expect(screen.getByText('Sem anexo')).toBeInTheDocument()
    })

    it('abre modal de detalhes ao clicar na linha da solicitação', () => {
        renderGestaoSolicitacoes()

        fireEvent.click(screen.getByText('Primeira solicitação'))

        expect(screen.getByTestId('help-center-details-modal')).toBeInTheDocument()
    })

    it('seleciona linha e atualiza contador de itens selecionados', () => {
        renderGestaoSolicitacoes()

        const checkboxes = screen.getAllByRole('checkbox')
        fireEvent.click(checkboxes[1])

        expect(screen.getByText('1 itens selecionados')).toBeInTheDocument()
    })

    it('seleciona todos os itens pelo checkbox do cabeçalho', () => {
        renderGestaoSolicitacoes()

        const checkboxes = screen.getAllByRole('checkbox')
        fireEvent.click(checkboxes[0])

        expect(screen.getByText('2 itens selecionados')).toBeInTheDocument()
    })

    it('atualiza solicitação a partir do modal de detalhes', async () => {
        renderGestaoSolicitacoes()

        fireEvent.click(screen.getByText('Primeira solicitação'))
        fireEvent.click(screen.getByRole('button', { name: 'Atualizar Solicitação' }))

        await waitFor(() => {
            expect(mockRefetch).toHaveBeenCalledTimes(1)
        })
    })

    it('aplica filtros ao clicar em "Aplicar filtros"', () => {
        renderGestaoSolicitacoes()

        fireEvent.click(screen.getByRole('button', { name: 'Aplicar filtros' }))

        expect(mockAplicarFiltrosData).toHaveBeenCalledTimes(1)
        expect(mockRefetch).toHaveBeenCalled()
    })

    it('aplica filtros ao pressionar Enter no campo de busca', () => {
        renderGestaoSolicitacoes()

        const inputBusca = screen.getByPlaceholderText('Digite para buscar...')
        fireEvent.change(inputBusca, { target: { value: 'erro' } })
        fireEvent.keyDown(inputBusca, { key: 'Enter', code: 'Enter', charCode: 13 })

        expect(mockAplicarFiltrosData).toHaveBeenCalledTimes(1)
        expect(mockRefetch).toHaveBeenCalled()
    })

    it('aciona abertura de situação ao clicar no seletor de situação da linha', () => {
        renderGestaoSolicitacoes()

        fireEvent.click(screen.getByTestId('situacao-select-sol-1'))

        expect(mockHandleOpenSituacaoModal).toHaveBeenCalledWith(
            expect.objectContaining({ id: 'sol-1', tipo: 'problema' })
        )
    })
})
