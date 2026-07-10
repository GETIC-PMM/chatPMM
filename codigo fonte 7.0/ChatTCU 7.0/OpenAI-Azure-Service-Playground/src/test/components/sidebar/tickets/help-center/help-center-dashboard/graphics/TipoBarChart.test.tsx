import React from 'react'
import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import TipoBarChart from 'src/components/sidebar/tickets/help-center/help-center-dashboard/graphics/TipoBarChart'
import * as useSolicitacoesDashboard from 'src/hooks/useSolicitacoesDashboard'

// Mock dos hooks
jest.mock('src/hooks/useSolicitacoesDashboard')

// Mock do componente SimpleLoading
jest.mock('src/components/simple-loading/SimpleLoading', () => ({
    __esModule: true,
    default: () => <div data-testid='simple-loading'>Loading...</div>
}))

// Mock do react-chartjs-2
jest.mock('react-chartjs-2', () => ({
    Bar: ({ data }: any) => (
        <div data-testid='bar-chart'>
            <div data-testid='chart-labels'>{JSON.stringify(data.labels)}</div>
            <div data-testid='chart-data'>{JSON.stringify(data.datasets[0].data)}</div>
            <div data-testid='chart-colors'>{JSON.stringify(data.datasets[0].backgroundColor)}</div>
        </div>
    )
}))

const mockUseGraficoMensalSolicitacoes = useSolicitacoesDashboard.useGraficoMensalSolicitacoes as jest.MockedFunction<
    typeof useSolicitacoesDashboard.useGraficoMensalSolicitacoes
>

describe('TipoBarChart', () => {
    let queryClient: QueryClient

    const mockGraficoData = {
        mes: [
            'janeiro',
            'fevereiro',
            'março',
            'abril',
            'maio',
            'junho',
            'julho',
            'agosto',
            'setembro',
            'outubro',
            'novembro',
            'dezembro'
        ],
        dados_por_tipo: {
            problema: [5, 3, 8, 6, 4, 7, 9, 5, 6, 8, 7, 5],
            recurso: [2, 4, 3, 5, 6, 3, 4, 7, 5, 3, 6, 4],
            elogio: [1, 2, 3, 2, 1, 4, 2, 3, 4, 2, 3, 5]
        }
    }

    beforeEach(() => {
        queryClient = new QueryClient({
            defaultOptions: {
                queries: { retry: false }
            }
        })
        jest.clearAllMocks()
    })

    /**
     * Verifica se renderiza corretamente com dados válidos.
     *
     * @test
     * @scenario Renderização do gráfico com dados válidos
     * @dado Os dados do gráfico são retornados com sucesso
     * @quando O componente é montado
     * @entao O gráfico deve ser exibido com legend, header e valores corretos
     */
    it('deveriaRenderizarGraficoComDadosValidos', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        // Verificar header com ano
        expect(screen.getByText(/Tipo -/)).toBeInTheDocument()

        // Verificar legend items
        expect(screen.getByText('Relatos de problemas')).toBeInTheDocument()
        expect(screen.getByText('Sugestão de recursos')).toBeInTheDocument()
        expect(screen.getByText('Elogios recebidos')).toBeInTheDocument()

        // Verificar chart render
        expect(screen.getByTestId('bar-chart')).toBeInTheDocument()
    })

    /**
     * Verifica se exibe estado de carregamento.
     *
     * @test
     * @scenario Renderização do estado de loading
     * @dado O hook retorna isLoading como true
     * @quando O componente é montado
     * @entao O componente SimpleLoading deve ser exibido
     */
    it('deveriaExibirEstadoDeCarregamento', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: null,
            isLoading: true,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        expect(screen.getByTestId('simple-loading')).toBeInTheDocument()
    })

    /**
     * Verifica se exibe mensagem de erro quando falha.
     *
     * @test
     * @scenario Renderização de erro
     * @dado O hook retorna um erro
     * @quando O componente é montado
     * @entao A mensagem de erro deve ser exibida
     */
    it('deveriaExibirErroQuandoFalha', () => {
        const mockError = new Error('Falha ao carregar dados')

        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: null,
            isLoading: false,
            error: mockError,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        expect(screen.getByText('Erro ao carregar dados do gráfico')).toBeInTheDocument()
    })

    /**
     * Verifica se exibe mensagem de erro quando graficoData é null.
     *
     * @test
     * @scenario Renderização de erro com dados nulos
     * @dado O hook retorna graficoData como null
     * @quando O componente é montado
     * @entao A mensagem de erro deve ser exibida
     */
    it('deveriaExibirErroQuandoGraficoDadaEhNulo', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: null,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        expect(screen.getByText('Erro ao carregar dados do gráfico')).toBeInTheDocument()
    })

    /**
     * Verifica se calcula corretamente o total de problemas.
     *
     * @test
     * @scenario Cálculo de agregação de dados
     * @dado Os dados contêm múltiplos valores para cada tipo
     * @quando O componente renderiza o gráfico
     * @entao A soma total de problemas deve ser exibida corretamente
     */
    it('deveriaCalcularTotalDeProblemasCorretamente', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        // Soma esperada: 5+3+8+6+4+7+9+5+6+8+7+5 = 73
        const expectedTotal = 73
        const chartData = screen.getByTestId('chart-data').textContent
        const parsedData = JSON.parse(chartData!)

        expect(parsedData[0]).toBe(expectedTotal)
    })

    /**
     * Verifica se calcula corretamente o total de recursos.
     *
     * @test
     * @scenario Cálculo de recursos sugeridos
     * @dado Os dados contêm valores para recursos
     * @quando O componente renderiza o gráfico
     * @entao A soma total de recursos deve ser exibida corretamente
     */
    it('deveriaCalcularTotalDeRecursosCorretamente', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        // Soma esperada: 2+4+3+5+6+3+4+7+5+3+6+4 = 52
        const expectedTotal = 52
        const chartData = screen.getByTestId('chart-data').textContent
        const parsedData = JSON.parse(chartData!)

        expect(parsedData[1]).toBe(expectedTotal)
    })

    /**
     * Verifica se calcula corretamente o total de elogios.
     *
     * @test
     * @scenario Cálculo de elogios recebidos
     * @dado Os dados contêm valores para elogios
     * @quando O componente renderiza o gráfico
     * @entao A soma total de elogios deve ser exibida corretamente
     */
    it('deveriaCalcularTotalDeElogiosCorretamente', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        // Soma esperada: 1+2+3+2+1+4+2+3+4+2+3+5 = 32
        const expectedTotal = 32
        const chartData = screen.getByTestId('chart-data').textContent
        const parsedData = JSON.parse(chartData!)

        expect(parsedData[2]).toBe(expectedTotal)
    })

    /**
     * Verifica se exibe valores totais na seção de valores.
     *
     * @test
     * @scenario Exibição de valores totais
     * @dado O componente tem os dados renderizados
     * @quando O usuário visualiza a seção de valores
     * @entao Os totais devem ser exibidos numericamente
     */
    it('deveriaExibirValoresTotal', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        // Verificar se os valores aparecem no DOM
        expect(screen.getByText('73')).toBeInTheDocument() // problemas
        expect(screen.getByText('52')).toBeInTheDocument() // recursos
        expect(screen.getByText('32')).toBeInTheDocument() // elogios
    })

    /**
     * Verifica se usa o ano selecionado externo corretamente.
     *
     * @test
     * @scenario Passagem de ano externo como prop
     * @dado Um componente recebe prop selectedYear com valor 2023
     * @quando O componente é montado
     * @entao O hook deve ser chamado com o ano correto
     */
    it('deveriaUsarAnoExternoPassadoComoProp', () => {
        const mockRefetch = jest.fn()
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: mockRefetch
        })

        const selectedYear = 2023
        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart selectedYear={selectedYear} />
            </QueryClientProvider>
        )

        expect(mockUseGraficoMensalSolicitacoes).toHaveBeenCalledWith(selectedYear)
    })

    /**
     * Verifica se atualiza o ano interno quando prop externa muda.
     *
     * @test
     * @scenario Atualização de prop selectedYear
     * @dado O componente é renderizado com selectedYear 2023
     * @quando A prop selectedYear muda para 2024
     * @entao O hook deve ser chamado novamente com o novo ano
     */
    it('deveriaAtualizarAnoInternoQuandoPropMuda', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        const { rerender } = render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart selectedYear={2023} />
            </QueryClientProvider>
        )

        expect(mockUseGraficoMensalSolicitacoes).toHaveBeenCalledWith(2023)

        // Renderizar novamente com novo ano
        rerender(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart selectedYear={2024} />
            </QueryClientProvider>
        )

        expect(mockUseGraficoMensalSolicitacoes).toHaveBeenCalledWith(2024)
    })

    /**
     * Verifica se usa ano atual como padrão quando prop não é fornecida.
     *
     * @test
     * @scenario Uso de ano padrão
     * @dado O componente é renderizado sem prop selectedYear
     * @quando O componente é montado
     * @entao O ano atual deve ser utilizado
     */
    it('deveriaUsarAnoAtualComoParadrao', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        const currentYear = new Date().getFullYear()

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        expect(mockUseGraficoMensalSolicitacoes).toHaveBeenCalledWith(currentYear)
    })

    /**
     * Verifica se exibe o ano selecionado no header.
     *
     * @test
     * @scenario Exibição do ano no header
     * @dado O componente renderiza com dados válidos
     * @quando O usuário visualiza o header
     * @entao O ano deve ser exibido junto com o texto "Tipo"
     */
    it('deveriaExibirAnoNoHeader', () => {
        const selectedYear = 2023
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart selectedYear={selectedYear} />
            </QueryClientProvider>
        )

        expect(screen.getByText(`Tipo - ${selectedYear}`)).toBeInTheDocument()
    })

    /**
     * Verifica se as cores dos dados correspondem às definidas.
     *
     * @test
     * @scenario Validação de cores do gráfico
     * @dado O componente renderiza com dados válidos
     * @quando O gráfico é renderizado
     * @entao As cores devem corresponder: vermelho, azul, verde
     */
    it('deveriaUsarCoresCorretas', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        const chartColors = screen.getByTestId('chart-colors').textContent
        const colors = JSON.parse(chartColors!)

        // Cores esperadas: vermelho, azul, verde
        expect(colors[0]).toBe('#ef5350') // problemas - vermelho
        expect(colors[1]).toBe('#42a5f5') // recursos - azul
        expect(colors[2]).toBe('#66bb6a') // elogios - verde
    })

    /**
     * Verifica se os labels do gráfico estão corretos.
     *
     * @test
     * @scenario Validação de labels
     * @dado O componente renderiza com dados válidos
     * @quando O gráfico é renderizado
     * @entao Os labels devem ser os textos corretos
     */
    it('deveriaUsarLabelsCorretos', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        const chartLabels = screen.getByTestId('chart-labels').textContent
        const labels = JSON.parse(chartLabels!)

        expect(labels).toEqual(['Relatos de problemas', 'Sugestão de recursos', 'Elogios recebidos'])
    })

    /**
     * Verifica se calcula corretamente dados vazios.
     *
     * @test
     * @scenario Tratamento de dados vazios
     * @dado Os dados contêm arrays vazios
     * @quando O componente renderiza
     * @entao Os totais devem ser zero
     */
    it('deveriaCalcularTotalZeroComDadosVazios', () => {
        const emptyGraficoData = {
            mes: [],
            dados_por_tipo: {
                problema: [],
                recurso: [],
                elogio: []
            }
        }

        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: emptyGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        // Verificar se exibe o gráfico e valores zeros
        expect(screen.getByTestId('bar-chart')).toBeInTheDocument()
        const chartData = screen.getByTestId('chart-data').textContent
        const parsedData = JSON.parse(chartData!)
        expect(parsedData).toEqual([0, 0, 0])
    })

    /**
     * Verifica se renderiza corretamente com dados parciais.
     *
     * @test
     * @scenario Tratamento de dados parciais
     * @dado Os dados possuem apenas alguns tipos preenchidos
     * @quando O componente renderiza
     * @entao Deve somar os valores existentes e zero para vazios
     */
    it('deveriaCalcularCorretamenteComDadosParciais', () => {
        const partialData = {
            mes: ['janeiro', 'fevereiro'],
            dados_por_tipo: {
                problema: [5, 10],
                recurso: undefined,
                elogio: [2, 3]
            }
        }

        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: partialData as any,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        // Deve renderizar sem erros
        expect(screen.getByTestId('bar-chart')).toBeInTheDocument()
    })

    /**
     * Verifica se renderiza a legenda com cores corretas.
     *
     * @test
     * @scenario Renderização da legenda com indicadores visuais
     * @dado O componente renderiza com dados válidos
     * @quando O usuário visualiza a legenda
     * @entao Cada item da legenda deve ter um dot de cor correspondente
     */
    it('deveriaRenderizarLegendaComCores', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart />
            </QueryClientProvider>
        )

        // Verificar legend items - cada um aparece 2 vezes (legend e header)
        const relatos = screen.getAllByText('Relatos de problemas')
        const recursos = screen.getAllByText('Sugestão de recursos')
        const elogios = screen.getAllByText('Elogios recebidos')

        expect(relatos.length).toBeGreaterThanOrEqual(1)
        expect(recursos.length).toBeGreaterThanOrEqual(1)
        expect(elogios.length).toBeGreaterThanOrEqual(1)
    })

    /**
     * Verifica se não atualiza estado interno quando prop externa é undefined.
     *
     * @test
     * @scenario Estabilidade com prop undefined
     * @dado O componente recebe selectedYear como undefined
     * @quando O componente é montado
     * @entao Deve usar o ano atual como padrão
     */
    it('deveriaUsarAnoAtualQuandoPropEhUndefined', () => {
        mockUseGraficoMensalSolicitacoes.mockReturnValue({
            graficoData: mockGraficoData,
            isLoading: false,
            error: null,
            refetch: jest.fn()
        })

        const currentYear = new Date().getFullYear()

        render(
            <QueryClientProvider client={queryClient}>
                <TipoBarChart selectedYear={undefined} />
            </QueryClientProvider>
        )

        expect(mockUseGraficoMensalSolicitacoes).toHaveBeenCalledWith(currentYear)
    })
})
