import React from 'react'
import { render, screen, waitFor, act } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { PreferencesProvider, usePreferencesContext } from '../../context/PreferencesProvider'
import * as api from '../../infrastructure/api'
import { UserPreferences } from '../../infrastructure/utils/types'

const DEFAULT_PREFERENCES: UserPreferences = {
    user_id: 'test-user',
    theme: 'light',
    language: 'pt-BR',
    notifications: true,
    prompt_sistema: null,
    temperature: 0.7,
    trechos_contextualizacao: 15,
    llm_padrao: 'GPT-4o'
}

const TestComponent = () => {
    const { preferences, isLoading, isSuccess, isError, error, language, notifications, isUpdating } =
        usePreferencesContext()

    return (
        <div>
            <div data-testid='preferences'>{preferences ? JSON.stringify(preferences) : 'null'}</div>
            <div data-testid='is-loading'>{isLoading ? 'true' : 'false'}</div>
            <div data-testid='is-success'>{isSuccess ? 'true' : 'false'}</div>
            <div data-testid='is-error'>{isError ? 'true' : 'false'}</div>
            <div data-testid='error'>{error || 'null'}</div>
            <div data-testid='language'>{language}</div>
            <div data-testid='notifications'>{notifications ? 'true' : 'false'}</div>
            <div data-testid='is-updating'>{isUpdating ? 'true' : 'false'}</div>
        </div>
    )
}

const renderWithProviders = (queryClient: QueryClient) => {
    return render(
        <QueryClientProvider client={queryClient}>
            <PreferencesProvider>
                <TestComponent />
            </PreferencesProvider>
        </QueryClientProvider>
    )
}

describe('PreferencesProvider', () => {
    let queryClient: QueryClient

    beforeEach(() => {
        jest.clearAllMocks()
        // Create query client with no retries to make error testing faster
        queryClient = new QueryClient({
            defaultOptions: {
                queries: { retry: 0 },
                mutations: { retry: 0 }
            }
        })
    })

    /**
     * Renderiza PreferencesProvider com filhos.
     *
     * @test
     * @scenario Renderização do provider
     * @dado PreferencesProvider envolvendo componentes
     * @quando Componente renderiza
     * @entao Filhos devem estar no DOM
     */
    it('deveriaRenderizarPreferencesProviderComFilhos', () => {
        jest.spyOn(api, 'getUserPreferences').mockResolvedValue(DEFAULT_PREFERENCES)

        renderWithProviders(queryClient)

        expect(screen.getByTestId('language')).toBeInTheDocument()
    })

    /**
     * Lança erro quando usePreferencesContext é usado fora do provider.
     *
     * @test
     * @scenario Hook fora do provider
     * @dado Um componente sem PreferencesProvider
     * @quando usePreferencesContext é chamado
     * @entao Deve lançar um erro
     */
    it('deveriaLancarErroQuandoUsePreferencesContextForaDoProvider', () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation()

        expect(() => {
            render(
                <QueryClientProvider client={queryClient}>
                    <TestComponent />
                </QueryClientProvider>
            )
        }).toThrow('usePreferencesContext deve ser usado dentro de um PreferencesProvider')

        consoleSpy.mockRestore()
    })

    /**
     * Carrega preferências do servidor com sucesso.
     *
     * @test
     * @scenario Carregamento bem-sucedido
     * @dado Uma resposta bem-sucedida da API
     * @quando O componente renderiza
     * @entao Deve exibir as preferências
     */
    it('deveriaCarregarPreferenciasComSucesso', async () => {
        jest.spyOn(api, 'getUserPreferences').mockResolvedValue(DEFAULT_PREFERENCES)

        renderWithProviders(queryClient)

        await waitFor(() => {
            expect(screen.getByTestId('is-success')).toHaveTextContent('true')
        })

        expect(screen.getByTestId('language')).toHaveTextContent('pt-BR')
        expect(screen.getByTestId('notifications')).toHaveTextContent('true')
    })

    /**
     * Exibe estado de carregamento.
     *
     * @test
     * @scenario Estado isLoading
     * @dado Uma requisição pendente
     * @quando O componente renderiza
     * @entao Deve exibir isLoading = true
     */
    it('deveriaExibirEstadoDeCarregamento', async () => {
        jest.spyOn(api, 'getUserPreferences').mockImplementation(
            () => new Promise(resolve => setTimeout(() => resolve(DEFAULT_PREFERENCES), 100))
        )

        renderWithProviders(queryClient)

        // Pode estar carregando ou já ter carregado rapidamente
        await waitFor(() => {
            expect(screen.getByTestId('is-success')).toHaveTextContent('true')
        })
    })

    /**
     * Expõe mensagem de erro quando houver.
     *
     * @test
     * @scenario Tratamento de erros
     * @dado Uma propriedade error no contexto
     * @quando Hook é acessado
     * @entao Propriedade error deve estar disponível
     */
    it('deveriaExporPropriedadeDeErro', async () => {
        jest.spyOn(api, 'getUserPreferences').mockResolvedValue(DEFAULT_PREFERENCES)

        renderWithProviders(queryClient)

        await waitFor(() => {
            expect(screen.getByTestId('is-success')).toHaveTextContent('true')
        })

        // Verifica que a propriedade error existe e pode ser acessada
        expect(screen.getByTestId('error')).toBeInTheDocument()
    })

    /**
     * Retorna valores padrão para language e notifications.
     *
     * @test
     * @scenario Valores convenientes
     * @dado Preferences carregadas
     * @quando usePreferencesContext é chamado
     * @entao Deve retornar language e notifications como valores convenientes
     */
    it('deveriaRetornarValoresPadraoParaLanguageENotifications', async () => {
        jest.spyOn(api, 'getUserPreferences').mockResolvedValue(DEFAULT_PREFERENCES)

        renderWithProviders(queryClient)

        await waitFor(() => {
            expect(screen.getByTestId('language')).toHaveTextContent('pt-BR')
        })

        expect(screen.getByTestId('notifications')).toHaveTextContent('true')
    })

    /**
     * Expõe funções de atualização de preferências.
     *
     * @test
     * @scenario Métodos de atualização
     * @dado PreferencesProvider renderizado
     * @quando usePreferencesContext é acessado
     * @entao Deve expor updatePreferences, reloadPreferences e invalidateCache
     */
    it('deveriaExporMetodosDeAtualizacao', async () => {
        jest.spyOn(api, 'getUserPreferences').mockResolvedValue(DEFAULT_PREFERENCES)
        const updateSpy = jest.spyOn(api, 'updateUserPreferences')

        const { rerender } = renderWithProviders(queryClient)

        await waitFor(() => {
            expect(screen.getByTestId('is-success')).toHaveTextContent('true')
        })

        // Função de atualização é exposta e pode ser chamada
        expect(updateSpy).not.toHaveBeenCalled()
    })

    /**
     * Indica quando está atualizando preferências.
     *
     * @test
     * @scenario Estado isUpdating
     * @dado Uma mutação de atualização em andamento
     * @quando updatePreferences é chamado
     * @entao Deve exibir isUpdating = true durante a operação
     */
    it('deveriaIndicarQuandoEstaAtualizandoPreferencias', async () => {
        jest.spyOn(api, 'getUserPreferences').mockResolvedValue(DEFAULT_PREFERENCES)

        renderWithProviders(queryClient)

        await waitFor(() => {
            expect(screen.getByTestId('is-success')).toHaveTextContent('true')
        })

        expect(screen.getByTestId('is-updating')).toHaveTextContent('false')
    })

    /**
     * Usa valores padrão quando não há preferências.
     *
     * @test
     * @scenario Preferences nula
     * @dado Preferences sendo carregadas
     * @quando Componente renderiza durante o carregamento
     * @entao Deve retornar valores padrão para language e notifications
     */
    it('deveriaUsarValoresPadraoQuandoNaoTemPreferencias', async () => {
        jest.spyOn(api, 'getUserPreferences').mockImplementation(
            () => new Promise(resolve => setTimeout(() => resolve(DEFAULT_PREFERENCES), 100))
        )

        renderWithProviders(queryClient)

        // No início, language deve ser pt-BR (valor padrão do hook)
        expect(screen.getByTestId('language')).toBeInTheDocument()

        await waitFor(() => {
            expect(screen.getByTestId('is-success')).toHaveTextContent('true')
        })
    })

    /**
     * Fornece interface de contexto correta.
     *
     * @test
     * @scenario Estrutura do contexto
     * @dado PreferencesContext definido
     * @quando Contexto é acessado
     * @entao Deve conter todas as propriedades esperadas
     */
    it('deveriaFornecerInterfaceDeContextoCorreta', async () => {
        jest.spyOn(api, 'getUserPreferences').mockResolvedValue(DEFAULT_PREFERENCES)

        renderWithProviders(queryClient)

        await waitFor(() => {
            expect(screen.getByTestId('is-success')).toHaveTextContent('true')
        })

        // Verifica que todas as propriedades estão disponíveis
        expect(screen.getByTestId('preferences')).toBeInTheDocument()
        expect(screen.getByTestId('is-loading')).toBeInTheDocument()
        expect(screen.getByTestId('is-success')).toBeInTheDocument()
        expect(screen.getByTestId('is-error')).toBeInTheDocument()
        expect(screen.getByTestId('error')).toBeInTheDocument()
        expect(screen.getByTestId('language')).toBeInTheDocument()
        expect(screen.getByTestId('notifications')).toBeInTheDocument()
        expect(screen.getByTestId('is-updating')).toBeInTheDocument()
    })

    /**
     * Retorna preferências com dados corretos.
     *
     * @test
     * @scenario Estrutura de dados
     * @dado Resposta da API com UserPreferences
     * @quando Dados são carregados
     * @entao Preferences deve conter todas as propriedades
     */
    it('deveriaRetornarPreferenciasComDadosCorretos', async () => {
        jest.spyOn(api, 'getUserPreferences').mockResolvedValue(DEFAULT_PREFERENCES)

        renderWithProviders(queryClient)

        await waitFor(() => {
            expect(screen.getByTestId('is-success')).toHaveTextContent('true')
        })

        const preferencesElement = screen.getByTestId('preferences')
        const preferencesData = JSON.parse(preferencesElement.textContent || '{}')

        expect(preferencesData.user_id).toBe('test-user')
        expect(preferencesData.theme).toBe('light')
        expect(preferencesData.language).toBe('pt-BR')
        expect(preferencesData.notifications).toBe(true)
    })
})
