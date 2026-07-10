import React, { useEffect, useState, useRef } from 'react'
import { useAlert } from 'src/context/AlertContext'
import { ButtonUnio, TextFieldUnio } from 'src/design-system'
import { usePreferences } from 'src/hooks/usePreferences'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, Slider, Alert, Divider } from '@mui/material'

import './PersonalizeChatSection.scss'

interface PersonalizeChatSectionProps {
    isLoading?: boolean
    profile?: { perfilDev?: boolean }
    onConfirm?: () => void
    onReset?: () => void
    onCancel?: () => void
    systemPrompt?: string
    setSystemPrompt?: React.Dispatch<React.SetStateAction<string>>
    temperatureChat?: number
    setTemperatureChat?: (value: number) => void
    contextualizationChat?: number
    setContextualizationChat?: (value: number) => void
}

interface ChatSettings {
    prompt: string
    temperature: number
    contextualization: number
}

const DEFAULT_VALUES: ChatSettings = {
    prompt: '',
    temperature: 0,
    contextualization: 15
} as const

const PersonalizeChatSection: React.FC<PersonalizeChatSectionProps> = ({
    isLoading = false,
    profile,
    onConfirm,
    onReset,
    onCancel,
    systemPrompt,
    setSystemPrompt,
    temperatureChat,
    setTemperatureChat,
    contextualizationChat,
    setContextualizationChat
}) => {
    // ==================== HOOKS ====================
    const { preferences, isUpdating, updatePreferences } = usePreferences()
    const { handleAlert } = useAlert()

    // ==================== ESTADOS LOCAIS ====================
    const [localPrompt, setLocalPrompt] = useState('')
    const [localTemp, setLocalTemp] = useState(0)
    const [localContext, setLocalContext] = useState(15)
    const [resetKey, setResetKey] = useState(0)
    const [isResetting, setIsResetting] = useState(false)
    const [hasChanges, setHasChanges] = useState(false)
    const textareaRef = useRef<HTMLTextAreaElement>(null)

    const [originalValues, setOriginalValues] = useState<ChatSettings>(DEFAULT_VALUES)

    const isDevProfile = profile?.perfilDev === true

    // ==================== FUNÇÕES AUXILIARES ====================
    const getSettingsFromPreferences = (): ChatSettings => {
        if (!preferences) return DEFAULT_VALUES

        return {
            prompt: preferences.prompt_sistema ?? DEFAULT_VALUES.prompt,
            temperature: preferences.temperature ?? DEFAULT_VALUES.temperature,
            contextualization: preferences.trechos_contextualizacao ?? DEFAULT_VALUES.contextualization
        }
    }

    const getSettingsFromProps = (): ChatSettings => ({
        prompt: systemPrompt ?? DEFAULT_VALUES.prompt,
        temperature: temperatureChat ?? DEFAULT_VALUES.temperature,
        contextualization: contextualizationChat ?? DEFAULT_VALUES.contextualization
    })

    const updateAllSettings = (settings: ChatSettings) => {
        setLocalPrompt(settings.prompt)
        setLocalTemp(settings.temperature)
        setLocalContext(settings.contextualization)

        if (setSystemPrompt) setSystemPrompt(settings.prompt)
        if (setTemperatureChat) setTemperatureChat(settings.temperature)
        if (setContextualizationChat) setContextualizationChat(settings.contextualization)
    }

    const checkForChanges = () => {
        const hasPromptChanged = localPrompt !== originalValues.prompt
        const hasTempChanged = localTemp !== originalValues.temperature
        const hasContextChanged = localContext !== originalValues.contextualization

        setHasChanges(hasPromptChanged || hasTempChanged || hasContextChanged)
    }

    const clearTextareaValue = () => {
        if (textareaRef.current) {
            textareaRef.current.value = DEFAULT_VALUES.prompt
        }
    }

    const saveToPreferences = async (settings: ChatSettings) => {
        const dataToSave = {
            prompt_sistema: settings.prompt || null,
            temperature: settings.temperature,
            trechos_contextualizacao: settings.contextualization
        }
        await updatePreferences(dataToSave)
    }

    // ==================== EFFECTS ====================
    useEffect(() => {
        checkForChanges()
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [localPrompt, localTemp, localContext, originalValues])

    useEffect(() => {
        if (isResetting) return

        const settings = isDevProfile ? getSettingsFromPreferences() : getSettingsFromProps()

        updateAllSettings(settings)
        setOriginalValues(settings)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [profile?.perfilDev, preferences, isResetting, systemPrompt, temperatureChat, contextualizationChat])

    // ==================== HANDLERS ====================
    const handleChangeSystemPrompt = (event: React.ChangeEvent<HTMLInputElement>) => {
        const value = event.target.value
        setLocalPrompt(value)

        if (!isDevProfile && setSystemPrompt) {
            setSystemPrompt(value)
        }
    }

    const handleTemperatureChange = (newValue: number) => {
        setLocalTemp(newValue)
        if (!isDevProfile && setTemperatureChat) {
            setTemperatureChat(newValue)
        }
    }

    const handleContextChange = (newValue: number) => {
        setLocalContext(newValue)
        if (!isDevProfile && setContextualizationChat) {
            setContextualizationChat(newValue)
        }
    }

    const handleCancel = () => {
        const settings = isDevProfile ? getSettingsFromPreferences() : originalValues

        updateAllSettings(settings)
        setHasChanges(false)

        if (onCancel) onCancel()
    }

    const handleConfirm = async () => {
        try {
            const currentSettings: ChatSettings = {
                prompt: localPrompt,
                temperature: localTemp,
                contextualization: localContext
            }

            if (isDevProfile) {
                await saveToPreferences(currentSettings)
                handleAlert('success', 'Configurações salvas com sucesso')
            } else {
                handleAlert('success', 'Configurações aplicadas com sucesso')
            }

            updateAllSettings(currentSettings)
            setOriginalValues(currentSettings)
            setHasChanges(false)

            if (onConfirm) onConfirm()
        } catch (error) {
            console.error('Erro ao salvar:', error)
            handleAlert('error', 'Erro ao salvar configurações')
        }
    }

    const handleReset = async () => {
        try {
            setIsResetting(true)

            updateAllSettings(DEFAULT_VALUES)
            setResetKey(prev => prev + 1)
            clearTextareaValue()

            if (isDevProfile) {
                await saveToPreferences(DEFAULT_VALUES)
                if (onReset) onReset()
                if (onConfirm) onConfirm()
            } else if (onReset) {
                onReset()
            }

            setOriginalValues(DEFAULT_VALUES)
            setHasChanges(false)
            handleAlert('info', 'Configurações restauradas ao padrão')
        } catch (error) {
            console.error('Erro ao resetar:', error)
            handleAlert('error', 'Erro ao restaurar configurações')
        } finally {
            setIsResetting(false)
        }
    }

    // ==================== COMPUTED VALUES ====================
    const isSettingLoading = isLoading || isUpdating
    const canReset =
        localPrompt !== DEFAULT_VALUES.prompt ||
        localTemp !== DEFAULT_VALUES.temperature ||
        localContext !== DEFAULT_VALUES.contextualization
    const canConfirm = hasChanges

    // ==================== RENDER ====================
    return (
        <Box className='personalize-chat-section'>
            <Box className='personalize-chat-section__group'>
                <Box className='personalize-chat-section__label-group'>
                    <Box className='personalize-chat-section__title'>Prompt do sistema</Box>
                    <Box className='personalize-chat-section__description'>
                        Descreva claramente como você quer que o chatTCU atue ou responda
                    </Box>
                </Box>

                <TextFieldUnio
                    key={`prompt-${resetKey}-${isResetting ? 'resetting' : 'normal'}`}
                    placeholder='Digite aqui o prompt do sistema'
                    value={localPrompt}
                    onChange={handleChangeSystemPrompt}
                    inputRef={textareaRef}
                    fullWidth
                    className='personalize-chat-section__textarea'
                    multiline
                    minRows={2}
                    maxRows={4}
                    disabled={isSettingLoading}
                    inputProps={{
                        'data-testid': 'input-prompt',
                        style: { fontSize: '12px' }
                    }}
                />
            </Box>

            <Box className='personalize-chat-section__group'>
                <Box className='personalize-chat-section__label-group'>
                    <Box className='personalize-chat-section__title'>Temperatura</Box>
                    <Box className='personalize-chat-section__description'>{formatMessage('label.proximoZero')}</Box>
                    {/* <Tooltip
                        placement='top'
                        title={formatMessage('label.proximoZero')}
                        arrow>
                        <IconButton size='small'>
                            <span className='icon-help-circle personalize-chat-section__help' />
                        </IconButton>
                    </Tooltip> */}
                </Box>

                <Box className='personalize-chat-section__group--bordered'>
                    <Box className='personalize-chat-section__slider-container'>
                        <Slider
                            key={`temp-${resetKey}`}
                            className='personalize-chat-section__slider'
                            aria-label='Temperatura'
                            valueLabelDisplay='auto'
                            step={0.1}
                            defaultValue={0}
                            max={2.0}
                            value={localTemp}
                            onChange={(_, newValue) => handleTemperatureChange(newValue as number)}
                            disabled={isSettingLoading}
                        />
                    </Box>

                    <Box className='personalize-chat-section__description'>
                        <span className='personalize-chat-section__description-highlight'>
                            Menos criativo (respostas mais previsíveis)
                        </span>
                        <span className='personalize-chat-section__description-highlight'>
                            Mais criativo (respostas mais específicas)
                        </span>
                    </Box>
                </Box>
            </Box>

            <Box className='personalize-chat-section__group'>
                <Box className='personalize-chat-section__label-group'>
                    <Box className='personalize-chat-section__title'>Trecho de contextualização</Box>
                    <Box className='personalize-chat-section__description'>{formatMessage('label.qtdTrechos')}</Box>

                    {/* <Tooltip
                        placement='top'
                        title={formatMessage('label.qtdTrechos')}
                        arrow>
                        <IconButton size='small'>
                            <span className='icon-help-circle personalize-chat-section__help' />
                        </IconButton>
                    </Tooltip> */}
                </Box>

                <Box className='personalize-chat-section__group--bordered'>
                    <Box className='personalize-chat-section__slider-container'>
                        <Slider
                            key={`context-${resetKey}`}
                            className='personalize-chat-section__slider'
                            aria-label='Contextualização'
                            step={1}
                            defaultValue={15}
                            min={15}
                            max={30}
                            valueLabelDisplay='auto'
                            value={localContext}
                            onChange={(_, newValue) => handleContextChange(newValue as number)}
                            disabled={isSettingLoading}
                        />
                    </Box>

                    <Box className='personalize-chat-section__description'>
                        <span className='personalize-chat-section__description-highlight'>
                            Menor contexto (respostas mais específicas)
                        </span>
                        <span className='personalize-chat-section__description-highlight'>
                            Maior contexto (respostas mais detalhadas)
                        </span>
                    </Box>
                </Box>
            </Box>

            <Alert
                severity='warning'
                className='personalize-chat-section__alert'
                icon={<span className='icon-alert-triangle' />}>
                Alterar estes parâmetros impactará diretamente a qualidade e o estilo das respostas
            </Alert>

            <Divider />

            <Box className='personalize-chat-section__actions'>
                <ButtonUnio
                    variant='outlined'
                    onClick={handleReset}
                    disabled={isSettingLoading || !canReset}>
                    {isUpdating ? 'Restaurando...' : 'Restaurar padrão'}
                </ButtonUnio>

                <ButtonUnio
                    variant='outlined'
                    onClick={handleCancel}
                    disabled={isSettingLoading}>
                    Cancelar
                </ButtonUnio>

                <ButtonUnio
                    variant='contained'
                    onClick={handleConfirm}
                    disabled={isSettingLoading || !canConfirm}>
                    {isUpdating ? 'Salvando...' : 'Confirmar'}
                </ButtonUnio>
            </Box>
        </Box>
    )
}

export default PersonalizeChatSection
