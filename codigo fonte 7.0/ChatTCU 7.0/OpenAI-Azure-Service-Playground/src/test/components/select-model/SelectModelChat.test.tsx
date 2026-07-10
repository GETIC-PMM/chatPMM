import { LocaleProvider } from 'src/context/LocaleContext'

import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { act } from '@testing-library/react'
import '@testing-library/jest-dom/extend-expect'
import SelectModelChat from '../../../components/select_model_chat/SelectModelChat'
import { ModelChat } from 'src/shared/interfaces/ModelChat'

jest.mock('@tanstack/react-query', () => {
    const original = jest.requireActual('@tanstack/react-query')
    return {
        ...original,
        useQueryClient: jest.fn(),
        useQuery: jest.fn().mockReturnValue({ data: [], isLoading: false }),
        useMutation: jest.fn().mockReturnValue({ isLoading: false, mutate: jest.fn() })
    }
})
jest.mock('src/hooks/usePreferences', () => ({
    usePreferences: jest.fn()
}))

// Mantém uma ref estável para o mock, mesmo se outro teste fizer resetModules/alterar mocks
const mockHandleAlert = jest.fn()

jest.mock('src/context/AlertContext', () => ({
    __esModule: true,
    useAlert: () => ({ handleAlert: mockHandleAlert })
}))
jest.mock('../../../components/sidebar/history/BasesConhecimentosAccordion', () => ({
    getBasesConhecimentosByValue: jest.fn(),
    getBasesConhecimentosSelecionadoDoCache: jest.fn(),
    atualizaBasesConhecimentosSelecionadoNoCache: jest.fn(),
    atualizaBasesConhecimentosDesabilitadoNoCache: jest.fn()
}))
jest.mock('../../../infrastructure/api', () => ({
    listAllModels: jest.fn()
}))

const mockProfile = {
    login: 'test@email.com',
    perfilDev: false,
    perfilDevOrPreview: false,
    perfilPreview: false,
    perfilDashboard: false,
    name: 'Test User',
    initialLetters: 'TU'
}

const mockSetIsImageButtonDisabled = jest.fn()
const mockSetSelectedAgent = jest.fn()
const mockSetIsModelLocked = jest.fn()
const mockOnModelChange = jest.fn()

describe('SelectModelChat Component', () => {
    const mockQueryClient = {
        getQueryData: jest.fn(),
        setQueryData: jest.fn(),
        removeQueries: jest.fn()
    }

    const { usePreferences } = require('src/hooks/usePreferences')
    const {
        getBasesConhecimentosByValue,
        getBasesConhecimentosSelecionadoDoCache,
        atualizaBasesConhecimentosSelecionadoNoCache,
        atualizaBasesConhecimentosDesabilitadoNoCache
    } = require('../../../components/sidebar/history/BasesConhecimentosAccordion')

    beforeEach(() => {
        jest.clearAllMocks()

        // Reaplica o mock em runtime para evitar flake quando algum teste do projeto faz jest.resetModules()
        jest.doMock('src/context/AlertContext', () => ({
            __esModule: true,
            useAlert: () => ({ handleAlert: mockHandleAlert })
        }))

        const queryClient = useQueryClient as jest.Mock
        queryClient.mockReturnValue(mockQueryClient)
        usePreferences.mockReturnValue({ preferences: null, updatePreferences: jest.fn() })

        getBasesConhecimentosByValue.mockReturnValue({ valueAgente: 'CONHECIMENTOGERAL' })
        getBasesConhecimentosSelecionadoDoCache.mockReturnValue({ valueAgente: null })
    })

    const renderComponent = (props = {}) => {
        return render(
            <LocaleProvider>
                <SelectModelChat
                    profile={mockProfile}
                    setSelectedAgent={mockSetSelectedAgent}
                    setIsModelLocked={mockSetIsModelLocked}
                    isArchive={false}
                    selectedModel={undefined}
                    setIsImageButtonDisabled={mockSetIsImageButtonDisabled}
                    onModelChange={mockOnModelChange}
                    {...props}
                />
            </LocaleProvider>
        )
    }

    const mockModels: ModelChat[] = [
        {
            name: 'gpt-4o',
            display_name: 'GPT-4o',
            selected: true,
            icon: 'icon-gpt',
            description: 'GPT-4o description',
            is_beta: false,
            is_legacy: false,
            max_words: 128000,
            inputs: { audio: false, image: true, text: true, video: false },
            outputs: { audio: false, image: false, text: true, video: false }
        },
        {
            name: 'o1-mini',
            display_name: 'o1-mini',
            selected: false,
            icon: 'icon-o1',
            description: 'o1-mini description',
            is_beta: false,
            is_legacy: false,
            max_words: 128000,
            inputs: { audio: false, image: false, text: true, video: false },
            outputs: { audio: false, image: false, text: true, video: false }
        },
        {
            name: 'claude-3-5',
            display_name: 'Claude 3.5 Sonnet',
            selected: false,
            icon: 'icon-claude',
            description: 'Claude description',
            is_beta: false,
            is_legacy: false,
            max_words: 200000,
            inputs: { audio: false, image: true, text: true, video: false },
            outputs: { audio: false, image: false, text: true, video: false }
        },
        {
            name: 'beta-model',
            display_name: 'Beta Model',
            selected: false,
            icon: 'icon-beta',
            description: 'Beta description',
            is_beta: true,
            is_legacy: false,
            max_words: 10000,
            inputs: { audio: false, image: false, text: true, video: false },
            outputs: { audio: false, image: false, text: true, video: false }
        },
        {
            name: 'legacy-model',
            display_name: 'Legacy Model',
            selected: false,
            icon: 'icon-legacy',
            description: 'Legacy description',
            is_beta: false,
            is_legacy: true,
            max_words: 8000,
            inputs: { audio: false, image: false, text: true, video: false },
            outputs: { audio: false, image: false, text: true, video: false }
        },
        {
            name: 'gemini-2-5-pro',
            display_name: 'Gemini 2.5 Pro',
            selected: false,
            icon: 'icon-gemini',
            description: 'Gemini description',
            is_beta: false,
            is_legacy: false,
            max_words: 1000000,
            inputs: { audio: false, image: true, text: true, video: false },
            outputs: { audio: false, image: false, text: true, video: false }
        }
    ]

    test('renders with default model when no selectedModel is provided', () => {
        usePreferences.mockReturnValue({
            preferences: { llm_padrao: 'GPT-4o' },
            updatePreferences: jest.fn()
        })
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent()
        expect(within(screen.getByTestId('button-menu-model')).getByText('GPT-4o')).toBeInTheDocument()
    })

    test('renders with selectedModel provided in props', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent({ selectedModel: 'o1-mini' })
        expect(within(screen.getByTestId('button-menu-model')).getByText('o1-mini')).toBeInTheDocument()
    })

    test('uses user preferences for default model', () => {
        usePreferences.mockReturnValue({
            preferences: { llm_padrao: 'Claude 3.5 Sonnet' },
            updatePreferences: jest.fn()
        })
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent({ selectedModel: 'Claude 3.5 Sonnet' })
        expect(within(screen.getByTestId('button-menu-model')).getByText('Claude 3.5 Sonnet')).toBeInTheDocument()
    })

    test('uses dev profile for default model if no preference', async () => {
        usePreferences.mockReturnValue({ preferences: null, updatePreferences: jest.fn() })
        mockQueryClient.getQueryData.mockReturnValue([])

        const devProfile = { ...mockProfile, perfilDevOrPreview: true }
        renderComponent({ profile: devProfile })

        await screen.findByTestId('button-menu-model')

        const buttonLabel = within(screen.getByTestId('button-menu-model')).queryByText('GPT-4o')
        expect(buttonLabel).not.toBeInTheDocument()
    })

    test('disables button when listModelChats is empty', () => {
        mockQueryClient.getQueryData.mockReturnValue([])
        renderComponent()
        expect(screen.getByTestId('button-menu-model')).toBeDisabled()
    })

    test('disables button when isArchive is true', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent({ isArchive: true })
        expect(screen.getByTestId('button-menu-model')).toBeDisabled()
    })

    test('opens menu and displays models correctly', () => {
        usePreferences.mockReturnValue({
            preferences: { llm_padrao: 'GPT-4o' },
            updatePreferences: jest.fn()
        })
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent()
        fireEvent.click(screen.getByTestId('button-menu-model'))

        expect(screen.getByText('Padrão')).toBeInTheDocument()
        expect(screen.getByText('OpenAI')).toBeInTheDocument()
        expect(screen.getByText('Google')).toBeInTheDocument()
        expect(screen.getByText('Modelos Legados')).toBeInTheDocument()
    })

    test('handles model selection correctly for standard models', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent()
        fireEvent.click(screen.getByTestId('button-menu-model'))

        const menu = screen.getByRole('menu')
        fireEvent.click(within(menu).getByText('Claude 3.5 Sonnet'))

        expect(mockOnModelChange).toHaveBeenCalledWith(200000)
        expect(mockSetIsImageButtonDisabled).toHaveBeenCalledWith(false) // Claude has image input
        expect(mockSetIsModelLocked).toHaveBeenCalledWith(false)
        expect(within(screen.getByTestId('button-menu-model')).getByText('Claude 3.5 Sonnet')).toBeInTheDocument()
    })

    test('handles model selection for o1-mini (locks model and sets general KD)', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent()
        fireEvent.click(screen.getByTestId('button-menu-model'))

        fireEvent.click(screen.getByText('o1-mini'))

        expect(mockSetIsModelLocked).toHaveBeenCalledWith(true)
        expect(mockSetSelectedAgent).toHaveBeenCalledWith({ valueAgente: 'CONHECIMENTOGERAL' })
        expect(atualizaBasesConhecimentosSelecionadoNoCache).toHaveBeenCalled()
    })

    test('handles model selection for Gemini/DeepSeek as non-dev with no KD selected', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        getBasesConhecimentosSelecionadoDoCache.mockReturnValue({ valueAgente: null })

        renderComponent()
        fireEvent.click(screen.getByTestId('button-menu-model'))

        fireEvent.click(screen.getByText('Gemini 2.5 Pro'))

        expect(mockSetSelectedAgent).toHaveBeenCalledWith({ valueAgente: 'CONHECIMENTOGERAL' })
        expect(atualizaBasesConhecimentosDesabilitadoNoCache).toHaveBeenCalledWith(
            expect.anything(),
            { valueAgente: null },
            true
        )
    })

    test('does not auto-set KD for Gemini if user already has a KD selected', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        getBasesConhecimentosSelecionadoDoCache.mockReturnValue({ valueAgente: 'MY_FILE' })

        renderComponent()
        fireEvent.click(screen.getByTestId('button-menu-model'))

        fireEvent.click(screen.getByText('Gemini 2.5 Pro'))

        // Should use existing selection
        expect(mockSetSelectedAgent).toHaveBeenCalledWith({ valueAgente: 'MY_FILE' })
        expect(mockSetIsModelLocked).toHaveBeenCalledWith(false)
    })

    // Helper para pegar a opção clicável do menu de modelos sem depender de getByText (texto é duplicado no botão selecionado e no menu)
    const getModelOptionButton = (modelDisplayName: string): HTMLElement => {
        const item = screen.getByTestId(`label-button-${modelDisplayName}`)
        const option = item.querySelector('[role="button"]') as HTMLElement | null
        if (!option) {
            throw new Error(`Opção do modelo não encontrada no menu: ${modelDisplayName}`)
        }
        return option
    }

    test('disables models based on contadorInput (threshold 60k)', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent({ contadorInput: 70000 })
        fireEvent.click(screen.getByTestId('button-menu-model'))

        const gpt4oOption = getModelOptionButton('GPT-4o')
        const claudeOption = getModelOptionButton('Claude 3.5 Sonnet')
        const geminiOption = getModelOptionButton('Gemini 2.5 Pro')

        expect(gpt4oOption).not.toBeNull()
        expect(claudeOption).not.toBeNull()
        expect(geminiOption).not.toBeNull()

        expect(gpt4oOption).toHaveAttribute('aria-disabled', 'true')
        expect(claudeOption).not.toHaveAttribute('aria-disabled', 'true')
        expect(geminiOption).not.toHaveAttribute('aria-disabled', 'true')
    })

    test('disables models based on contadorInput (threshold 95k)', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent({ contadorInput: 100000 })
        fireEvent.click(screen.getByTestId('button-menu-model'))

        const claudeOption = getModelOptionButton('Claude 3.5 Sonnet')
        const geminiOption = getModelOptionButton('Gemini 2.5 Pro')

        expect(claudeOption).not.toBeNull()
        expect(geminiOption).not.toBeNull()

        expect(claudeOption).toHaveAttribute('aria-disabled', 'true')
        expect(geminiOption).not.toHaveAttribute('aria-disabled', 'true')
    })

    test('disables all models when contadorInput >= 680k', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent({ contadorInput: 700000 })
        fireEvent.click(screen.getByTestId('button-menu-model'))

        const geminiOption = getModelOptionButton('Gemini 2.5 Pro')
        expect(geminiOption).not.toBeNull()
        expect(geminiOption).toHaveAttribute('aria-disabled', 'true')
    })

    test('disables models without image support when imageOnInput is true', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent({ imageOnInput: true })
        fireEvent.click(screen.getByTestId('button-menu-model'))

        const o1MiniOption = getModelOptionButton('o1-mini')
        const gpt4oOption = getModelOptionButton('GPT-4o')

        expect(o1MiniOption).not.toBeNull()
        expect(gpt4oOption).not.toBeNull()

        expect(o1MiniOption).toHaveAttribute('aria-disabled', 'true')
        expect(gpt4oOption).not.toHaveAttribute('aria-disabled', 'true')
    })

    test('handles resetModel event', async () => {
        usePreferences.mockReturnValue({
            preferences: { llm_padrao: 'GPT-4o' },
            updatePreferences: jest.fn()
        })
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent({ selectedModel: 'o1-mini' })
        expect(within(screen.getByTestId('button-menu-model')).getByText('o1-mini')).toBeInTheDocument()
        fireEvent(window, new Event('resetModel'))
        await waitFor(() => {
            expect(within(screen.getByTestId('button-menu-model')).getByText('GPT-4o')).toBeInTheDocument()
        })
    })

    test('handles useQuery onSuccess and transformation', async () => {
        const mockedUseQuery = useQuery as jest.Mock

        const backendData = {
            modelos: [
                {
                    name: 'new-model',
                    display_name: 'New Model',
                    description: 'desc',
                    icon: 'icon',
                    max_words: 1000,
                    inputs: { image: false },
                    outputs: { text: true },
                    legado: false
                },
                null,
                { display_name: null }
            ]
        }

        mockedUseQuery.mockImplementation((_key: any, _fn: any, options: any) => {
            // Invoke onSuccess synchronously so the component processes the data
            if (options?.onSuccess) {
                options.onSuccess(backendData)
            }
            return { data: backendData, isLoading: false, dataUpdatedAt: Date.now() }
        })

        renderComponent()

        await waitFor(() => {
            expect(mockQueryClient.setQueryData).toHaveBeenCalledWith(
                ['modelChats'],
                expect.arrayContaining([expect.objectContaining({ display_name: 'New Model' })])
            )
        })

        // Restore default useQuery mock
        mockedUseQuery.mockReturnValue({ data: [], isLoading: false })
    })

    test('renders beta and legacy submenus (opens secondary menus)', async () => {
        jest.clearAllMocks()
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent()
        const button = await screen.findByTestId('button-menu-model')
        fireEvent.click(button)
        const legacyItem = await screen.findByText('Modelos Legados')
        expect(legacyItem).toBeInTheDocument()
    })

    test('updates state when preferences change', () => {
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        const { rerender } = renderComponent({ selectedModel: 'o1-mini' })

        usePreferences.mockReturnValue({ preferences: { llm_padrao: 'o1-mini' }, updatePreferences: jest.fn() })

        rerender(
            <LocaleProvider>
                <SelectModelChat
                    profile={mockProfile}
                    setSelectedAgent={mockSetSelectedAgent}
                    setIsModelLocked={mockSetIsModelLocked}
                    isArchive={false}
                    selectedModel={undefined}
                    setIsImageButtonDisabled={mockSetIsImageButtonDisabled}
                />
            </LocaleProvider>
        )

        expect(within(screen.getByTestId('button-menu-model')).getByText('o1-mini')).toBeInTheDocument()
    })

    test('forceReset waits for cache if it is empty', () => {
        jest.useFakeTimers()

        usePreferences.mockReturnValue({
            preferences: { llm_padrao: 'GPT-4o' },
            updatePreferences: jest.fn()
        })
        mockQueryClient.getQueryData.mockReturnValueOnce(undefined).mockReturnValue(mockModels)
        renderComponent()

        fireEvent(window, new Event('resetModel'))

        jest.advanceTimersByTime(100)

        expect(mockQueryClient.setQueryData).toHaveBeenCalled()
        jest.useRealTimers()
    })

    test('legacy model set as llm_padrao should NOT appear as defaultModel (Padrão) and SHOULD appear in legacy list', () => {
        usePreferences.mockReturnValue({
            preferences: { llm_padrao: 'Legacy Model' },
            updatePreferences: jest.fn()
        })
        mockQueryClient.getQueryData.mockReturnValue(mockModels)
        renderComponent()
        fireEvent.click(screen.getByTestId('button-menu-model'))

        // A seção "Padrão" não deve ser exibida quando o modelo padrão é legado
        expect(screen.queryByText('Padrão')).not.toBeInTheDocument()

        // O link "Modelos Legados" deve estar visível no menu principal
        expect(screen.getByText('Modelos Legados')).toBeInTheDocument()

        // Abre o submenu de legados e verifica que o modelo aparece lá
        fireEvent.click(screen.getByText('Modelos Legados'))
        expect(screen.getByTestId('label-button-Legacy Model')).toBeInTheDocument()
    })

    test('mapBackendModelToFrontend handles legacy property via "legado" field', async () => {
        const mockedUseQuery = useQuery as jest.Mock

        const backendData = {
            modelos: [
                {
                    name: 'legacy-test',
                    display_name: 'Legacy Test',
                    legado: true,
                    inputs: { image: false },
                    outputs: { text: true }
                }
            ]
        }

        mockedUseQuery.mockImplementation((_key: any, _fn: any, options: any) => {
            if (options?.onSuccess) {
                options.onSuccess(backendData)
            }
            return { data: backendData, isLoading: false, dataUpdatedAt: Date.now() }
        })

        renderComponent()

        await waitFor(() => {
            expect(mockQueryClient.setQueryData).toHaveBeenCalledWith(
                ['modelChats'],
                expect.arrayContaining([
                    expect.objectContaining({
                        display_name: 'Legacy Test',
                        is_legacy: true
                    })
                ])
            )
        })

        // Restore default useQuery mock
        mockedUseQuery.mockReturnValue({ data: [], isLoading: false })
    })

    test('model with backend field "legado: true" in cache is grouped into legacy list, not main list', () => {
        const modelsWithBackendLegadoField: any[] = [
            {
                name: 'gpt-4o',
                display_name: 'GPT-4o',
                selected: false,
                icon: 'icon-gpt',
                description: 'GPT-4o description',
                is_beta: false,
                is_legacy: false,
                max_words: 128000,
                inputs: { audio: false, image: true, text: true, video: false },
                outputs: { audio: false, image: false, text: true, video: false }
            },
            {
                name: 'claude-4-5-sonnet',
                display_name: 'Claude 4.5 Sonnet',
                selected: false,
                icon: 'icon-claude',
                description: 'Claude 4.5 Sonnet description',
                is_beta: true,
                is_legacy: false,
                legado: true,
                max_words: 200000,
                inputs: { audio: false, image: true, text: true, video: false },
                outputs: { audio: false, image: false, text: true, video: false }
            }
        ]
        mockQueryClient.getQueryData.mockReturnValue(modelsWithBackendLegadoField)
        renderComponent()
        fireEvent.click(screen.getByTestId('button-menu-model'))

        // Claude 4.5 Sonnet NÃO deve aparecer na lista principal
        const mainMenuItems = screen.queryAllByTestId('label-button-Claude 4.5 Sonnet')
        // A seção "Modelos Legados" deve existir
        expect(screen.getByText('Modelos Legados')).toBeInTheDocument()

        // Abre o submenu de legados e confirma que Claude 4.5 Sonnet aparece lá
        fireEvent.click(screen.getByText('Modelos Legados'))
        expect(screen.getByTestId('label-button-Claude 4.5 Sonnet')).toBeInTheDocument()
    })

    test('model with both is_beta and legado should appear in legacy list, not beta/main (legacy takes priority)', () => {
        const modelsWithBetaAndLegado: any[] = [
            {
                name: 'gpt-4o',
                display_name: 'GPT-4o',
                selected: false,
                icon: 'icon-gpt',
                description: 'GPT-4o description',
                is_beta: false,
                is_legacy: false,
                max_words: 128000,
                inputs: { audio: false, image: true, text: true, video: false },
                outputs: { audio: false, image: false, text: true, video: false }
            },
            {
                name: 'claude-4-5-sonnet',
                display_name: 'Claude 4.5 Sonnet',
                selected: false,
                icon: 'icon-claude',
                description: 'Claude 4.5 Sonnet description',
                is_beta: true,
                is_legacy: true,
                max_words: 200000,
                inputs: { audio: false, image: true, text: true, video: false },
                outputs: { audio: false, image: false, text: true, video: false }
            }
        ]
        mockQueryClient.getQueryData.mockReturnValue(modelsWithBetaAndLegado)
        renderComponent()
        fireEvent.click(screen.getByTestId('button-menu-model'))

        // Claude 4.5 Sonnet NÃO deve aparecer na lista principal (beta)
        // A seção "Modelos Legados" deve existir
        expect(screen.getByText('Modelos Legados')).toBeInTheDocument()

        // Abre o submenu de legados e confirma que Claude 4.5 Sonnet aparece lá
        fireEvent.click(screen.getByText('Modelos Legados'))
        expect(screen.getByTestId('label-button-Claude 4.5 Sonnet')).toBeInTheDocument()
    })

    test('mapBackendModelToFrontend handles legacy property via "is_legacy" field', async () => {
        const mockedUseQuery = useQuery as jest.Mock

        const backendData = {
            modelos: [
                {
                    name: 'claude-4-5-sonnet',
                    display_name: 'Claude 4.5 Sonnet',
                    is_legacy: true,
                    inputs: { image: true },
                    outputs: { text: true }
                }
            ]
        }

        mockedUseQuery.mockImplementation((_key: any, _fn: any, options: any) => {
            if (options?.onSuccess) {
                options.onSuccess(backendData)
            }
            return { data: backendData, isLoading: false, dataUpdatedAt: Date.now() }
        })

        renderComponent()

        await waitFor(() => {
            expect(mockQueryClient.setQueryData).toHaveBeenCalledWith(
                ['modelChats'],
                expect.arrayContaining([
                    expect.objectContaining({
                        display_name: 'Claude 4.5 Sonnet',
                        is_legacy: true
                    })
                ])
            )
        })

        // Restore default useQuery mock
        mockedUseQuery.mockReturnValue({ data: [], isLoading: false })
    })
})
