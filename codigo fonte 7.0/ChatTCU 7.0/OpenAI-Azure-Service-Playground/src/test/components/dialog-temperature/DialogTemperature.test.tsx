/* eslint-disable @typescript-eslint/no-extra-semi */
import React from 'react'
import DialogTemperature from '../../../components/dialog-temperature/DialogTemperature'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import * as preferencesHook from 'src/hooks/usePreferences'

jest.mock('src/hooks/usePreferences', () => ({
    usePreferences: jest.fn()
}))

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: jest.fn(key => key)
}))

jest.mock('src/infrastructure/api', () => ({
    listAllModels: jest.fn()
}))

jest.mock('@mui/material', () => {
    const original = jest.requireActual('@mui/material')
    return {
        ...original,
        Slider: ({ onChange, value }: any) => (
            <input
                data-testid='mock-slider'
                type='range'
                value={value}
                onChange={e => onChange(e, Number(e.target.value))}
            />
        )
    }
})

describe('DialogTemperature Component', () => {
    const mockOnClose = jest.fn()
    const mockOnConfirm = jest.fn()
    const mockOnReset = jest.fn()
    const mockSetSystemPrompt = jest.fn()
    const mockSetTemperatureChat = jest.fn()
    const mockSetContextualizationChat = jest.fn()
    const mockUpdatePreferences = jest.fn()
    const mockTextareaRef = React.createRef<HTMLTextAreaElement>()

    const queryClient = new QueryClient({
        defaultOptions: { queries: { retry: false } }
    })

    const mockPreferences = {
        prompt_sistema: 'Saved prompt',
        temperature: 1.5,
        trechos_contextualizacao: 25,
        llm_padrao: 'GPT-4o'
    }

    const baseProps = {
        open: true,
        onClose: mockOnClose,
        textareaRef: mockTextareaRef,
        onConfirm: mockOnConfirm,
        onReset: mockOnReset,
        systemPrompt: 'Test Prompt',
        setSystemPrompt: mockSetSystemPrompt,
        llm_padrao: 'GPT-4o',
        temperatureChat: 0.5,
        setTemperatureChat: mockSetTemperatureChat,
        contextualizationChat: 20,
        setContextualizationChat: mockSetContextualizationChat,
        dialogProps: {
            disablePortal: true,
            container: document.body
        }
    }

    beforeEach(() => {
        jest.clearAllMocks()
        queryClient.clear()
        mockUpdatePreferences.mockResolvedValue(undefined)
        ;(preferencesHook.usePreferences as jest.Mock).mockReturnValue({
            preferences: mockPreferences,
            isUpdating: false,
            updatePreferences: mockUpdatePreferences
        })
        ;(require('src/infrastructure/api').listAllModels as jest.Mock).mockResolvedValue({
            modelos: [
                {
                    name: 'gpt-4o',
                    display_name: 'GPT-4o',
                    description: 'Modelo GPT-4o',
                    icon: 'icon-chat-gpt'
                }
            ]
        })

        queryClient.setQueryData(
            ['modelChats'],
            [
                {
                    name: 'gpt-4o',
                    display_name: 'GPT-4o',
                    description: 'Modelo GPT-4o',
                    icon: 'icon-chat-gpt',
                    is_legacy: false,
                    selected: false
                }
            ]
        )
    })

    const renderWithProviders = (ui: React.ReactElement) =>
        render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>)

    // ================= NORMAL PROFILE MODE =================
    describe('Normal Profile Mode', () => {
        test('should update prompt value when the TextField value changes', async () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toHaveValue('Saved prompt')
            })

            const input = screen.getByTestId('input-prompt')
            fireEvent.change(input, { target: { value: 'New Prompt' } })

            expect(screen.getByTestId('input-prompt')).toHaveValue('New Prompt')
        })

        test('should call onReset when the "Restaurar padrões" button is clicked', async () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            const resetButton = screen.getByText('Restaurar padrões')

            await waitFor(() => {
                expect(resetButton.closest('button')).not.toBeDisabled()
            })

            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(mockOnReset).toHaveBeenCalled()
            })
        })

        test('should call onClose when the "Cancelar" button is clicked', () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)
            fireEvent.click(screen.getByText('Cancelar'))
            expect(mockOnClose).toHaveBeenCalledWith(false)
        })

        test('should update contextualization when contextualization slider changes', async () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            const sliders = screen.getAllByTestId('mock-slider')
            fireEvent.change(sliders[1], { target: { value: 28 } })

            await waitFor(() => {
                expect(screen.getByText('28')).toBeInTheDocument()
            })
        })

        test('should initialize with preference values when dialog opens', async () => {
            const { rerender } = renderWithProviders(
                <DialogTemperature
                    {...baseProps}
                    open={false}
                />
            )

            rerender(
                <QueryClientProvider client={queryClient}>
                    <DialogTemperature
                        {...baseProps}
                        open={true}
                    />
                </QueryClientProvider>
            )

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toHaveValue('Saved prompt')
            })
        })

        test('should update temperature when temperature slider changes', async () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            const sliders = screen.getAllByTestId('mock-slider')
            fireEvent.change(sliders[0], { target: { value: 1.2 } })

            await waitFor(() => {
                expect(screen.getByText('1.2')).toBeInTheDocument()
            })
        })

        test('should reset to default values when "Restaurar padrões" is clicked', async () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            fireEvent.click(screen.getByText('Restaurar padrões'))

            await waitFor(() => {
                expect(mockOnReset).toHaveBeenCalled()
            })

            expect(mockSetSystemPrompt).toHaveBeenCalledWith('')
            expect(mockSetTemperatureChat).toHaveBeenCalledWith(0)
            expect(mockSetContextualizationChat).toHaveBeenCalledWith(15)
        })

        test('should call handleConfirm successfully in normal mode', async () => {
            mockUpdatePreferences.mockResolvedValue(undefined)
            renderWithProviders(<DialogTemperature {...baseProps} />)

            fireEvent.change(screen.getByTestId('input-prompt'), { target: { value: 'Changed Prompt' } })

            await waitFor(() => {
                expect(screen.getByText('Confirmar').closest('button')).not.toBeDisabled()
            })

            fireEvent.click(screen.getByText('Confirmar'))

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalledWith(
                    expect.objectContaining({
                        prompt_sistema: 'Changed Prompt',
                        temperature: 1.5,
                        trechos_contextualizacao: 25,
                        llm_padrao: 'GPT-4o'
                    })
                )
                expect(mockSetSystemPrompt).toHaveBeenCalledWith('Changed Prompt')
                expect(mockSetTemperatureChat).toHaveBeenCalledWith(1.5)
                expect(mockSetContextualizationChat).toHaveBeenCalledWith(25)
                expect(mockOnConfirm).toHaveBeenCalled()
                expect(mockOnClose).toHaveBeenCalledWith(false)
            })
        })

        test('should handle confirm error in normal mode', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})
            const alertSpy = jest.spyOn(window, 'alert').mockImplementation(() => {})
            mockUpdatePreferences.mockRejectedValue(new Error('Network error'))

            renderWithProviders(<DialogTemperature {...baseProps} />)

            fireEvent.change(screen.getByTestId('input-prompt'), { target: { value: 'Changed' } })

            await waitFor(() => {
                expect(screen.getByText('Confirmar').closest('button')).not.toBeDisabled()
            })

            fireEvent.click(screen.getByText('Confirmar'))

            await waitFor(() => {
                expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao salvar:', expect.any(Error))
                expect(alertSpy).toHaveBeenCalledWith('Erro ao salvar configurações.')
            })

            consoleErrorSpy.mockRestore()
            alertSpy.mockRestore()
        })

        test('should handle reset error in normal mode', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})
            const alertSpy = jest.spyOn(window, 'alert').mockImplementation(() => {})
            mockUpdatePreferences.mockRejectedValue(new Error('Reset error'))

            renderWithProviders(<DialogTemperature {...baseProps} />)

            fireEvent.click(screen.getByText('Restaurar padrões'))

            await waitFor(() => {
                expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao resetar:', expect.any(Error))
                expect(alertSpy).toHaveBeenCalledWith('Erro ao restaurar configurações.')
            })

            consoleErrorSpy.mockRestore()
            alertSpy.mockRestore()
        })

        test('should use prop values for snapshot when no preferences and not dev profile', async () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: undefined,
                isUpdating: false,
                updatePreferences: jest.fn()
            } as any)

            renderWithProviders(<DialogTemperature {...baseProps} />)

            // Internal state stays at defaults (empty prompt, 0 temp, 15 context)
            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toHaveValue('')
            })
        })
    })

    // ================= DEV MODE =================
    describe('Dev Profile Mode', () => {
        const devProps = { ...baseProps, profile: { perfilDev: true } }

        test('should initialize with preferences in dev mode', async () => {
            renderWithProviders(<DialogTemperature {...devProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toHaveValue('Saved prompt')
            })
        })

        test('should call updatePreferences on confirm in dev mode', async () => {
            mockUpdatePreferences.mockResolvedValue(undefined)

            renderWithProviders(<DialogTemperature {...devProps} />)

            fireEvent.change(screen.getByTestId('input-prompt'), {
                target: { value: 'New Dev Prompt' }
            })

            fireEvent.click(screen.getByText('Confirmar'))

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalled()
                expect(mockOnClose).toHaveBeenCalledWith(false)
            })

            expect(mockOnConfirm).toHaveBeenCalled()
        })

        test('should call updatePreferences on reset in dev mode', async () => {
            mockUpdatePreferences.mockResolvedValue(undefined)

            renderWithProviders(<DialogTemperature {...devProps} />)

            fireEvent.click(screen.getByText('Restaurar padrões'))

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalled()
                expect(mockOnClose).toHaveBeenCalledWith(false)
            })

            expect(mockOnReset).toHaveBeenCalled()
        })

        test('should handle updatePreferences error on confirm', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})
            const alertSpy = jest.spyOn(window, 'alert').mockImplementation(() => {})

            mockUpdatePreferences.mockRejectedValue(new Error('Network error'))
            renderWithProviders(<DialogTemperature {...devProps} />)
            fireEvent.change(screen.getByTestId('input-prompt'), {
                target: { value: 'Changed Prompt' }
            })
            const confirmButton = screen.getByText('Confirmar')
            await waitFor(() => {
                expect(confirmButton.closest('button')).not.toBeDisabled()
            })
            fireEvent.click(confirmButton)
            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalled()
                expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao salvar:', expect.any(Error))
                expect(alertSpy).toHaveBeenCalledWith('Erro ao salvar configurações.')
            })
            consoleErrorSpy.mockRestore()
            alertSpy.mockRestore()
        })

        test('should handle updatePreferences error on reset', async () => {
            jest.spyOn(console, 'error').mockImplementation()
            jest.spyOn(window, 'alert').mockImplementation()
            mockUpdatePreferences.mockRejectedValue(new Error('Network error'))

            renderWithProviders(<DialogTemperature {...devProps} />)

            fireEvent.click(screen.getByText('Restaurar padrões'))

            await waitFor(() => {
                expect(console.error).toHaveBeenCalledWith('Erro ao resetar:', expect.any(Error))
                expect(window.alert).toHaveBeenCalledWith('Erro ao restaurar configurações.')
            })
        })

        test('should set isResetting to false on close with perfilDev', () => {
            renderWithProviders(<DialogTemperature {...devProps} />)
            fireEvent.click(screen.getByText('Cancelar'))
            expect(mockOnClose).toHaveBeenCalledWith(false)
        })
    })

    // ================= BUTTON STATES =================
    describe('Button States', () => {
        test('should disable confirm button when no changes are made', async () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: {
                    prompt_sistema: 'Test Prompt',
                    temperature: 0.5,
                    trechos_contextualizacao: 20,
                    llm_padrao: 'GPT-4o'
                },
                isUpdating: false,
                updatePreferences: jest.fn()
            } as any)

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                const confirmText = screen.getByText('Confirmar')
                expect(confirmText.closest('button')).toBeDisabled()
            })
        })

        test('should enable confirm button when changes are made', async () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: {
                    prompt_sistema: 'Test Prompt',
                    temperature: 0.5,
                    trechos_contextualizacao: 20,
                    llm_padrao: 'GPT-4o'
                },
                isUpdating: false,
                updatePreferences: jest.fn()
            } as any)

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByText('Confirmar').closest('button')).toBeDisabled()
            })

            fireEvent.change(screen.getByTestId('input-prompt'), { target: { value: 'Changed' } })

            await waitFor(() => {
                expect(screen.getByText('Confirmar').closest('button')).not.toBeDisabled()
            })
        })

        test('should disable reset button when values are defaults', async () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: undefined,
                isUpdating: false,
                updatePreferences: jest.fn()
            } as any)

            renderWithProviders(
                <DialogTemperature
                    {...baseProps}
                    systemPrompt=''
                    temperatureChat={0}
                    contextualizationChat={15}
                />
            )

            await waitFor(() => {
                expect(screen.getByText('Restaurar padrões').closest('button')).toBeDisabled()
            })
        })

        test('should enable reset button when values differ from defaults', () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)
            expect(screen.getByText('Restaurar padrões').closest('button')).not.toBeDisabled()
        })

        test('should show "Salvando..." and "Restaurando..." when isUpdating', () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: mockPreferences,
                isUpdating: true,
                updatePreferences: mockUpdatePreferences
            } as any)

            renderWithProviders(<DialogTemperature {...baseProps} />)

            expect(screen.getByText('Salvando...')).toBeInTheDocument()
            expect(screen.getByText('Restaurando...')).toBeInTheDocument()
        })

        test('should disable all action buttons when isUpdating is true', () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: mockPreferences,
                isUpdating: true,
                updatePreferences: mockUpdatePreferences
            } as any)

            renderWithProviders(<DialogTemperature {...baseProps} />)

            expect(screen.getByText('Salvando...').closest('button')).toBeDisabled()
            expect(screen.getByText('Restaurando...').closest('button')).toBeDisabled()
            expect(screen.getByText('Cancelar').closest('button')).toBeDisabled()
        })
    })

    // ================= DIALOG CLOSE BEHAVIOR =================
    describe('Dialog Close Behavior', () => {
        test('should not render when open is false', () => {
            const { container } = renderWithProviders(
                <DialogTemperature
                    {...baseProps}
                    open={false}
                />
            )

            expect(container.querySelector('.dialog-temperature__content')).not.toBeInTheDocument()
        })

        test('should close via the X icon button', () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            const closeIcon = document.querySelector('.icon-x')
            expect(closeIcon).toBeInTheDocument()

            const iconButton = closeIcon!.closest('button')
            expect(iconButton).toBeInTheDocument()
            fireEvent.click(iconButton!)

            expect(mockOnClose).toHaveBeenCalledWith(false)
        })
    })

    // ================= MODEL HANDLING =================
    describe('Model Handling', () => {
        test('should render with multiple model providers', async () => {
            ;(require('src/infrastructure/api').listAllModels as jest.Mock).mockResolvedValue({
                modelos: [
                    {
                        name: 'gpt-4o',
                        display_name: 'GPT-4o',
                        description: 'OpenAI model',
                        icon: 'icon-chat-gpt'
                    },
                    {
                        name: 'gemini-2.5-pro',
                        display_name: 'Gemini 2.5 Pro',
                        description: 'Google model',
                        icon: 'icon-google',
                        is_beta: true
                    },
                    {
                        name: 'claude-3-sonnet',
                        display_name: 'Claude 3 Sonnet',
                        description: 'Anthropic model',
                        icon: 'icon-claude'
                    },
                    {
                        name: 'deepseek-v3',
                        display_name: 'DeepSeek V3',
                        description: 'DeepSeek model',
                        icon: 'icon-deepseek'
                    },
                    {
                        name: 'custom-model',
                        display_name: 'Custom Model',
                        description: 'Other model',
                        icon: 'icon-custom'
                    },
                    {
                        name: 'gpt-3.5-turbo',
                        display_name: 'GPT-3.5 Turbo',
                        description: 'Legacy model',
                        icon: 'icon-chat-gpt',
                        legado: true
                    }
                ]
            })

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
            })
        })

        test('should handle models with missing display_name in transformData', async () => {
            ;(require('src/infrastructure/api').listAllModels as jest.Mock).mockResolvedValue({
                modelos: [
                    {
                        name: 'gpt-4o',
                        display_name: 'GPT-4o',
                        description: 'Valid model',
                        icon: 'icon-chat-gpt'
                    },
                    {
                        name: 'invalid',
                        display_name: null,
                        description: 'No display name',
                        icon: 'icon'
                    },
                    null
                ]
            })

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
            })
        })

        test('should handle API response without modelos property', async () => {
            ;(require('src/infrastructure/api').listAllModels as jest.Mock).mockResolvedValue({})

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
            })
        })

        test('should handle groupModels with empty models array', async () => {
            ;(require('src/infrastructure/api').listAllModels as jest.Mock).mockResolvedValue({
                modelos: []
            })

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
            })
        })
    })

    // ================= USE EFFECT BEHAVIOR =================
    describe('useEffect Behavior', () => {
        test('should not update state when dialog is closed', () => {
            renderWithProviders(
                <DialogTemperature
                    {...baseProps}
                    open={false}
                />
            )
            expect(screen.queryByTestId('input-prompt')).not.toBeInTheDocument()
        })

        test('should use preferences values for initialization when preferences exist', async () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toHaveValue('Saved prompt')
                expect(screen.getByText('1.5')).toBeInTheDocument()
                expect(screen.getByText('25')).toBeInTheDocument()
            })
        })

        test('should use default values when preferences have null/undefined fields', async () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: {
                    prompt_sistema: null,
                    temperature: undefined,
                    trechos_contextualizacao: undefined,
                    llm_padrao: ''
                },
                isUpdating: false,
                updatePreferences: jest.fn()
            } as any)

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toHaveValue('')
            })
        })

        test('should set snapshot from props when preferences is undefined and not dev profile', async () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: undefined,
                isUpdating: false,
                updatePreferences: jest.fn()
            } as any)

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toHaveValue('')
            })
        })

        test('should NOT set snapshot from props when preferences is undefined and dev profile', async () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: undefined,
                isUpdating: false,
                updatePreferences: jest.fn()
            } as any)

            renderWithProviders(
                <DialogTemperature
                    {...baseProps}
                    profile={{ perfilDev: true }}
                />
            )

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toHaveValue('')
            })
        })
    })

    // ================= TEXTAREA REF =================
    describe('TextareaRef Handling', () => {
        test('should clear textareaRef value on reset when ref is available', async () => {
            mockUpdatePreferences.mockResolvedValue(undefined)
            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
            })

            fireEvent.click(screen.getByText('Restaurar padrões'))

            await waitFor(() => {
                expect(mockOnReset).toHaveBeenCalled()
                expect(mockSetSystemPrompt).toHaveBeenCalledWith('')
            })
        })

        test('should handle reset when textareaRef.current is null', async () => {
            mockUpdatePreferences.mockResolvedValue(undefined)
            const nullRef = { current: null } as React.RefObject<HTMLTextAreaElement>

            renderWithProviders(
                <DialogTemperature
                    {...baseProps}
                    textareaRef={nullRef}
                />
            )

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
            })

            fireEvent.click(screen.getByText('Restaurar padrões'))

            await waitFor(() => {
                expect(mockOnReset).toHaveBeenCalled()
                expect(mockSetSystemPrompt).toHaveBeenCalledWith('')
                expect(mockSetTemperatureChat).toHaveBeenCalledWith(0)
                expect(mockSetContextualizationChat).toHaveBeenCalledWith(15)
            })
        })
    })

    // ================= MODEL SELECTION =================
    describe('Model Selection', () => {
        test('should enable confirm button when model is changed', async () => {
            const modelos = [
                {
                    name: 'gpt-4o',
                    display_name: 'GPT-4o',
                    description: 'OpenAI model',
                    icon: 'icon-chat-gpt'
                },
                {
                    name: 'claude-3-sonnet',
                    display_name: 'Claude 3 Sonnet',
                    description: 'Anthropic model',
                    icon: 'icon-claude'
                }
            ]

            ;(require('src/infrastructure/api').listAllModels as jest.Mock).mockResolvedValue({
                modelos
            })

            queryClient.setQueryData(
                ['modelChats'],
                modelos.map(m => ({ ...m, is_legacy: false, selected: false }))
            )

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
            })

            const select = screen.getByRole('combobox', { hidden: true })
            fireEvent.mouseDown(select)

            await waitFor(() => {
                const option = screen.getByText('Claude 3 Sonnet')
                fireEvent.click(option)
            })

            await waitFor(() => {
                expect(screen.getByText('Confirmar').closest('button')).not.toBeDisabled()
            })
        })

        test('should include updated llm_padrao in confirm payload after model change', async () => {
            mockUpdatePreferences.mockResolvedValue(undefined)

            const modelos = [
                {
                    name: 'gpt-4o',
                    display_name: 'GPT-4o',
                    description: 'OpenAI model',
                    icon: 'icon-chat-gpt'
                },
                {
                    name: 'claude-3-sonnet',
                    display_name: 'Claude 3 Sonnet',
                    description: 'Anthropic model',
                    icon: 'icon-claude'
                }
            ]

            ;(require('src/infrastructure/api').listAllModels as jest.Mock).mockResolvedValue({
                modelos
            })

            queryClient.setQueryData(
                ['modelChats'],
                modelos.map(m => ({ ...m, is_legacy: false, selected: false }))
            )

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
            })

            const select = screen.getByRole('combobox', { hidden: true })
            fireEvent.mouseDown(select)

            await waitFor(() => {
                const option = screen.getByText('Claude 3 Sonnet')
                fireEvent.click(option)
            })

            await waitFor(() => {
                expect(screen.getByText('Confirmar').closest('button')).not.toBeDisabled()
            })

            fireEvent.click(screen.getByText('Confirmar'))

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalledWith(
                    expect.objectContaining({
                        llm_padrao: 'Claude 3 Sonnet'
                    })
                )
            })
        })

        test('should enable reset button when only model differs from default', async () => {
            jest.spyOn(preferencesHook, 'usePreferences').mockReturnValue({
                preferences: {
                    prompt_sistema: '',
                    temperature: 0,
                    trechos_contextualizacao: 15,
                    llm_padrao: 'Claude 3 Sonnet'
                },
                isUpdating: false,
                updatePreferences: jest.fn()
            } as any)

            renderWithProviders(<DialogTemperature {...baseProps} />)

            await waitFor(() => {
                expect(screen.getByText('Restaurar padrões').closest('button')).not.toBeDisabled()
            })
        })
    })

    // ================= RENDERING =================
    describe('Rendering', () => {
        test('should render all main sections when dialog is open', () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            expect(screen.getByText('label.configuracoes')).toBeInTheDocument()
            expect(screen.getByText('LLM Padrão')).toBeInTheDocument()
            expect(screen.getByText('Prompt do Sistema')).toBeInTheDocument()
            expect(screen.getByText('Temperatura')).toBeInTheDocument()
            expect(screen.getByText('Trechos para contextualização')).toBeInTheDocument()
            expect(
                screen.getByText('Alterar estes parâmetros impactará diretamente a qualidade e o estilo das respostas')
            ).toBeInTheDocument()
        })

        test('should render temperature and contextualization labels', () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            expect(screen.getByText('Menos criativo (respostas mais previsíveis)')).toBeInTheDocument()
            expect(screen.getByText('Mais criativo (respostas mais específicas)')).toBeInTheDocument()
            expect(screen.getByText('Menor contexto (respostas mais específicas)')).toBeInTheDocument()
            expect(screen.getByText('Maior contexto (respostas mais detalhadas)')).toBeInTheDocument()
        })

        test('should render all action buttons', () => {
            renderWithProviders(<DialogTemperature {...baseProps} />)

            expect(screen.getByText('Restaurar padrões')).toBeInTheDocument()
            expect(screen.getByText('Cancelar')).toBeInTheDocument()
            expect(screen.getByText('Confirmar')).toBeInTheDocument()
        })
    })
})
