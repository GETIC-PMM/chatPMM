import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import ThemeSection from 'src/components/settings/personalize-theme/ThemeSection'
import { useThemeContext } from 'src/context/ThemeContext'
import { usePreferences } from 'src/hooks/usePreferences'
import { useAlert } from 'src/context/AlertContext'

jest.mock('src/context/ThemeContext', () => ({
    useThemeContext: jest.fn()
}))

jest.mock('src/hooks/usePreferences', () => ({
    usePreferences: jest.fn()
}))

jest.mock('src/context/AlertContext', () => ({
    useAlert: jest.fn()
}))

jest.mock('src/design-system', () => ({
    ButtonUnio: ({ children, onClick, disabled, variant, className }: any) => (
        <button
            onClick={onClick}
            disabled={disabled}
            data-variant={variant}
            className={className}>
            {children}
        </button>
    )
}))

jest.mock('src/assets/imagens/box-tema-claro.svg', () => 'box-tema-claro.svg')
jest.mock('src/assets/imagens/box-tema-escuro.svg', () => 'box-tema-escuro.svg')
jest.mock('src/assets/imagens/box-tema-sistema.svg', () => 'box-tema-sistema.svg')

jest.mock('src/components/settings/personalize-theme/ThemeSection.scss', () => ({}))

describe('ThemeSection Component', () => {
    const mockSetTheme = jest.fn()
    const mockUpdatePreferences = jest.fn()
    const mockHandleAlert = jest.fn()
    const mockOnClose = jest.fn()

    beforeEach(() => {
        jest.clearAllMocks()
        ;(useThemeContext as jest.Mock).mockReturnValue({
            setTheme: mockSetTheme
        })
        ;(usePreferences as jest.Mock).mockReturnValue({
            preferences: { theme: 'light' },
            isUpdating: false,
            updatePreferences: mockUpdatePreferences
        })
        ;(useAlert as jest.Mock).mockReturnValue({
            handleAlert: mockHandleAlert
        })

        mockUpdatePreferences.mockResolvedValue(undefined)
        mockSetTheme.mockResolvedValue(undefined)
    })

    describe('Rendering', () => {
        it('should render all theme options', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            expect(screen.getByText('Claro')).toBeInTheDocument()
            expect(screen.getByText('Escuro')).toBeInTheDocument()
            expect(screen.getByText('Sistema')).toBeInTheDocument()
        })

        it('should render action buttons', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            expect(screen.getByText('Restaurar padrão')).toBeInTheDocument()
            expect(screen.getByText('Cancelar')).toBeInTheDocument()
            expect(screen.getByText('Confirmar')).toBeInTheDocument()
        })

        it('should render helper text', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            expect(screen.getByText('O tema será aplicado após confirmar')).toBeInTheDocument()
        })

        it('should render theme preview images', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            expect(screen.getByAltText('Preview do tema Claro')).toBeInTheDocument()
            expect(screen.getByAltText('Preview do tema Escuro')).toBeInTheDocument()
            expect(screen.getByAltText('Preview do tema Sistema')).toBeInTheDocument()
        })
    })

    describe('Initial State', () => {
        it('should initialize with light theme when preferences is light', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'light' },
                isUpdating: false,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const lightRadio = screen.getAllByRole('radio')[0]
            expect(lightRadio).toBeChecked()
        })

        it('should initialize with dark theme when preferences is dark', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'dark' },
                isUpdating: false,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'dark' }}
                    isLoading={false}
                />
            )

            const darkRadio = screen.getAllByRole('radio')[1]
            expect(darkRadio).toBeChecked()
        })
    })

    describe('Theme Selection', () => {
        it('should select light theme when clicking on light card', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const lightCard = screen.getByText('Claro').closest('.theme-section__card')
            fireEvent.click(lightCard!)

            const lightRadio = screen.getAllByRole('radio')[0]
            expect(lightRadio).toBeChecked()
        })

        it('should select dark theme when clicking on dark card', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const darkCard = screen.getByText('Escuro').closest('.theme-section__card')
            fireEvent.click(darkCard!)

            const darkRadio = screen.getAllByRole('radio')[1]
            expect(darkRadio).toBeChecked()
        })

        it('should not select system theme when clicking on disabled system card', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const systemCard = screen.getByText('Sistema').closest('.theme-section__card')
            fireEvent.click(systemCard!)

            const systemRadio = screen.getAllByRole('radio')[2]
            expect(systemRadio).not.toBeChecked()
        })
    })

    describe('Confirm Action', () => {
        it('should call updatePreferences and setTheme when confirming dark theme', async () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                    onClose={mockOnClose}
                />
            )

            const darkCard = screen.getByText('Escuro').closest('.theme-section__card')
            fireEvent.click(darkCard!)

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalledWith({ theme: 'dark' })
                expect(mockSetTheme).toHaveBeenCalledWith(true)
                expect(mockOnClose).toHaveBeenCalled()
            })
        })

        it('should call updatePreferences and setTheme when confirming light theme', async () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'dark' },
                isUpdating: false,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'dark' }}
                    isLoading={false}
                    onClose={mockOnClose}
                />
            )

            const lightCard = screen.getByText('Claro').closest('.theme-section__card')
            fireEvent.click(lightCard!)

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalledWith({ theme: 'light' })
                expect(mockSetTheme).toHaveBeenCalledWith(false)
                expect(mockOnClose).toHaveBeenCalled()
            })
        })

        it('should handle errors when confirm fails', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            mockUpdatePreferences.mockRejectedValueOnce(new Error('Update failed'))

            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const darkCard = screen.getByText('Escuro').closest('.theme-section__card')
            fireEvent.click(darkCard!)

            const confirmButton = screen.getByText('Confirmar')
            fireEvent.click(confirmButton)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao aplicar tema')
            })

            consoleErrorSpy.mockRestore()
        })
    })

    describe('Cancel Action', () => {
        it('should revert theme selection and call onClose when canceling', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                    onClose={mockOnClose}
                />
            )

            const darkCard = screen.getByText('Escuro').closest('.theme-section__card')
            fireEvent.click(darkCard!)

            const cancelButton = screen.getByText('Cancelar')
            fireEvent.click(cancelButton)

            const lightRadio = screen.getAllByRole('radio')[0]
            expect(lightRadio).toBeChecked()
            expect(mockOnClose).toHaveBeenCalled()
        })
    })

    describe('Reset Action', () => {
        it('should reset to default light theme from dark theme', async () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'dark' },
                isUpdating: false,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'dark' }}
                    isLoading={false}
                    onClose={mockOnClose}
                />
            )

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(mockUpdatePreferences).toHaveBeenCalledWith({ theme: 'light' })
                expect(mockSetTheme).toHaveBeenCalledWith(false)
                expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Tema restaurado ao padrão')
                expect(mockOnClose).toHaveBeenCalled()
            })
        })

        it('should handle errors when reset fails', async () => {
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation()
            mockUpdatePreferences.mockRejectedValueOnce(new Error('Reset failed'))
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'dark' },
                isUpdating: false,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'dark' }}
                    isLoading={false}
                />
            )

            const resetButton = screen.getByText('Restaurar padrão')
            fireEvent.click(resetButton)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao restaurar tema')
            })

            consoleErrorSpy.mockRestore()
        })
    })

    describe('Button States', () => {
        it('should disable confirm button when no changes are made', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const confirmButton = screen.getByText('Confirmar')
            expect(confirmButton).toBeDisabled()
        })

        it('should enable confirm button when theme is changed', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const darkCard = screen.getByText('Escuro').closest('.theme-section__card')
            fireEvent.click(darkCard!)

            const confirmButton = screen.getByText('Confirmar')
            expect(confirmButton).not.toBeDisabled()
        })

        it('should disable reset button when already on default theme', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const resetButton = screen.getByText('Restaurar padrão')
            expect(resetButton).toBeDisabled()
        })

        it('should enable reset button when on non-default theme', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'dark' },
                isUpdating: false,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'dark' }}
                    isLoading={false}
                />
            )

            const resetButton = screen.getByText('Restaurar padrão')
            expect(resetButton).not.toBeDisabled()
        })

        it('should disable all buttons when isUpdating is true', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'dark' },
                isUpdating: true,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'dark' }}
                    isLoading={false}
                />
            )

            expect(screen.getByText('Restaurando...')).toBeDisabled()
            expect(screen.getByText('Cancelar')).toBeDisabled()
            expect(screen.getByText('Salvando...')).toBeDisabled()
        })
    })

    describe('Loading States', () => {
        it('should show loading text on reset button when updating', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'dark' },
                isUpdating: true,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'dark' }}
                    isLoading={false}
                />
            )

            expect(screen.getByText('Restaurando...')).toBeInTheDocument()
        })

        it('should show loading text on confirm button when updating', () => {
            // eslint-disable-next-line @typescript-eslint/no-extra-semi
            ;(usePreferences as jest.Mock).mockReturnValue({
                preferences: { theme: 'light' },
                isUpdating: true,
                updatePreferences: mockUpdatePreferences
            })

            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            expect(screen.getByText('Salvando...')).toBeInTheDocument()
        })
    })

    describe('System Theme Option', () => {
        it('should disable system theme radio button', () => {
            render(
                <ThemeSection
                    preferences={{ theme: 'light' }}
                    isLoading={false}
                />
            )

            const systemRadio = screen.getAllByRole('radio')[2]
            expect(systemRadio).toBeDisabled()
        })
    })
})
