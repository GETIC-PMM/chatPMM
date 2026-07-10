import {
    Alert,
    Box,
    Dialog,
    DialogActions,
    DialogContent,
    Divider,
    IconButton,
    Slider,
    TextField,
    Tooltip,
    Typography,
    Select,
    MenuItem,
    ListSubheader
} from '@mui/material'
import React, { useEffect, useState, useCallback, useMemo } from 'react'
import { ButtonUnio, FormControlUnio } from 'src/design-system'
import { usePreferences } from 'src/hooks/usePreferences'
import { listAllModels } from 'src/infrastructure/api'
import { PreferencesUpdate } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'
import { ModelChat } from 'src/shared/interfaces/ModelChat'

import { useQuery } from '@tanstack/react-query'

import './DialogTemperature.scss'

type MuiDialogPassthroughProps = Omit<React.ComponentProps<typeof Dialog>, 'open' | 'onClose'>

interface IDialogTemperatureProps {
    open: boolean
    onClose: (openModal: boolean) => void
    textareaRef: React.RefObject<HTMLTextAreaElement>
    onConfirm: () => void
    onReset: () => void
    systemPrompt: string
    setSystemPrompt: React.Dispatch<React.SetStateAction<string>>
    temperatureChat: number
    setTemperatureChat: (value: number) => void
    contextualizationChat: number
    setContextualizationChat: (value: number) => void
    profile?: { perfilDev?: boolean }
    dialogProps?: MuiDialogPassthroughProps
}

const DEFAULT_VALUES = {
    prompt: '',
    temperature: 0,
    contextualization: 15,
    defaultModel: 'GPT-4o'
} as const

const mapBackendModelToFrontend = (backendModel: any): ModelChat => {
    return {
        name: backendModel.name,
        display_name: backendModel.display_name,
        description: backendModel.description,
        icon: backendModel.icon,
        is_beta: backendModel.is_beta,
        is_legacy: backendModel.legado ?? backendModel.is_legacy ?? false,
        max_words: backendModel.max_words,
        max_input_tokens: backendModel.max_input_tokens,
        max_output_tokens: backendModel.max_output_tokens,
        stream_support: backendModel.stream_support,
        inputs: backendModel.inputs,
        outputs: backendModel.outputs,
        reasoning_support: backendModel.reasoning_support,
        selected: false,
        output_reasoning: backendModel.output_reasoning,
        web_search_support: backendModel.web_search_support
    } as ModelChat
}

const isLegacy = (m: any): boolean => Boolean(m.is_legacy ?? m.legado)

const groupModels = (models: ModelChat[] | undefined) => {
    const safeModels: ModelChat[] = Array.isArray(models) ? models : []
    const legacyModels = safeModels.filter(m => isLegacy(m))
    const betaModels = safeModels.filter(m => m.is_beta && !isLegacy(m))
    const mainModels = safeModels.filter(m => !m.is_beta && !isLegacy(m))
    return { mainModels, betaModels, legacyModels }
}

const getProviderGroup = (m: ModelChat): 'openai' | 'google' | 'anthropic' | 'deepseek' | 'other' => {
    const name = `${m.name ?? ''} ${m.display_name ?? ''}`.toLowerCase()
    const icon = (m.icon ?? '').toLowerCase()

    if (name.includes('claude') || name.includes('anthropic') || icon.includes('claude')) return 'anthropic'
    if (name.includes('deepseek') || icon.includes('deepseek')) return 'deepseek'
    if (
        name.includes('gpt') ||
        name.includes('openai') ||
        name.includes('o1') ||
        name.includes('o3') ||
        icon.includes('openai') ||
        icon.includes('gpt')
    )
        return 'openai'
    if (name.includes('gemini') || name.includes('google') || icon.includes('google') || icon.includes('gemini'))
        return 'google'
    return 'other'
}

const CustomIcon = ({ open, ...props }: any) => {
    return (
        <span
            {...props}
            className={`${props.className} ${open ? 'icon-chevron-up' : 'icon-chevron-down'}`}
        />
    )
}

const DialogTemperature: React.FC<IDialogTemperatureProps> = ({
    open,
    onClose,
    textareaRef,
    onConfirm,
    onReset,
    systemPrompt,
    setSystemPrompt,
    temperatureChat,
    setTemperatureChat,
    contextualizationChat,
    setContextualizationChat,
    profile,
    dialogProps
}) => {
    const { preferences, isUpdating, updatePreferences } = usePreferences()
    const [prompt, setPrompt] = useState('')
    const [temp, setTemp] = useState(0)
    const [context, setContext] = useState(15)
    const [resetKey, setResetKey] = useState(0)
    const [isResetting, setIsResetting] = useState(false)

    const [selectedModelName, setSelectedModelName] = useState<string>(DEFAULT_VALUES.defaultModel)

    const [snapshotValues, setSnapshotValues] = useState<{
        prompt: string
        temperature: number
        contextualization: number
        llm_padrao: string
    }>({
        prompt: '',
        temperature: 0,
        contextualization: 15,
        llm_padrao: DEFAULT_VALUES.defaultModel
    })

    const transformData = useCallback((data: any) => {
        if (Array.isArray(data)) {
            return data.filter((model): model is ModelChat => model !== null && !!model.display_name)
        }
        if (!data?.modelos) return []
        return data.modelos
            .map((model: any) => {
                if (!model?.display_name) return null
                return mapBackendModelToFrontend(model)
            })
            .filter((model): model is ModelChat => model !== null)
    }, [])

    const { data: modelChatsData } = useQuery<any, unknown, ModelChat[]>({
        queryKey: ['modelChats'],
        queryFn: listAllModels,
        select: transformData,
        staleTime: Infinity,
        cacheTime: Infinity,
        refetchOnWindowFocus: false
    })
    const currentPrompt = prompt
    const currentTemp = temp
    const currentContext = context

    const hasChanges =
        currentPrompt !== snapshotValues.prompt ||
        currentTemp !== snapshotValues.temperature ||
        currentContext !== snapshotValues.contextualization ||
        selectedModelName !== snapshotValues.llm_padrao

    useEffect(() => {
        if (!open) return

        if (preferences && !isResetting) {
            const prompt = preferences.prompt_sistema ?? DEFAULT_VALUES.prompt
            const temp = preferences.temperature ?? DEFAULT_VALUES.temperature
            const context = preferences.trechos_contextualizacao ?? DEFAULT_VALUES.contextualization
            const llm_padrao = preferences.llm_padrao ?? DEFAULT_VALUES.defaultModel

            setSelectedModelName(llm_padrao)
            setPrompt(prompt)
            setTemp(temp)
            setContext(context)
            setSnapshotValues({
                prompt,
                temperature: temp,
                contextualization: context,
                llm_padrao
            })
        } else if (!profile?.perfilDev) {
            setSnapshotValues({
                prompt: systemPrompt,
                temperature: temperatureChat,
                contextualization: contextualizationChat,
                llm_padrao: selectedModelName
            })
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [open, preferences, profile?.perfilDev, isResetting])

    const handleChangeSystemPrompt = (event: React.ChangeEvent<HTMLInputElement>) => {
        setPrompt(event.target.value)
    }

    const handleTemperatureChange = (newValue: number) => {
        setTemp(newValue)
    }

    const handleContextChange = (newValue: number) => {
        setContext(newValue)
    }

    const handleModelChange = (event: any) => {
        setSelectedModelName(event.target.value)
    }

    const handleClose = () => {
        if (profile?.perfilDev) setIsResetting(false)
        onClose(false)
    }

    const handleConfirm = async () => {
        try {
            const updateData: any = {
                prompt_sistema: currentPrompt || null,
                temperature: currentTemp,
                trechos_contextualizacao: currentContext,
                llm_padrao: selectedModelName
            }

            await updatePreferences(updateData)

            setSystemPrompt(currentPrompt)
            setTemperatureChat(currentTemp)
            setContextualizationChat(currentContext)

            setSnapshotValues({
                prompt: currentPrompt,
                temperature: currentTemp,
                contextualization: currentContext,
                llm_padrao: selectedModelName
            })
            onConfirm()
            onClose(false)
        } catch (error) {
            console.error('Erro ao salvar:', error)
            alert('Erro ao salvar configurações.')
        }
    }

    const handleReset = async () => {
        try {
            setIsResetting(true)
            setPrompt(DEFAULT_VALUES.prompt)
            setTemp(DEFAULT_VALUES.temperature)
            setContext(DEFAULT_VALUES.contextualization)
            setSystemPrompt(DEFAULT_VALUES.prompt)
            setTemperatureChat(DEFAULT_VALUES.temperature)
            setContextualizationChat(DEFAULT_VALUES.contextualization)
            setResetKey(prev => prev + 1)
            if (textareaRef.current) {
                textareaRef.current.value = DEFAULT_VALUES.prompt
            }
            const updateData: PreferencesUpdate = {
                prompt_sistema: null,
                temperature: DEFAULT_VALUES.temperature,
                trechos_contextualizacao: DEFAULT_VALUES.contextualization,
                llm_padrao: DEFAULT_VALUES.defaultModel
            }

            await updatePreferences(updateData)
            setSnapshotValues({
                prompt: DEFAULT_VALUES.prompt,
                temperature: DEFAULT_VALUES.temperature,
                contextualization: DEFAULT_VALUES.contextualization,
                llm_padrao: DEFAULT_VALUES.defaultModel
            })

            setResetKey(prev => prev + 1)
            onReset()
            onClose(false)
        } catch (error) {
            console.error('Erro ao resetar:', error)
            alert('Erro ao restaurar configurações.')
        } finally {
            setIsResetting(false)
        }
    }

    const canReset =
        currentPrompt !== DEFAULT_VALUES.prompt ||
        currentTemp !== DEFAULT_VALUES.temperature ||
        currentContext !== DEFAULT_VALUES.contextualization ||
        selectedModelName !== DEFAULT_VALUES.defaultModel

    const canConfirm = hasChanges && !isUpdating

    const getPromptFieldKey = () => {
        const resetStatus = isResetting ? 'resetting' : 'normal'
        return `prompt-${resetKey}-${resetStatus}`
    }

    const groupedModelItems = useMemo(() => {
        const models = Array.isArray(modelChatsData) ? modelChatsData : []
        const { mainModels, betaModels, legacyModels } = groupModels(models)

        const makeOrdered = (arr: ModelChat[]) =>
            [...arr].sort((a, b) => {
                if (a.display_name === selectedModelName) return -1
                if (b.display_name === selectedModelName) return 1
                return 0
            })

        const orderedLegacy = makeOrdered(legacyModels)

        const renderModels = (arr: ModelChat[]) =>
            arr.map(model => (
                <MenuItem
                    key={model.display_name}
                    value={model.display_name}>
                    <Box className='dialog-temperature__menu-item'>
                        <Box className='dialog-temperature__menu-item-left'>
                            <span className={model.icon} />
                            <span>{model.display_name}</span>
                        </Box>

                        {model.display_name === selectedModelName && (
                            <span className='icon-pin dialog-temperature__pin-icon' />
                        )}
                    </Box>
                </MenuItem>
            ))

        const selectedModel = models.find(m => m.display_name === selectedModelName)
        const nonLegacy = makeOrdered([...mainModels, ...betaModels])

        const nonLegacyWithoutSelected = selectedModel
            ? nonLegacy.filter(m => m.display_name !== selectedModel.display_name)
            : nonLegacy

        const legacyWithoutSelected = selectedModel
            ? orderedLegacy.filter(m => m.display_name !== selectedModel.display_name)
            : orderedLegacy

        const openAiModels = nonLegacyWithoutSelected.filter(m => getProviderGroup(m) === 'openai')
        const googleModels = nonLegacyWithoutSelected.filter(m => getProviderGroup(m) === 'google')
        const anthropicModels = nonLegacyWithoutSelected.filter(m => getProviderGroup(m) === 'anthropic')
        const deepSeekModels = nonLegacyWithoutSelected.filter(m => getProviderGroup(m) === 'deepseek')
        const otherModels = nonLegacyWithoutSelected.filter(m => getProviderGroup(m) === 'other')

        const renderSection = (key: string, label: string, arr: ModelChat[], hasMore: boolean) => {
            if (arr.length === 0) return []
            return [
                <ListSubheader
                    key={`subheader-${key}`}
                    className={`dialog-temperature__vendor-label${
                        key === 'default' ? ' dialog-temperature__vendor-label--default' : ''
                    }`}>
                    {label}
                </ListSubheader>,
                ...renderModels(arr),
                ...(hasMore
                    ? [
                          <Divider
                              key={`divider-${key}`}
                              variant='middle'
                          />
                      ]
                    : [])
            ]
        }

        const hasOtherGroups =
            openAiModels.length > 0 ||
            googleModels.length > 0 ||
            anthropicModels.length > 0 ||
            deepSeekModels.length > 0 ||
            otherModels.length > 0 ||
            legacyWithoutSelected.length > 0

        return [
            ...(selectedModel ? renderSection('default', 'Padrão', [selectedModel], hasOtherGroups) : []),
            ...renderSection(
                'anthropic',
                'Anthropic',
                anthropicModels,
                deepSeekModels.length > 0 || otherModels.length > 0 || legacyWithoutSelected.length > 0
            ),
            ...renderSection(
                'google',
                'Google',
                googleModels,
                anthropicModels.length > 0 ||
                    deepSeekModels.length > 0 ||
                    otherModels.length > 0 ||
                    legacyWithoutSelected.length > 0
            ),
            ...renderSection(
                'openai',
                'OpenAI',
                openAiModels,
                googleModels.length > 0 ||
                    anthropicModels.length > 0 ||
                    deepSeekModels.length > 0 ||
                    otherModels.length > 0 ||
                    legacyWithoutSelected.length > 0
            ),
            ...renderSection(
                'deepseek',
                'DeepSeek',
                deepSeekModels,
                otherModels.length > 0 || legacyWithoutSelected.length > 0
            ),
            ...renderSection('other', 'Outros modelos', otherModels, legacyWithoutSelected.length > 0),
            ...renderSection('legacy', 'Modelos Legados', legacyWithoutSelected, false)
        ]
    }, [modelChatsData, selectedModelName])

    return (
        <Dialog
            open={open}
            onClose={handleClose}
            {...dialogProps}>
            <DialogContent className='dialog-temperature__content'>
                <Box className='dialog-temperature__header'>
                    <h3 className='dialog-temperature__title'>{formatMessage('label.configuracoes')}</h3>
                    <IconButton
                        size='medium'
                        aria-label=''
                        onClick={handleClose}
                        disabled={isUpdating}>
                        <Box className='icon-x' />
                    </IconButton>
                </Box>
                {/* ==================== LLM Padrão ==================== */}
                <Box className='dialog-temperature__section'>
                    <Box>
                        <Box className='dialog-temperature__section-title'>LLM Padrão</Box>
                        <Box className='dialog-temperature__section-substitle'>
                            Selecione o modelo de linguagem padrão para suas conversas
                        </Box>
                    </Box>

                    <FormControlUnio
                        fullWidth
                        size='small'
                        className='Ohara'>
                        <Select
                            value={selectedModelName}
                            onChange={handleModelChange}
                            disabled={isUpdating}
                            displayEmpty
                            IconComponent={CustomIcon}
                            MenuProps={{
                                PaperProps: {
                                    className: 'dialog-temperature__select-paper'
                                }
                            }}
                            renderValue={selected => {
                                const models = Array.isArray(modelChatsData) ? modelChatsData : []
                                const selectedModel = models.find(m => m.display_name === selected)
                                return (
                                    <Box className='dialog-temperature__select-value'>
                                        <span className={selectedModel?.icon ?? 'icon-chat-gpt'} />
                                        <span>{selected}</span>
                                    </Box>
                                )
                            }}>
                            {groupedModelItems}
                        </Select>
                    </FormControlUnio>
                </Box>
                <Box className='dialog-temperature__section'>
                    <Box>
                        <Box className='dialog-temperature__section-title'>
                            Prompt do Sistema
                            <Tooltip
                                title={formatMessage('label.instrucoesFornecidas')}
                                arrow>
                                <IconButton size='small'>
                                    <span className='icon-help-circle' />
                                </IconButton>
                            </Tooltip>
                        </Box>
                        <Box className='dialog-temperature__section-substitle'>
                            Descreva claramente como você quer que o chatTCU atue ou responda
                        </Box>
                    </Box>
                    <Box>
                        <TextField
                            key={getPromptFieldKey()}
                            placeholder='Digite aqui o prompt do sistema'
                            value={currentPrompt}
                            onChange={handleChangeSystemPrompt}
                            inputRef={textareaRef}
                            fullWidth
                            multiline
                            minRows={2}
                            maxRows={5}
                            disabled={isUpdating}
                            inputProps={{
                                'data-testid': 'input-prompt',
                                className: 'dialog-temperature__prompt-input'
                            }}
                        />
                    </Box>
                </Box>
                <Box className='dialog-temperature__section'>
                    <Box className='dialog-temperature__section-label'>
                        <Box className='dialog-temperature__section-title'>Temperatura</Box>
                        <Box className='dialog-temperature__section-substitle'>
                            {formatMessage('label.proximoZero')}
                        </Box>
                    </Box>
                    <Box className='dialog-temperature__section--bordered'>
                        <Box className='dialog-temperature__slider-container'>
                            <Slider
                                key={`temp-${resetKey}`}
                                className='ios-slider'
                                aria-label='ios slider'
                                valueLabelDisplay='auto'
                                step={0.1}
                                defaultValue={0}
                                max={2.0}
                                value={currentTemp}
                                onChange={(_, newValue) => handleTemperatureChange(newValue as number)}
                                disabled={isUpdating}
                            />
                            <Box className='dialog-temperature__number'>{currentTemp}</Box>
                        </Box>
                        <Box className='dialog-temperature__description'>
                            <span className='dialog-temperature__description-highlight'>
                                Menos criativo (respostas mais previsíveis)
                            </span>
                            <span className='dialog-temperature__description-highlight'>
                                Mais criativo (respostas mais específicas)
                            </span>
                        </Box>
                    </Box>
                </Box>
                <Box className='dialog-temperature__section'>
                    <Box className='dialog-temperature__section-label'>
                        <Box className='dialog-temperature__section-title'>Trechos para contextualização</Box>
                        <Box className='dialog-temperature__section-substitle'>{formatMessage('label.qtdTrechos')}</Box>
                    </Box>
                    <Box className='dialog-temperature__section--bordered'>
                        <Box className='dialog-temperature__slider-container'>
                            <Slider
                                key={`context-${resetKey}`}
                                className='ios-slider'
                                aria-label='ios slider'
                                step={1}
                                defaultValue={15}
                                min={15}
                                max={30}
                                valueLabelDisplay='auto'
                                value={currentContext}
                                onChange={(_, newValue) => handleContextChange(newValue as number)}
                                disabled={isUpdating}
                            />
                            <Box className='dialog-temperature__number'>{currentContext}</Box>
                        </Box>
                        <Typography
                            component='div'
                            className='dialog-temperature__description'>
                            <span className='dialog-temperature__description-highlight'>
                                Menor contexto (respostas mais específicas)
                            </span>
                            <span className='dialog-temperature__description-highlight'>
                                Maior contexto (respostas mais detalhadas)
                            </span>
                        </Typography>
                    </Box>
                </Box>
                <Alert
                    severity='warning'
                    className='personalize-chat-section__alert'
                    icon={<span className='icon-alert-triangle' />}>
                    Alterar estes parâmetros impactará diretamente a qualidade e o estilo das respostas
                </Alert>
                {/* ==================== BOTÕES ==================== */}
                <Divider />
                <Box>
                    <DialogActions className='dialog-temperature__botao'>
                        <ButtonUnio
                            size='medium'
                            onClick={handleReset}
                            disabled={isUpdating || !canReset}>
                            <Typography variant='button'>
                                {isUpdating ? 'Restaurando...' : 'Restaurar padrões'}
                            </Typography>
                        </ButtonUnio>
                        <ButtonUnio
                            size='medium'
                            onClick={handleClose}
                            variant='outlined'
                            disabled={isUpdating}>
                            <Typography variant='button'>Cancelar</Typography>
                        </ButtonUnio>
                        <ButtonUnio
                            size='medium'
                            onClick={handleConfirm}
                            variant='contained'
                            color='primary'
                            disabled={isUpdating || !canConfirm}>
                            <Typography variant='button'>{isUpdating ? 'Salvando...' : 'Confirmar'}</Typography>
                        </ButtonUnio>
                    </DialogActions>
                </Box>
            </DialogContent>
        </Dialog>
    )
}

export default DialogTemperature
