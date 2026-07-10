import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import SettingsModal from '../../../components/settings/SettingsModal'

// Mock dos subcomponentes
jest.mock('../../../components/settings/personalize-chats/PersonalizeChatSection', () => ({
    __esModule: true,
    default: () => <div data-testid='personalize-chat-section' />
}))

jest.mock('../../../components/settings/personalize-theme/ThemeSection', () => ({
    __esModule: true,
    default: () => <div data-testid='theme-section' />
}))

jest.mock('../../../components/simple-loading/SimpleLoading', () => ({
    __esModule: true,
    default: () => <div data-testid='simple-loading' />
}))

// Mock do usePreferences
const mockUsePreferences = jest.fn()
jest.mock('../../../hooks/usePreferences', () => ({
    usePreferences: () => mockUsePreferences()
}))

const defaultPreferencesReturn = {
    preferences: { darkMode: false },
    isLoading: false,
    isUpdating: false,
    error: null
}

const defaultProps = {
    open: true,
    onClose: jest.fn(),
    onConfirm: jest.fn(),
    onReset: jest.fn(),
    onCancel: jest.fn(),
    systemPrompt: 'test prompt',
    setSystemPrompt: jest.fn(),
    temperatureChat: 0.7,
    setTemperatureChat: jest.fn(),
    contextualizationChat: 15,
    setContextualizationChat: jest.fn()
}

describe('SettingsModal', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        mockUsePreferences.mockReturnValue(defaultPreferencesReturn)
    })

    describe('Renderização básica', () => {
        it('deve renderizar o modal quando open=true', () => {
            render(<SettingsModal {...defaultProps} />)
            expect(screen.getAllByText('Configurações').length).toBeGreaterThan(0)
        })

        it('não deve renderizar conteúdo visível quando open=false', () => {
            render(
                <SettingsModal
                    {...defaultProps}
                    open={false}
                />
            )
            expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
        })

        it('deve renderizar as seções de navegação: Aparência e Configurações', () => {
            render(<SettingsModal {...defaultProps} />)
            expect(screen.getAllByText('Aparência').length).toBeGreaterThan(0)
            expect(screen.getAllByText('Configurações').length).toBeGreaterThan(0)
        })

        it('deve exibir ThemeSection como seção ativa por padrão', () => {
            render(<SettingsModal {...defaultProps} />)
            expect(screen.getByTestId('theme-section')).toBeInTheDocument()
        })

        it('deve exibir o título da seção ativa no header', () => {
            render(<SettingsModal {...defaultProps} />)
            // Busca especificamente pelo h4 do header
            expect(screen.getByRole('heading', { level: 4, name: 'Aparência' })).toBeInTheDocument()
        })
    })

    describe('Loading state', () => {
        it('deve exibir SimpleLoading quando isLoading=true', () => {
            mockUsePreferences.mockReturnValue({ ...defaultPreferencesReturn, isLoading: true })
            render(<SettingsModal {...defaultProps} />)
            expect(screen.getByTestId('simple-loading')).toBeInTheDocument()
        })

        it('deve exibir texto "Carregando configurações..." quando isLoading=true', () => {
            mockUsePreferences.mockReturnValue({ ...defaultPreferencesReturn, isLoading: true })
            render(<SettingsModal {...defaultProps} />)
            expect(screen.getByText('Carregando configurações...')).toBeInTheDocument()
        })

        it('não deve exibir SimpleLoading quando isLoading=false', () => {
            render(<SettingsModal {...defaultProps} />)
            expect(screen.queryByTestId('simple-loading')).not.toBeInTheDocument()
        })
    })

    describe('Error state', () => {
        it('deve exibir Alert de erro quando error não é null', () => {
            mockUsePreferences.mockReturnValue({
                ...defaultPreferencesReturn,
                error: 'Erro ao carregar preferências'
            })
            render(<SettingsModal {...defaultProps} />)
            expect(screen.getByText('Erro ao carregar preferências')).toBeInTheDocument()
        })

        it('não deve exibir Alert quando error é null', () => {
            render(<SettingsModal {...defaultProps} />)
            expect(screen.queryByRole('alert')).not.toBeInTheDocument()
        })
    })

    describe('Navegação entre seções', () => {
        it('deve exibir PersonalizeChatSection ao clicar em "Configurações"', async () => {
            render(<SettingsModal {...defaultProps} />)
            const configItem = screen.getByText('Configurações', { selector: '.MuiListItemText-primary, span, p' })
            fireEvent.click(configItem)
            await waitFor(() => {
                expect(screen.getByTestId('personalize-chat-section')).toBeInTheDocument()
            })
        })

        it('deve voltar a exibir ThemeSection ao clicar em "Aparência"', async () => {
            render(<SettingsModal {...defaultProps} />)

            // Navega para Configurações
            fireEvent.click(screen.getByText('Configurações', { selector: '.MuiListItemText-primary, span, p' }))

            await waitFor(() => {
                expect(screen.getByTestId('personalize-chat-section')).toBeInTheDocument()
            })

            // Volta para Aparência
            fireEvent.click(screen.getByText('Aparência'))
            await waitFor(() => {
                expect(screen.getByTestId('theme-section')).toBeInTheDocument()
            })
        })

        it('deve resetar seção ativa para "theme" ao reabrir o modal', async () => {
            const { rerender } = render(
                <SettingsModal
                    {...defaultProps}
                    open={true}
                />
            )

            // Navega para Configurações
            fireEvent.click(screen.getByText('Configurações', { selector: '.MuiListItemText-primary, span, p' }))

            // Fecha o modal
            rerender(
                <SettingsModal
                    {...defaultProps}
                    open={false}
                />
            )
            // Reabre o modal
            rerender(
                <SettingsModal
                    {...defaultProps}
                    open={true}
                />
            )

            await waitFor(() => {
                expect(screen.getByTestId('theme-section')).toBeInTheDocument()
            })
        })
    })

    describe('Botões de fechar', () => {
        it('deve chamar onClose ao clicar no botão X do sidebar', () => {
            render(<SettingsModal {...defaultProps} />)
            const closeButtons = screen.getAllByRole('button')
            // Primeiro botão X é o do sidebar
            fireEvent.click(closeButtons.find(btn => btn.querySelector('.icon-x'))!)
            expect(defaultProps.onClose).toHaveBeenCalled()
        })

        it('deve desabilitar botões quando isUpdating=true', () => {
            mockUsePreferences.mockReturnValue({ ...defaultPreferencesReturn, isUpdating: true })
            render(<SettingsModal {...defaultProps} />)
            const iconButtons = screen.getAllByRole('button').filter(btn => btn.querySelector('.icon-x'))
            iconButtons.forEach(btn => {
                expect(btn).toBeDisabled()
            })
        })

        it('deve desabilitar itens de navegação quando isUpdating=true', () => {
            mockUsePreferences.mockReturnValue({ ...defaultPreferencesReturn, isUpdating: true })
            render(<SettingsModal {...defaultProps} />)
            // MuiListItem com button prop tem role="button" e aria-disabled="true"
            const navItems = screen.getAllByRole('button', { name: /Aparência|Configurações/ })
            navItems.forEach(item => {
                expect(item).toHaveAttribute('aria-disabled', 'true')
            })
        })
    })

    describe('Props opcionais com valores padrão', () => {
        it('deve renderizar sem erros com apenas open e onClose', () => {
            render(
                <SettingsModal
                    open={true}
                    onClose={jest.fn()}
                />
            )
            expect(screen.getAllByText('Aparência').length).toBeGreaterThan(0)
        })

        it('deve renderizar sem erros sem profile', () => {
            render(
                <SettingsModal
                    {...defaultProps}
                    profile={undefined}
                />
            )
            expect(screen.getAllByText('Aparência').length).toBeGreaterThan(0)
        })

        it('deve renderizar com profile.perfilDev=true', () => {
            render(
                <SettingsModal
                    {...defaultProps}
                    profile={{ perfilDev: true }}
                />
            )
            expect(screen.getAllByText('Aparência').length).toBeGreaterThan(0)
        })
    })
})
