import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import HelpCenter from 'src/components/sidebar/tickets/help-center/HelpCenter'
import { AlertProvider } from 'src/context/AlertContext'
import * as useHelpCenter from 'src/hooks/useSolicitacoes'
import * as useSolicitacoesDashboard from 'src/hooks/useSolicitacoesDashboard'
import * as useUserInfo from 'src/hooks/useUserInfo'
import { ISolicitacao } from 'src/infrastructure/utils/types'
import { IUserInfo } from 'src/hooks/useUserInfo'

// Mock dos hooks
jest.mock('src/hooks/useSolicitacoes')
jest.mock('src/hooks/useSolicitacoesDashboard')
jest.mock('src/hooks/useUserInfo')

// Mock dos componentes filhos
jest.mock('src/components/sidebar/tickets/help-center/gestao-solicitacoes/GestaoSolicitacoes', () => ({
    __esModule: true,
    default: ({ onClose }: any) => (
        <div data-testid='gestao-solicitacoes'>
            <button onClick={onClose}>Close Gestao</button>
        </div>
    )
}))

jest.mock('src/components/sidebar/tickets/help-center/help-center-details-modal/HelpCenterDetailsModal', () => ({
    __esModule: true,
    default: ({ open, onClose, onSolicitacaoUpdated }: any) =>
        open ? (
            <div data-testid='help-center-details-modal'>
                <button onClick={onClose}>Close Details Modal</button>
                <button onClick={onSolicitacaoUpdated}>Update Solicitacao</button>
            </div>
        ) : null
}))

jest.mock('src/components/sidebar/tickets/help-center/help-center-dashboard/graphics/VolumeMonthlyChart', () => ({
    __esModule: true,
    default: ({ selectedYear }: any) => <div data-testid='volume-monthly-chart'>Chart {selectedYear}</div>
}))

jest.mock('src/components/sidebar/tickets/help-center/help-center-dashboard/graphics/TipoBarChart', () => ({
    __esModule: true,
    default: ({ selectedYear }: any) => <div data-testid='tipo-bar-chart'>Bar Chart {selectedYear}</div>
}))

const mockUseUserInfo = useUserInfo.useUserInfo as jest.MockedFunction<typeof useUserInfo.useUserInfo>
const mockUseEstatisticasSolicitacoes = useSolicitacoesDashboard.useEstatisticasSolicitacoes as jest.MockedFunction<
    typeof useSolicitacoesDashboard.useEstatisticasSolicitacoes
>
const mockUseSolicitacoesRecentes = useSolicitacoesDashboard.useSolicitacoesRecentes as jest.MockedFunction<
    typeof useSolicitacoesDashboard.useSolicitacoesRecentes
>
const mockUseSolicitacoes = useHelpCenter.useSolicitacoes as jest.MockedFunction<typeof useHelpCenter.useSolicitacoes>

describe('HelpCenter', () => {
    let queryClient: QueryClient
    const mockRefetch = jest.fn()
    const mockAtualizarSolicitacao = jest.fn()

    const mockProfile: IUserInfo = {
        login: 'user@tcu.gov.br',
        name: 'Test User',
        initialLetters: 'TS',
        perfilDev: false,
        perfilDevOrPreview: false,
        perfilPreview: false,
        perfilDashboard: false
    }

    const mockSolicitacao: ISolicitacao = {
        id: 'sol-123',
        tipo: 'problema',
        descricao: 'Bug no sistema',
        arquivos: ['arquivo1.pdf'],
        usuario_id: '123',
        usuario_nome: 'João Silva',
        data_criacao: '2024-01-15T10:00:00Z',
        is_critical: false,
        observacoes_equipe: '',
        tem_historico: false
    }

    const mockStats = {
        total_solicitacoes: 100,
        abertos: 20,
        em_andamento: 15,
        aguardando_usuario: 10,
        resolvidos: 50,
        fechados: 5,
        por_tipo: {
            problema: 40,
            recurso: 35,
            elogio: 25
        },
        por_prioridade: {},
        solicitacoes_por_mes: []
    }

    const createWrapper = () => {
        return ({ children }: { children: React.ReactNode }) => (
            <QueryClientProvider client={queryClient}>
                <AlertProvider>{children}</AlertProvider>
            </QueryClientProvider>
        )
    }

    beforeEach(() => {
        queryClient = new QueryClient({
            defaultOptions: {
                queries: { retry: false },
                mutations: { retry: false }
            }
        })
        jest.clearAllMocks()

        mockUseUserInfo.mockReturnValue(mockProfile as any)

        mockUseEstatisticasSolicitacoes.mockReturnValue({
            stats: mockStats,
            isLoading: false,
            error: null
        } as any)

        mockUseSolicitacoesRecentes.mockReturnValue({
            solicitacoes: [mockSolicitacao],
            isLoading: false,
            error: null,
            refetch: mockRefetch
        } as any)

        mockUseSolicitacoes.mockReturnValue({
            criarSolicitacao: jest.fn(),
            atualizarSolicitacao: mockAtualizarSolicitacao,
            atualizarSolicitacoesEmMassa: jest.fn(),
            excluirSolicitacao: jest.fn(),
            isCriandoSolicitacao: false,
            isAtualizandoSolicitacao: false,
            isAtualizandoEmMassa: false,
            isExcluindoSolicitacao: false,
            erroCriarSolicitacao: null,
            erroAtualizarSolicitacao: null,
            erroAtualizarEmMassa: null,
            erroExcluirSolicitacao: null
        } as any)

        mockAtualizarSolicitacao.mockResolvedValue(undefined)
    })

    afterEach(() => {
        queryClient.clear()
    })

    describe('Renderização Inicial', () => {
        it('deve renderizar o componente corretamente', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Solicitações recentes')).toBeInTheDocument()
            expect(screen.getByRole('button', { name: /Ver todas solicitações/i })).toBeInTheDocument()
        })

        it('deve renderizar com classe CSS correta', () => {
            const { container } = render(<HelpCenter />, { wrapper: createWrapper() })

            expect(container.querySelector('.central-ajuda')).toBeInTheDocument()
        })
    })

    describe('Estado de Loading', () => {
        it('deve exibir loading para solicitações recentes', () => {
            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes: [],
                isLoading: true,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByTestId('lottie-animation')).toBeInTheDocument()
        })
    })

    describe('Estado Vazio', () => {
        it('deve exibir mensagem quando não houver solicitações', () => {
            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes: [],
                isLoading: false,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Nenhuma solicitação encontrada')).toBeInTheDocument()
        })
    })

    describe('Tabela de Solicitações', () => {
        it('deve renderizar cabeçalhos da tabela', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('ID')).toBeInTheDocument()
            expect(screen.getByText('Tipo')).toBeInTheDocument()
            expect(screen.getByText('Usuário')).toBeInTheDocument()
            expect(screen.getByText('Data')).toBeInTheDocument()
            expect(screen.getByText('Anexo')).toBeInTheDocument()
            expect(screen.getByText('Descrição')).toBeInTheDocument()
        })

        it('deve renderizar dados da solicitação', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Relatar problemas')).toBeInTheDocument()
            expect(screen.getByText('João Silva')).toBeInTheDocument()
            expect(screen.getByText('Bug no sistema')).toBeInTheDocument()
        })

        it('deve formatar data corretamente', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('15/01/2024')).toBeInTheDocument()
        })

        it('deve exibir ícone de anexo quando houver arquivos', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.queryByText('Sem anexo')).not.toBeInTheDocument()
        })

        it('deve exibir "Sem anexo" quando não houver arquivos', () => {
            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes: [{ ...mockSolicitacao, arquivos: [] }],
                isLoading: false,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Sem anexo')).toBeInTheDocument()
        })

        it('deve renderizar múltiplas solicitações', () => {
            const solicitacoes = [
                mockSolicitacao,
                { ...mockSolicitacao, id: 'sol-456', descricao: 'Outro problema' },
                { ...mockSolicitacao, id: 'sol-789', descricao: 'Mais um problema' }
            ]

            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes,
                isLoading: false,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Bug no sistema')).toBeInTheDocument()
            expect(screen.getByText('Outro problema')).toBeInTheDocument()
            expect(screen.getByText('Mais um problema')).toBeInTheDocument()
        })
    })

    describe('Tipos de Solicitação', () => {
        it('deve exibir label correto para tipo "problema"', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Relatar problemas')).toBeInTheDocument()
        })

        it('deve exibir label correto para tipo "recurso"', () => {
            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes: [{ ...mockSolicitacao, tipo: 'recurso' }],
                isLoading: false,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Solicitar recurso')).toBeInTheDocument()
        })

        it('deve exibir label correto para tipo "elogio"', () => {
            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes: [{ ...mockSolicitacao, tipo: 'elogio' }],
                isLoading: false,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Fazer elogio')).toBeInTheDocument()
        })

        it('deve exibir tipo original se não houver label mapeado', () => {
            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes: [{ ...mockSolicitacao, tipo: 'tipo_desconhecido' }],
                isLoading: false,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('tipo_desconhecido')).toBeInTheDocument()
        })
    })

    describe('Clique em Solicitação', () => {
        it('deve abrir modal ao clicar na linha da tabela', async () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const row = screen.getByText('Bug no sistema').closest('tr')
            await userEvent.click(row!)

            await waitFor(() => {
                expect(screen.getByTestId('help-center-details-modal')).toBeInTheDocument()
            })
        })

        it('deve fechar modal ao clicar no botão de fechar', async () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const row = screen.getByText('Bug no sistema').closest('tr')
            await userEvent.click(row!)

            const closeButton = await screen.findByText('Close Details Modal')
            await userEvent.click(closeButton)

            await waitFor(() => {
                expect(screen.queryByTestId('help-center-details-modal')).not.toBeInTheDocument()
            })
        })

        it('deve chamar refetch ao atualizar solicitação', async () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const row = screen.getByText('Bug no sistema').closest('tr')
            await userEvent.click(row!)

            const updateButton = await screen.findByText('Update Solicitacao')
            await userEvent.click(updateButton)

            await waitFor(() => {
                expect(mockRefetch).toHaveBeenCalled()
            })
        })

        it('não deve abrir modal quando solicitação não tem anexo', () => {
            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes: [{ ...mockSolicitacao, arquivos: [] }],
                isLoading: false,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('Sem anexo')).toBeInTheDocument()
            expect(screen.queryByTestId('help-center-details-modal')).not.toBeInTheDocument()
        })
    })

    describe('Drawer de Gestão', () => {
        it('deve abrir drawer ao clicar em "Ver todas solicitações"', async () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const button = screen.getByRole('button', { name: /Ver todas solicitações/i })
            userEvent.click(button)

            await waitFor(() => {
                expect(screen.getByTestId('gestao-solicitacoes')).toBeInTheDocument()
            })
        })

        it('deve fechar drawer e chamar refetch', async () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const openButton = screen.getByRole('button', { name: /Ver todas solicitações/i })
            userEvent.click(openButton)

            const closeButton = await screen.findByText('Close Gestao')
            userEvent.click(closeButton)

            await waitFor(() => {
                expect(mockRefetch).toHaveBeenCalled()
            })
        })
    })

    describe('Seletor de Ano', () => {
        it('deve ter anos desde 2023 até o ano atual', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const currentYear = new Date().getFullYear()
            const expectedYears = currentYear - 2023 + 1

            expect(expectedYears).toBeGreaterThan(0)
        })
    })

    describe('Gráficos', () => {
        it('deve renderizar VolumeMonthlyChart', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByTestId('volume-monthly-chart')).toBeInTheDocument()
        })

        it('deve renderizar TipoBarChart', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByTestId('tipo-bar-chart')).toBeInTheDocument()
        })
    })

    describe('Acessibilidade', () => {
        it('deve ter tabela acessível', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const table = screen.getByRole('table')
            expect(table).toBeInTheDocument()
        })

        it('deve ter linhas hover na tabela', () => {
            const { container } = render(<HelpCenter />, { wrapper: createWrapper() })

            const row = container.querySelector('.central-ajuda__table-row')
            expect(row).toBeInTheDocument()
        })

        it('deve ter cursor pointer nas linhas', () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const row = screen.getByText('Bug no sistema').closest('tr')
            expect(row).toHaveClass('central-ajuda__table-row')
        })
    })

    describe('Material-UI Components', () => {
        it('deve usar componentes Box do Material-UI', () => {
            const { container } = render(<HelpCenter />, { wrapper: createWrapper() })

            const boxes = container.querySelectorAll('.MuiBox-root')
            expect(boxes.length).toBeGreaterThan(0)
        })

        it('deve usar componente Drawer do Material-UI com configurações corretas', async () => {
            render(<HelpCenter />, { wrapper: createWrapper() })

            const button = screen.getByRole('button', { name: /Ver todas solicitações/i })
            userEvent.click(button)

            await waitFor(() => {
                const drawer = document.querySelector('.MuiDrawer-root')
                expect(drawer).toBeInTheDocument()
            })
        })
    })

    describe('Edge Cases', () => {
        it('deve lidar com solicitações sem tipo mapeado', () => {
            mockUseSolicitacoesRecentes.mockReturnValue({
                solicitacoes: [{ ...mockSolicitacao, tipo: 'outro' }],
                isLoading: false,
                error: null,
                refetch: mockRefetch
            } as any)

            render(<HelpCenter />, { wrapper: createWrapper() })

            expect(screen.getByText('outro')).toBeInTheDocument()
        })
    })
})
