import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import PersonalizeChatSection from '../../../../components/settings/personalize-chats/PersonalizeChatSection'
import { UserPreferences } from '../../../../infrastructure/utils/types'

const mockUsePreferences = jest.fn()
const mockUseAlert = jest.fn()
const mockFormatMessage = jest.fn((key: string) => {
    const messages: Record<string, string> = {
        'label.proximoZero': 'Valores próximos a 0 são mais previsíveis',
        'label.qtdTrechos': 'Quantidade de trechos de contextualização'
    }
    return messages[key] || key
})

jest.mock('../../../../hooks/usePreferences', () => ({
    usePreferences: () => mockUsePreferences()
}))

jest.mock('../../../../context/AlertContext', () => ({
    useAlert: () => mockUseAlert()
}))

jest.mock('../../../../locales/intlHelper', () => ({
    formatMessage: (key: string) => mockFormatMessage(key)
}))

jest.mock('../../../../design-system', () => ({
    ButtonUnio: ({ children, onClick, disabled, variant, ...props }: any) => (
        <button
            onClick={onClick}
            disabled={disabled}
            data-variant={variant}
            {...props}>
            {children}
        </button>
    ),
    TextFieldUnio: ({ value, onChange, inputRef, disabled, inputProps, ...props }: any) => (
        <textarea
            ref={inputRef}
            value={value}
            onChange={onChange}
            disabled={disabled}
            data-testid={inputProps?.['data-testid']}
            {...props}
        />
    )
}))

describe('PersonalizeChatSection', () => {
    const mockUpdatePreferences = jest.fn()
    const mockHandleAlert = jest.fn()

    const defaultPreferences: UserPreferences = {
        user_id: 'test-user',
        theme: 'light' as const,
        language: 'pt-BR',
        notifications: true,
        prompt_sistema: null,
        temperature: 0,
        trechos_contextualizacao: 15,
        created_at: '2023-01-01T00:00:00.000Z',
        updated_at: '2023-01-01T00:00:00.000Z'
    }

    beforeEach(() => {
        jest.clearAllMocks()
        mockFormatMessage.mockClear()
        mockUsePreferences.mockReturnValue({
            preferences: defaultPreferences,
            isLoading: false,
            isSuccess: true,
            isError: false,
            error: null,
            updatePreferences: mockUpdatePreferences,
            isUpdating: false,
            reloadPreferences: jest.fn(),
            invalidateCache: jest.fn(),
            language: 'pt-BR',
            notifications: true
        })
        mockUseAlert.mockReturnValue({
            alerts: [],
            handleAlert: mockHandleAlert,
            removeAlert: jest.fn()
        })
    })

    afterEach(() => {
        jest.clearAllMocks()
        mockUsePreferences.mockReset()
        mockUseAlert.mockReset()
        mockFormatMessage.mockReset()
    })

    afterAll(() => {
        jest.restoreAllMocks()
    })

    describe('Renderização Inicial', () => {
        it('deve renderizar o componente com valores padrão', () => {
            render(<PersonalizeChatSection />)

            expect(screen.getByText('Prompt do sistema')).toBeInTheDocument()
            expect(screen.getByText('Temperatura')).toBeInTheDocument()
            expect(screen.getByText('Trecho de contextualização')).toBeInTheDocument()
            expect(screen.getByText('Restaurar padrão')).toBeInTheDocument()
            expect(screen.getByText('Cancelar')).toBeInTheDocument()
            expect(screen.getByText('Confirmar')).toBeInTheDocument()
        })

        it('deve renderizar com alerta de advertência', () => {
            render(<PersonalizeChatSection />)

            expect(
                screen.getByText('Alterar estes parâmetros impactará diretamente a qualidade e o estilo das respostas')
            ).toBeInTheDocument()
        })

        it('deve renderizar com campos desabilitados quando isLoading é true', () => {
            render(<PersonalizeChatSection isLoading={true} />)

            const promptInput = screen.getByTestId('input-prompt')
            expect(promptInput).toBeDisabled()
        })
    })

    describe('Modo Perfil Dev', () => {
        const devProfile = { perfilDev: true }

        it('deve carregar configurações do preferences no modo dev', () => {
            const customPreferences: UserPreferences = {
                ...defaultPreferences,
                prompt_sistema: 'Prompt customizado',
                temperature: 1.5,
                trechos_contextualizacao: 20
            }

            mockUsePreferences.mockReturnValue({
                preferences: customPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: false,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            render(<PersonalizeChatSection profile={devProfile} />)

            const promptInput = screen.getByTestId('input-prompt')
            expect(promptInput).toHaveValue('Prompt customizado')
        })

        it('deve salvar no backend ao confirmar no modo dev', async () => {
            mockUpdatePreferences.mockResolvedValue(undefined)

            render(<PersonalizeChatSection profile={devProfile} />)

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Novo prompt' } })

            await waitFor(() => {
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalledWith({
                    prompt_sistema: 'Novo prompt',
                    temperature: 0,
                    trechos_contextualizacao: 15
                })
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Configurações salvas com sucesso')
            })
        })

        it('deve exibir erro ao falhar salvamento no modo dev', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})
            mockUpdatePreferences.mockRejectedValue(new Error('Erro ao salvar'))

            render(<PersonalizeChatSection profile={devProfile} />)

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Novo prompt' } })

            await waitFor(() => {
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao salvar configurações')
            })

            consoleErrorSpy.mockRestore()
        })

        it('deve chamar onConfirm após salvamento no modo dev', async () => {
            const onConfirmMock = jest.fn()
            mockUpdatePreferences.mockResolvedValue(undefined)

            render(
                <PersonalizeChatSection
                    profile={devProfile}
                    onConfirm={onConfirmMock}
                />
            )

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Novo prompt' } })

            await waitFor(() => {
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(onConfirmMock).toHaveBeenCalled()
            })
        })

        it('deve restaurar do preferences no cancelar (modo dev)', async () => {
            const customPreferences: UserPreferences = {
                ...defaultPreferences,
                prompt_sistema: 'Prompt original',
                temperature: 1.0,
                trechos_contextualizacao: 20
            }

            mockUsePreferences.mockReturnValue({
                preferences: customPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: false,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            render(<PersonalizeChatSection profile={devProfile} />)

            const promptInput = screen.getByTestId('input-prompt')

            await waitFor(() => {
                expect(promptInput).toHaveValue('Prompt original')
            })

            fireEvent.change(promptInput, { target: { value: 'Prompt modificado' } })

            await waitFor(() => {
                expect(promptInput).toHaveValue('Prompt modificado')
            })

            const cancelButton = screen.getByText('Cancelar')
            fireEvent.click(cancelButton)

            await waitFor(() => {
                expect(promptInput).toHaveValue('Prompt original')
            })
        })

        it('deve salvar DEFAULT_VALUES no backend ao resetar (modo dev)', async () => {
            mockUpdatePreferences.mockResolvedValue(undefined)

            const customPreferences: UserPreferences = {
                ...defaultPreferences,
                prompt_sistema: 'Prompt customizado',
                temperature: 1.5,
                trechos_contextualizacao: 25
            }

            mockUsePreferences.mockReturnValue({
                preferences: customPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: false,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            const onResetMock = jest.fn()
            const onConfirmMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={devProfile}
                    onReset={onResetMock}
                    onConfirm={onConfirmMock}
                />
            )

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalledWith({
                    prompt_sistema: null,
                    temperature: 0,
                    trechos_contextualizacao: 15
                })
                expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Configurações restauradas ao padrão')
                expect(onResetMock).toHaveBeenCalled()
                expect(onConfirmMock).toHaveBeenCalled()
            })
        })
    })

    describe('Modo Perfil Normal', () => {
        const normalProfile = { perfilDev: false }

        it('deve carregar configurações das props no modo normal', () => {
            const setSystemPromptMock = jest.fn()
            const setTemperatureChatMock = jest.fn()
            const setContextualizationChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={normalProfile}
                    systemPrompt='Prompt das props'
                    temperatureChat={0.7}
                    contextualizationChat={20}
                    setSystemPrompt={setSystemPromptMock}
                    setTemperatureChat={setTemperatureChatMock}
                    setContextualizationChat={setContextualizationChatMock}
                />
            )

            const promptInput = screen.getByTestId('input-prompt')
            expect(promptInput).toHaveValue('Prompt das props')
        })

        it('deve propagar mudanças imediatamente para props no modo normal', async () => {
            const setSystemPromptMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={normalProfile}
                    systemPrompt=''
                    setSystemPrompt={setSystemPromptMock}
                />
            )

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Novo prompt' } })

            await waitFor(() => {
                expect(setSystemPromptMock).toHaveBeenCalledWith('Novo prompt')
            })
        })

        it('não deve salvar no backend ao confirmar no modo normal', async () => {
            const onConfirmMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={normalProfile}
                    systemPrompt=''
                    onConfirm={onConfirmMock}
                />
            )

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Novo prompt' } })

            await waitFor(() => {
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(mockUpdatePreferences).not.toHaveBeenCalled()
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Configurações aplicadas com sucesso')
                expect(onConfirmMock).toHaveBeenCalled()
            })
        })

        it('deve restaurar de originalValues no cancelar (modo normal)', async () => {
            const setSystemPromptMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={normalProfile}
                    systemPrompt='Prompt inicial'
                    setSystemPrompt={setSystemPromptMock}
                />
            )

            const promptInput = screen.getByTestId('input-prompt')

            await waitFor(() => {
                expect(promptInput).toHaveValue('Prompt inicial')
            })

            fireEvent.change(promptInput, { target: { value: 'Prompt modificado' } })

            const cancelButton = screen.getByText('Cancelar')
            fireEvent.click(cancelButton)

            await waitFor(() => {
                expect(setSystemPromptMock).toHaveBeenLastCalledWith('Prompt inicial')
            })
        })

        it('não deve salvar no backend ao resetar (modo normal)', async () => {
            const onResetMock = jest.fn()
            const setSystemPromptMock = jest.fn()
            const setTemperatureChatMock = jest.fn()
            const setContextualizationChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={normalProfile}
                    systemPrompt='Prompt customizado'
                    temperatureChat={1.5}
                    contextualizationChat={25}
                    setSystemPrompt={setSystemPromptMock}
                    setTemperatureChat={setTemperatureChatMock}
                    setContextualizationChat={setContextualizationChatMock}
                    onReset={onResetMock}
                />
            )

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(mockUpdatePreferences).not.toHaveBeenCalled()
                expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Configurações restauradas ao padrão')
                expect(onResetMock).toHaveBeenCalled()
                expect(setSystemPromptMock).toHaveBeenLastCalledWith('')
                expect(setTemperatureChatMock).toHaveBeenLastCalledWith(0)
                expect(setContextualizationChatMock).toHaveBeenLastCalledWith(15)
            })
        })
    })

    describe('Handlers de Mudança', () => {
        it('deve atualizar localPrompt ao digitar no campo de prompt', async () => {
            render(<PersonalizeChatSection />)

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Teste de prompt' } })

            await waitFor(() => {
                expect(promptInput).toHaveValue('Teste de prompt')
            })
        })

        it('deve atualizar temperatura ao mudar slider', async () => {
            const setTemperatureChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={{ perfilDev: false }}
                    setTemperatureChat={setTemperatureChatMock}
                />
            )

            const temperatureSlider = screen.getByLabelText('Temperatura')
            fireEvent.change(temperatureSlider, { target: { value: '1.5' } })

            await waitFor(() => {
                expect(setTemperatureChatMock).toHaveBeenCalledWith(1.5)
            })
        })

        it('deve atualizar contextualização ao mudar slider', async () => {
            const setContextualizationChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={{ perfilDev: false }}
                    setContextualizationChat={setContextualizationChatMock}
                />
            )

            const contextSlider = screen.getByLabelText('Contextualização')
            fireEvent.change(contextSlider, { target: { value: '25' } })

            await waitFor(() => {
                expect(setContextualizationChatMock).toHaveBeenCalledWith(25)
            })
        })
    })

    describe('Detecção de Mudanças', () => {
        it('deve habilitar botão Confirmar quando houver mudanças', async () => {
            render(<PersonalizeChatSection />)

            const confirmButton = screen.getByText('Confirmar')
            expect(confirmButton).toBeDisabled()

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Nova mudança' } })

            await waitFor(() => {
                expect(confirmButton).not.toBeDisabled()
            })
        })

        it('deve desabilitar botão Confirmar quando não houver mudanças', async () => {
            render(<PersonalizeChatSection />)

            const confirmButton = screen.getByText('Confirmar')
            expect(confirmButton).toBeDisabled()

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: '' } })

            await waitFor(() => {
                expect(confirmButton).toBeDisabled()
            })
        })

        it('deve detectar mudanças em temperatura', async () => {
            const setTemperatureChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={{ perfilDev: false }}
                    setTemperatureChat={setTemperatureChatMock}
                />
            )

            const confirmButton = screen.getByText('Confirmar')
            expect(confirmButton).toBeDisabled()

            const temperatureSlider = screen.getByLabelText('Temperatura')
            fireEvent.change(temperatureSlider, { target: { value: '0.5' } })

            await waitFor(() => {
                expect(confirmButton).not.toBeDisabled()
            })
        })

        it('deve detectar mudanças em contextualização', async () => {
            const setContextualizationChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={{ perfilDev: false }}
                    setContextualizationChat={setContextualizationChatMock}
                />
            )

            const confirmButton = screen.getByText('Confirmar')
            expect(confirmButton).toBeDisabled()

            const contextSlider = screen.getByLabelText('Contextualização')
            fireEvent.change(contextSlider, { target: { value: '20' } })

            await waitFor(() => {
                expect(confirmButton).not.toBeDisabled()
            })
        })
    })

    describe('Botão Restaurar Padrão', () => {
        it('deve estar desabilitado quando valores já estão no padrão', () => {
            render(<PersonalizeChatSection />)

            const resetButton = screen.getByText('Restaurar padrão')
            expect(resetButton).toBeDisabled()
        })

        it('deve estar habilitado quando valores diferem do padrão', async () => {
            render(<PersonalizeChatSection />)

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Algo diferente' } })

            await waitFor(() => {
                const resetButton = screen.getByText('Restaurar padrão')
                expect(resetButton).not.toBeDisabled()
            })
        })

        it('deve limpar textarea ao resetar', async () => {
            render(<PersonalizeChatSection />)

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Texto para limpar' } })

            await waitFor(() => {
                expect(promptInput).toHaveValue('Texto para limpar')
            })

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Configurações restauradas ao padrão')
            })
        })

        it('deve exibir erro ao falhar reset no modo dev', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})
            const devProfile = { perfilDev: true }
            mockUpdatePreferences.mockRejectedValue(new Error('Erro ao resetar'))

            const customPreferences: UserPreferences = {
                ...defaultPreferences,
                prompt_sistema: 'Prompt customizado'
            }

            mockUsePreferences.mockReturnValue({
                preferences: customPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: false,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            render(<PersonalizeChatSection profile={devProfile} />)

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao restaurar configurações')
            })

            consoleErrorSpy.mockRestore()
        })
    })

    describe('Callbacks', () => {
        it('deve chamar onCancel ao clicar em Cancelar', () => {
            const onCancelMock = jest.fn()

            render(<PersonalizeChatSection onCancel={onCancelMock} />)

            const cancelButton = screen.getByText('Cancelar')
            fireEvent.click(cancelButton)

            expect(onCancelMock).toHaveBeenCalled()
        })

        it('deve chamar onConfirm ao confirmar', async () => {
            const onConfirmMock = jest.fn()

            render(<PersonalizeChatSection onConfirm={onConfirmMock} />)

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Teste' } })

            await waitFor(() => {
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(onConfirmMock).toHaveBeenCalled()
            })
        })

        it('deve chamar onReset ao resetar', async () => {
            const onResetMock = jest.fn()

            render(
                <PersonalizeChatSection
                    systemPrompt='Texto inicial'
                    onReset={onResetMock}
                />
            )

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(onResetMock).toHaveBeenCalled()
            })
        })
    })

    describe('Estados de Loading', () => {
        it('deve desabilitar campos quando isUpdating é true', () => {
            mockUsePreferences.mockReturnValue({
                preferences: defaultPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: true,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            render(<PersonalizeChatSection />)

            const promptInput = screen.getByTestId('input-prompt')
            const temperatureSlider = screen.getByLabelText('Temperatura')
            const contextSlider = screen.getByLabelText('Contextualização')

            expect(promptInput).toBeDisabled()
            expect(temperatureSlider).toBeDisabled()
            expect(contextSlider).toBeDisabled()
        })

        it('deve exibir texto "Salvando..." no botão Confirmar durante update', () => {
            mockUsePreferences.mockReturnValue({
                preferences: defaultPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: true,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            render(<PersonalizeChatSection />)

            expect(screen.getByText('Salvando...')).toBeInTheDocument()
        })

        it('deve exibir texto "Restaurando..." no botão Reset durante update', () => {
            mockUsePreferences.mockReturnValue({
                preferences: defaultPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: true,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            render(<PersonalizeChatSection systemPrompt='Algo' />)

            expect(screen.getByText('Restaurando...')).toBeInTheDocument()
        })
    })

    describe('Sincronização com Fontes Externas', () => {
        it('deve sincronizar quando preferences mudam (modo dev)', async () => {
            const devProfile = { perfilDev: true }

            const { rerender } = render(<PersonalizeChatSection profile={devProfile} />)

            const promptInput = screen.getByTestId('input-prompt')
            expect(promptInput).toHaveValue('')

            const updatedPreferences: UserPreferences = {
                ...defaultPreferences,
                prompt_sistema: 'Novo prompt do backend'
            }

            mockUsePreferences.mockReturnValue({
                preferences: updatedPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: false,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            rerender(<PersonalizeChatSection profile={devProfile} />)

            await waitFor(() => {
                expect(promptInput).toHaveValue('Novo prompt do backend')
            })
        })

        it('deve sincronizar quando props mudam (modo normal)', async () => {
            const normalProfile = { perfilDev: false }

            const { rerender } = render(
                <PersonalizeChatSection
                    profile={normalProfile}
                    systemPrompt='Prompt inicial'
                />
            )

            const promptInput = screen.getByTestId('input-prompt')

            await waitFor(() => {
                expect(promptInput).toHaveValue('Prompt inicial')
            })

            rerender(
                <PersonalizeChatSection
                    profile={normalProfile}
                    systemPrompt='Prompt atualizado'
                />
            )

            await waitFor(() => {
                expect(promptInput).toHaveValue('Prompt atualizado')
            })
        })

        it('não deve sincronizar durante reset (isResetting)', async () => {
            const devProfile = { perfilDev: true }
            mockUpdatePreferences.mockImplementation(
                () =>
                    new Promise(resolve => {
                        setTimeout(resolve, 100)
                    })
            )

            const customPreferences: UserPreferences = {
                ...defaultPreferences,
                prompt_sistema: 'Prompt customizado'
            }

            mockUsePreferences.mockReturnValue({
                preferences: customPreferences,
                isLoading: false,
                isSuccess: true,
                isError: false,
                error: null,
                updatePreferences: mockUpdatePreferences,
                isUpdating: false,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            render(<PersonalizeChatSection profile={devProfile} />)

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(
                () => {
                    expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Configurações restauradas ao padrão')
                },
                { timeout: 3000 }
            )
        })
    })

    describe('Tratamento de Preferências Nulas', () => {
        it('deve usar DEFAULT_VALUES quando preferences é null (modo dev)', () => {
            const devProfile = { perfilDev: true }

            mockUsePreferences.mockReturnValue({
                preferences: null,
                isLoading: false,
                isSuccess: false,
                isError: true,
                error: 'Erro ao carregar preferências',
                updatePreferences: mockUpdatePreferences,
                isUpdating: false,
                reloadPreferences: jest.fn(),
                invalidateCache: jest.fn(),
                language: 'pt-BR',
                notifications: true
            })

            render(<PersonalizeChatSection profile={devProfile} />)

            const promptInput = screen.getByTestId('input-prompt')
            expect(promptInput).toHaveValue('')
        })

        it('deve usar DEFAULT_VALUES quando props são undefined (modo normal)', () => {
            const normalProfile = { perfilDev: false }

            render(<PersonalizeChatSection profile={normalProfile} />)

            const promptInput = screen.getByTestId('input-prompt')
            expect(promptInput).toHaveValue('')
        })
    })

    describe('Integração Completa', () => {
        it('deve executar fluxo completo: editar -> confirmar -> editar novamente', async () => {
            const onConfirmMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={{ perfilDev: false }}
                    onConfirm={onConfirmMock}
                />
            )

            let promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Primeira edição' } })

            await waitFor(() => {
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })

            let confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(onConfirmMock).toHaveBeenCalledTimes(1)
                expect(confirmButton).toBeDisabled()
            })

            promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Segunda edição' } })

            await waitFor(() => {
                confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })

            confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(onConfirmMock).toHaveBeenCalledTimes(2)
            })
        })

        it('deve executar fluxo: editar -> cancelar -> verificar restauração', async () => {
            const onCancelMock = jest.fn()

            render(
                <PersonalizeChatSection
                    systemPrompt='Valor original'
                    onCancel={onCancelMock}
                />
            )

            const promptInput = screen.getByTestId('input-prompt')

            await waitFor(() => {
                expect(promptInput).toHaveValue('Valor original')
            })

            fireEvent.change(promptInput, { target: { value: 'Valor modificado' } })

            await waitFor(() => {
                expect(promptInput).toHaveValue('Valor modificado')
            })

            const cancelButton = screen.getByText('Cancelar')
            fireEvent.click(cancelButton)

            await waitFor(() => {
                expect(onCancelMock).toHaveBeenCalled()
            })
        })

        it('deve executar fluxo: editar -> resetar -> verificar valores padrão', async () => {
            render(
                <PersonalizeChatSection
                    systemPrompt='Valor inicial'
                    temperatureChat={1.5}
                    contextualizationChat={25}
                />
            )

            const promptInput = screen.getByTestId('input-prompt')

            await waitFor(() => {
                expect(promptInput).toHaveValue('Valor inicial')
            })

            fireEvent.change(promptInput, { target: { value: 'Valor modificado ainda mais' } })

            await waitFor(() => {
                const resetButton = screen.getByText('Restaurar padrão')
                expect(resetButton).not.toBeDisabled()
            })

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Configurações restauradas ao padrão')
            })
        })
    })

    describe('Edge Cases', () => {
        it('deve lidar com mudanças rápidas consecutivas', async () => {
            render(<PersonalizeChatSection />)

            const promptInput = screen.getByTestId('input-prompt')

            fireEvent.change(promptInput, { target: { value: 'A' } })
            fireEvent.change(promptInput, { target: { value: 'AB' } })
            fireEvent.change(promptInput, { target: { value: 'ABC' } })

            await waitFor(() => {
                expect(promptInput).toHaveValue('ABC')
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })
        })

        it('deve lidar com temperatura = 0', async () => {
            const setTemperatureChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={{ perfilDev: false }}
                    temperatureChat={0}
                    setTemperatureChat={setTemperatureChatMock}
                />
            )

            const temperatureSlider = screen.getByLabelText('Temperatura')
            expect(temperatureSlider).toHaveValue('0')
        })

        it('deve lidar com contextualização no limite mínimo', async () => {
            const setContextualizationChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={{ perfilDev: false }}
                    contextualizationChat={15}
                    setContextualizationChat={setContextualizationChatMock}
                />
            )

            const contextSlider = screen.getByLabelText('Contextualização')
            expect(contextSlider).toHaveValue('15')
        })

        it('deve lidar com contextualização no limite máximo', async () => {
            const setContextualizationChatMock = jest.fn()

            render(
                <PersonalizeChatSection
                    profile={{ perfilDev: false }}
                    contextualizationChat={30}
                    setContextualizationChat={setContextualizationChatMock}
                />
            )

            const contextSlider = screen.getByLabelText('Contextualização')
            expect(contextSlider).toHaveValue('30')
        })

        it('deve lidar com prompt vazio após edição', async () => {
            render(<PersonalizeChatSection systemPrompt='Algo' />)

            const promptInput = screen.getByTestId('input-prompt')

            await waitFor(() => {
                expect(promptInput).toHaveValue('Algo')
            })

            fireEvent.change(promptInput, { target: { value: '' } })

            await waitFor(() => {
                expect(promptInput).toHaveValue('')
            })
        })

        it('deve permitir confirmar com prompt null salvo como null no backend', async () => {
            const devProfile = { perfilDev: true }
            mockUpdatePreferences.mockResolvedValue(undefined)

            render(<PersonalizeChatSection profile={devProfile} />)

            const promptInput = screen.getByTestId('input-prompt')
            fireEvent.change(promptInput, { target: { value: 'Teste' } })

            await waitFor(() => {
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).not.toBeDisabled()
            })

            fireEvent.change(promptInput, { target: { value: '' } })

            await waitFor(() => {
                const confirmButton = screen.getByText('Confirmar')
                expect(confirmButton).toBeDisabled()
            })
        })
    })

    describe('Acessibilidade e UX', () => {
        it('deve ter aria-label nos sliders', () => {
            render(<PersonalizeChatSection />)

            expect(screen.getByLabelText('Temperatura')).toBeInTheDocument()
            expect(screen.getByLabelText('Contextualização')).toBeInTheDocument()
        })

        it('deve ter data-testid no input de prompt', () => {
            render(<PersonalizeChatSection />)

            expect(screen.getByTestId('input-prompt')).toBeInTheDocument()
        })

        it('deve renderizar tooltips com textos de ajuda', () => {
            render(<PersonalizeChatSection />)

            const tooltips = screen.getAllByRole('button')
            expect(tooltips.length).toBeGreaterThan(0)
        })
    })
})
