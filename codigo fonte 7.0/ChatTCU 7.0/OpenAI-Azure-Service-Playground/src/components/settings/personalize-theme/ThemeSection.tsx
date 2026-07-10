import { useState, useEffect } from 'react'
import { ButtonUnio } from 'src/design-system'
import { usePreferences } from 'src/hooks/usePreferences'
import { useAlert } from 'src/context/AlertContext'
import { PreferencesUpdate } from 'src/infrastructure/utils/types'

import { Box, Typography, Card, CardContent, Radio } from '@mui/material'

import boxTemaClaroImg from '../../../assets/imagens/box-tema-claro.svg'
import boxTemaEscuroImg from '../../../assets/imagens/box-tema-escuro.svg'
import boxSistemaImg from '../../../assets/imagens/box-tema-sistema.svg'
import { useThemeContext } from '../../../context/ThemeContext'

import './ThemeSection.scss'

interface ThemeSectionProps {
    preferences: any
    isLoading: boolean
    onClose?: () => void
}

type ThemeOption = {
    id: 'light' | 'dark' | 'system'
    label: string
    image: string
    disabled?: boolean
}

const DEFAULT_VALUES = {
    theme: 'light'
} as const

const ThemeSection: React.FC<ThemeSectionProps> = ({ onClose }) => {
    // ==================== HOOKS ====================
    const { setTheme } = useThemeContext()
    const { preferences, isUpdating, updatePreferences } = usePreferences()
    const { handleAlert } = useAlert()

    // ==================== ESTADOS LOCAIS ====================
    const [selectedTheme, setSelectedTheme] = useState<'light' | 'dark'>('light')
    const [hasChanges, setHasChanges] = useState(false)

    // ==================== VALORES ORIGINAIS ====================
    const [originalValues, setOriginalValues] = useState<{ theme: 'light' | 'dark' }>({
        theme: 'light'
    })

    const themeOptions: ThemeOption[] = [
        {
            id: 'light',
            label: 'Claro',
            image: boxTemaClaroImg
        },
        {
            id: 'dark',
            label: 'Escuro',
            image: boxTemaEscuroImg
        },
        {
            id: 'system',
            label: 'Sistema',
            image: boxSistemaImg,
            disabled: true
        }
    ]

    // ==================== DETECTAR MUDANÇAS ====================
    const checkForChanges = () => {
        const hasThemeChanged = selectedTheme !== originalValues.theme
        setHasChanges(hasThemeChanged)
    }

    useEffect(() => {
        checkForChanges()
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [selectedTheme, originalValues])

    // ==================== INICIALIZAÇÃO ====================
    useEffect(() => {
        if (preferences) {
            const theme = preferences.theme === 'dark' ? 'dark' : 'light'

            setSelectedTheme(theme)
            setOriginalValues({ theme })
            setHasChanges(false)
        }
    }, [preferences])

    // ==================== HANDLERS ====================
    // Apenas seleciona visualmente, não aplica ainda
    const handleThemeSelection = (themeId: 'light' | 'dark' | 'system') => {
        if (themeId === 'system') return
        setSelectedTheme(themeId as 'light' | 'dark')
    }

    // Cancela e fecha
    const handleCancel = () => {
        // Reverte para valores originais
        setSelectedTheme(originalValues.theme)
        setHasChanges(false)
        onClose?.()
    }

    const handleConfirm = async () => {
        try {
            const updateData: PreferencesUpdate = { theme: selectedTheme }
            await updatePreferences(updateData)

            await setTheme(selectedTheme === 'dark')

            setOriginalValues({ theme: selectedTheme })
            setHasChanges(false)

            onClose?.()
        } catch (error) {
            console.error('ThemeSection: erro ao aplicar tema:', error)
            handleAlert('error', 'Erro ao aplicar tema')
        }
    }

    const handleReset = async () => {
        try {
            setSelectedTheme('light')

            const updateData: PreferencesUpdate = { theme: DEFAULT_VALUES.theme }
            await updatePreferences(updateData)

            await setTheme(false)

            setOriginalValues({ theme: 'light' })
            setHasChanges(false)

            handleAlert('info', 'Tema restaurado ao padrão')

            onClose?.()
        } catch (error) {
            console.error('ThemeSection: erro ao restaurar tema:', error)
            handleAlert('error', 'Erro ao restaurar tema')
        }
    }

    const isSettingLoading = isUpdating
    const canReset = selectedTheme !== DEFAULT_VALUES.theme
    const canConfirm = hasChanges

    return (
        <Box className='theme-section'>
            <Box className='theme-section__cards'>
                {themeOptions.map(option => (
                    <Box
                        key={option.id}
                        className={`theme-section__card-wrapper ${
                            option.disabled ? 'theme-section__card-wrapper--disabled' : ''
                        }`}>
                        <Card
                            className={`theme-section__card ${
                                selectedTheme === option.id ? 'theme-section__card--selected' : ''
                            } ${option.disabled ? 'theme-section__card--disabled' : ''}`}
                            onClick={() => !option.disabled && handleThemeSelection(option.id)}>
                            <CardContent className='theme-section__card-content'>
                                <Box className={`theme-section__preview theme-section__preview--${option.id}`}>
                                    <img
                                        src={option.image}
                                        alt={`Preview do tema ${option.label}`}
                                        className='theme-section__preview-image'
                                    />
                                </Box>
                                <Box className='theme-section__box-card-checkbox'>
                                    <Typography className='theme-section__card-label'>{option.label}</Typography>

                                    <Radio
                                        color='primary'
                                        checked={selectedTheme === option.id}
                                        disabled={option.disabled}
                                        className='theme-section__radio'
                                        size='small'
                                    />
                                </Box>
                            </CardContent>
                        </Card>
                    </Box>
                ))}
                <Typography
                    variant='caption'
                    className='theme-section__caption'
                    color='textSecondary'
                    sx={{ mt: 2, display: 'block', textAlign: 'center' }}>
                    O tema será aplicado após confirmar
                </Typography>
            </Box>

            <Box className='theme-section__actions'>
                <ButtonUnio
                    variant='outlined'
                    className='theme-section__button'
                    onClick={handleCancel}
                    disabled={isSettingLoading}>
                    Cancelar
                </ButtonUnio>
                <ButtonUnio
                    variant='outlined'
                    className='theme-section__button'
                    onClick={handleReset}
                    disabled={isSettingLoading || !canReset}>
                    {isUpdating ? 'Restaurando...' : 'Restaurar padrão'}
                </ButtonUnio>
                <ButtonUnio
                    variant='contained'
                    className='theme-section__button'
                    onClick={handleConfirm}
                    disabled={isSettingLoading || !canConfirm}>
                    {isUpdating ? 'Salvando...' : 'Confirmar'}
                </ButtonUnio>
            </Box>
        </Box>
    )
}

export default ThemeSection
