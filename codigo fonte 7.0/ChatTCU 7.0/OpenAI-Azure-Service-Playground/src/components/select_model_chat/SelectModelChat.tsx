import {
    atualizaBasesConhecimentosDesabilitadoNoCache,
    atualizaBasesConhecimentosSelecionadoNoCache,
    getBasesConhecimentosByValue,
    getBasesConhecimentosSelecionadoDoCache
} from '../sidebar/history/BasesConhecimentosAccordion'
import {
    Box,
    Divider,
    Fade,
    FormControlLabel,
    IconButton,
    ListItem,
    ListItemIcon,
    ListSubheader,
    Switch,
    Typography,
    useMediaQuery,
    useTheme
} from '@mui/material'
import React, { useCallback, useEffect, useRef, useState } from 'react'
import { useAlert } from 'src/context/AlertContext'
import { ButtonUnio, ToggleUnio } from 'src/design-system'
import { usePreferences } from 'src/hooks/usePreferences'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { UserPreferences } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'

import { useQuery, useQueryClient, QueryClient } from '@tanstack/react-query'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemText from '@mui/material/ListItemText'
import Menu from '@mui/material/Menu'
import PsychologyOutlinedIcon from '@mui/icons-material/PsychologyOutlined'
import Tooltip from '@mui/material/Tooltip'

import { AgentModel } from '../../shared/interfaces/AgentModel'
import { ModelChat } from '../../shared/interfaces/ModelChat'
import { listAllModels } from '../../infrastructure/api'
import If from '../operator/if'

import './SelectModelChat.scss'

interface SelectionIndicatorProps {
    isHovered: boolean
    isDefault: boolean
    onSetDefault: (e: React.MouseEvent) => void
    onMouseEnter: () => void
    onMouseLeave: () => void
}

const SelectionIndicator = ({
    isHovered,
    isDefault,
    onSetDefault,
    onMouseEnter,
    onMouseLeave
}: SelectionIndicatorProps) => {
    const tooltipText = isDefault ? 'Modelo definido como padrão' : 'Tornar esse modelo como padrão'

    return (
        <Tooltip
            title={tooltipText}
            arrow
            placement='right'
            disableInteractive>
            <Box
                className={`select-model-chat__selection-indicator${
                    isDefault || isHovered ? ' select-model-chat__selection-indicator--visible' : ''
                }`}
                onMouseEnter={onMouseEnter}
                onMouseLeave={onMouseLeave}>
                {!isDefault && (
                    <IconButton
                        size='small'
                        onClick={onSetDefault}
                        className={`select-model-chat__pin-button${
                            isDefault ? ' select-model-chat__pin-button--default' : ''
                        }`}>
                        <span className='icon-pin select-model-chat__pin-icon' />
                    </IconButton>
                )}
            </Box>
        </Tooltip>
    )
}

interface SelectAgentProps {
    profile: IUserInfo
    isArchive: boolean | undefined
    selectedModel: string | undefined
    setSelectedAgent: (agent: AgentModel | undefined) => void
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
    onModelChange?: (maxWords: number) => void
    contadorInput?: number
    imageOnInput?: boolean
    imageOnHistory?: boolean
    setIsImageButtonDisabled: (disabled: boolean) => void
    reasoningEnabled?: boolean
    webSearchEnabled?: boolean
    onReasoningToggle?: (enabled: boolean) => void
    onWebSearchToggle?: (enabled: boolean) => void
}

const MODELO_PADRAO_ICON = 'icon-chat-gpt'

export const get_modelo_padrao = (profile: IUserInfo, preferences?: UserPreferences | null): string | undefined => {
    return preferences?.llm_padrao
}

const mapBackendModelToFrontend = (backendModel: any): ModelChat => {
    return {
        name: backendModel.name,
        display_name: backendModel.display_name,
        deployment_name: backendModel.deployment_name,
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

const getModelVendor = (model: ModelChat): string => {
    const icon = model.icon ?? ''
    if (icon.includes('claude')) return 'Anthropic'
    if (icon.includes('gemini')) return 'Google'
    if (icon.includes('deepseek')) return 'DeepSeek'
    if (icon.includes('grok')) return 'xAI'
    return 'OpenAI'
}

const VENDOR_ORDER = ['Anthropic', 'Google', 'OpenAI', 'DeepSeek', 'xAI']

const sortVendors = (vendors: string[]): string[] =>
    [...vendors].sort((a, b) => {
        const ia = VENDOR_ORDER.indexOf(a)
        const ib = VENDOR_ORDER.indexOf(b)
        return (ia === -1 ? VENDOR_ORDER.length : ia) - (ib === -1 ? VENDOR_ORDER.length : ib)
    })

const useForceResetToDefault = (
    queryClient: QueryClient,
    setModeloSelecionado: React.Dispatch<React.SetStateAction<string>>,
    setIconeModeloSelecionado: React.Dispatch<React.SetStateAction<any>>,
    props: SelectAgentProps,
    profile: IUserInfo,
    preferences: UserPreferences | null
) => {
    const forceReset = useCallback(() => {
        const cached = queryClient.getQueryData<ModelChat[]>(['modelChats'])

        if (!cached || cached.length === 0) {
            setTimeout(forceReset, 100)
            return
        }

        const padrao = preferences?.llm_padrao
        if (!padrao) return

        const updatedModels = cached.map(model => ({
            ...model,
            selected: model.display_name === padrao
        }))

        queryClient.setQueryData(['modelChats'], updatedModels)

        const modeloPadraoObj = updatedModels.find(m => m.display_name === padrao)
        if (modeloPadraoObj) {
            setModeloSelecionado(padrao)
            setIconeModeloSelecionado(modeloPadraoObj.icon ?? MODELO_PADRAO_ICON)
            if (props.setIsImageButtonDisabled) {
                props.setIsImageButtonDisabled(!modeloPadraoObj.inputs?.image)
            }
            if (props.onModelChange) {
                props.onModelChange(modeloPadraoObj.max_words)
            }
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [queryClient, profile, preferences, setModeloSelecionado, setIconeModeloSelecionado, props])

    return forceReset
}

const SelectModelChat: React.FC<SelectAgentProps> = props => {
    const { profile, isArchive, selectedModel, setSelectedAgent, setIsModelLocked, onModelChange } = props
    const { onReasoningToggle, onWebSearchToggle } = props
    const { preferences, updatePreferences } = usePreferences()
    const { handleAlert } = useAlert()
    const theme = useTheme()
    const isMobile = useMediaQuery(theme.breakpoints.down('sm'))
    const isTablet = useMediaQuery(theme.breakpoints.between('sm', 'md'))
    const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null)
    const [modeloSelecionado, setModeloSelecionado] = React.useState<string>(preferences?.llm_padrao ?? '')
    const [iconeModeloSelecionado, setIconeModeloSelecionado] = React.useState<any>(MODELO_PADRAO_ICON)
    const userManuallySelected = useRef<boolean>(false)

    const [betaMenuAnchorEl, setBetaMenuAnchorEl] = React.useState<null | HTMLElement>(null)
    const [legacyMenuAnchorEl, setLegacyMenuAnchorEl] = React.useState<null | HTMLElement>(null)

    const open = Boolean(anchorEl)
    const betaMenuOpen = Boolean(betaMenuAnchorEl)
    const legacyMenuOpen = Boolean(legacyMenuAnchorEl)

    const queryClient = useQueryClient()

    const [hoveredModel, setHoveredModel] = React.useState<string | null>(null)
    const [hoveringButton, setHoveringButton] = React.useState<string | null>(null)
    const [reasoningEnabledInternal, setReasoningEnabledInternal] = React.useState<boolean>(true)
    const [webSearchEnabledInternal, setWebSearchEnabledInternal] = React.useState<boolean>(false)

    useEffect(() => {
        if (!preferences?.llm_padrao) return
        if (selectedModel) return
        if (userManuallySelected.current) return

        const cachedData = queryClient.getQueryData<ModelChat[]>(['modelChats'])
        if (!cachedData || cachedData.length === 0) return

        const modelToSelect = cachedData.find(m => m.display_name === preferences.llm_padrao)
        if (modelToSelect && modeloSelecionado !== preferences.llm_padrao) {
            const updatedModels = cachedData.map(m => ({
                ...m,
                selected: m.display_name === preferences.llm_padrao
            }))
            queryClient.setQueryData(['modelChats'], updatedModels)

            setModeloSelecionado(modelToSelect.display_name)
            setIconeModeloSelecionado(modelToSelect.icon ?? MODELO_PADRAO_ICON)

            if (props.setIsImageButtonDisabled) {
                props.setIsImageButtonDisabled(!modelToSelect.inputs?.image)
            }
            if (props.onModelChange) {
                props.onModelChange(modelToSelect.max_words)
            }
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [preferences?.llm_padrao, selectedModel, queryClient])

    const transformData = useCallback(
        (data: any) => {
            if (!data?.modelos) return []

            const currentSelection = userManuallySelected.current ? modeloSelecionado : null
            const padrao = preferences?.llm_padrao

            return data.modelos
                .map((model: any) => {
                    if (!model?.display_name) return null
                    const frontendModel = mapBackendModelToFrontend(model)

                    if (selectedModel) {
                        frontendModel.selected =
                            frontendModel.display_name.toLowerCase() === selectedModel.toLowerCase()
                    } else if (currentSelection) {
                        frontendModel.selected =
                            frontendModel.display_name.toLowerCase() === currentSelection.toLowerCase()
                    } else if (padrao) {
                        frontendModel.selected = frontendModel.display_name.toLowerCase() === padrao.toLowerCase()
                    } else {
                        frontendModel.selected = false
                    }

                    return frontendModel as ModelChat
                })
                .filter((model): model is ModelChat => model !== null)
        },
        [selectedModel, preferences, modeloSelecionado]
    )

    useQuery<ModelChat[], unknown, ModelChat[]>(['modelChats'], listAllModels, {
        onSuccess: data => {
            const transformedData = transformData(data)
            queryClient.setQueryData(['modelChats'], transformedData)

            const selected = transformedData.find((model: ModelChat) => model.selected)

            if (selected) {
                setModeloSelecionado(selected.display_name)
                setIconeModeloSelecionado(selected.icon ?? MODELO_PADRAO_ICON)
            } else if (!userManuallySelected.current && preferences?.llm_padrao) {
                setModeloSelecionado(preferences.llm_padrao)
            }
        },
        staleTime: Infinity,
        cacheTime: Infinity,
        refetchOnWindowFocus: false
    })

    useEffect(() => {
        const cachedData = queryClient.getQueryData<ModelChat[]>(['modelChats'])
        if (!cachedData || cachedData.length === 0) return

        if (!selectedModel) return

        let selected: string | null = null
        let selectedIcon = iconeModeloSelecionado

        const updatedModels = cachedData.map(model => {
            const isSelected =
                model.display_name?.toLowerCase() === selectedModel.toLowerCase() ||
                model.name?.toLowerCase() === selectedModel.toLowerCase()

            model.selected = isSelected

            if (isSelected) {
                selected = model.display_name
                selectedIcon = model.icon ?? MODELO_PADRAO_ICON
                if (onModelChange) {
                    onModelChange(model.max_words)
                }
            }
            return model
        })

        queryClient.setQueryData(['modelChats'], updatedModels)

        if (selected) {
            setModeloSelecionado(selected)
            setIconeModeloSelecionado(selectedIcon)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [selectedModel, queryClient, onModelChange, profile, preferences])

    const forceReset = useForceResetToDefault(
        queryClient,
        setModeloSelecionado,
        setIconeModeloSelecionado,
        props,
        profile,
        preferences
    )

    useEffect(() => {
        const resetToDefault = () => {
            userManuallySelected.current = false
            forceReset()
            onReasoningToggle?.(true)
            onWebSearchToggle?.(false)
        }
        window.addEventListener('resetModel', resetToDefault)
        return () => {
            window.removeEventListener('resetModel', resetToDefault)
        }
    }, [forceReset])

    useEffect(() => {
        if (!open) return

        if (preferences) {
            const llm_padrao = preferences.llm_padrao
            setSnapshotValues({
                llm_padrao
            })
        } else if (!profile?.perfilDev) {
            setSnapshotValues({
                llm_padrao: modeloSelecionado
            })
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [open, preferences, profile?.perfilDev])

    const handleClick = (event: React.MouseEvent<HTMLElement>) => {
        const isComponentDisabled = isArchive || listModelChats?.length === 0
        if (isComponentDisabled) return
        setAnchorEl(event.currentTarget)
    }

    const handleLegacyClick = (event: React.MouseEvent<HTMLElement>) => setLegacyMenuAnchorEl(event.currentTarget)

    const handleClose = () => {
        setAnchorEl(null)
        setBetaMenuAnchorEl(null)
        setLegacyMenuAnchorEl(null)
    }

    const handleBetaClose = () => setBetaMenuAnchorEl(null)
    const handleLegacyClose = () => setLegacyMenuAnchorEl(null)

    const handleSelect = (model: ModelChat) => {
        userManuallySelected.current = true
        const cachedData = queryClient.getQueryData<ModelChat[]>(['modelChats'])
        const maxWords = model.max_words

        const newModels = cachedData?.map(m => ({
            ...m,
            selected: m.display_name === model.display_name
        }))

        queryClient.setQueryData(['modelChats'], newModels)
        setModeloSelecionado(model.display_name ?? '')
        setIconeModeloSelecionado(model.icon ?? MODELO_PADRAO_ICON)

        if (props.setIsImageButtonDisabled) {
            props.setIsImageButtonDisabled(!model.inputs?.image)
        }

        if (props.onModelChange) {
            props.onModelChange(maxWords)
        }

        if (model.display_name.startsWith('o1-mini') || model.display_name.startsWith('o3-mini')) {
            const agentDefault = getBasesConhecimentosByValue(queryClient, 'CONHECIMENTOGERAL')
            setSelectedAgent(agentDefault)
            setIsModelLocked(true)
            atualizaBasesConhecimentosSelecionadoNoCache(queryClient, agentDefault)
        } else if (
            !profile.perfilDevOrPreview &&
            (model.display_name.startsWith('o1') ||
                model.display_name.startsWith('DeepSeek') ||
                model.display_name.startsWith('Gemini 2.0 Pro') ||
                model.display_name.startsWith('Gemini 2.5 Pro'))
        ) {
            const agSel = getBasesConhecimentosSelecionadoDoCache(queryClient)
            if (agSel?.valueAgente === null) {
                const agentDefault = getBasesConhecimentosByValue(queryClient, 'CONHECIMENTOGERAL')
                atualizaBasesConhecimentosSelecionadoNoCache(queryClient, agentDefault)
                atualizaBasesConhecimentosDesabilitadoNoCache(queryClient, agSel, true)
                setSelectedAgent(agentDefault)
            } else {
                setSelectedAgent(agSel)
            }
            setIsModelLocked(false)
        } else {
            const agSel = getBasesConhecimentosSelecionadoDoCache(queryClient)
            const defaultAgent = getBasesConhecimentosByValue(queryClient, null)
            atualizaBasesConhecimentosDesabilitadoNoCache(queryClient, defaultAgent, false)
            setIsModelLocked(false)
            setSelectedAgent(agSel)
        }
    }

    let listModelChats = queryClient.getQueryData<ModelChat[]>(['modelChats'])

    const firstModelChat = listModelChats?.[0]
    if (
        firstModelChat &&
        (!('is_legacy' in firstModelChat) || listModelChats?.some((m: any) => m.legado && !m.is_legacy))
    ) {
        listModelChats = transformData({ modelos: listModelChats }) as ModelChat[]
    }

    const isComponentDisabled = isArchive || listModelChats?.length === 0

    const currentModels = Array.isArray(listModelChats) ? listModelChats : []

    const selectedModelObj =
        currentModels.find(m => m.display_name === modeloSelecionado) || currentModels.find(m => m.selected)

    const reasoningSupported = Boolean(selectedModelObj?.reasoning_support)
    const webSearchSupported = Boolean(selectedModelObj?.web_search_support)

    const reasoningEnabled = reasoningSupported && (props.reasoningEnabled ?? reasoningEnabledInternal)
    const webSearchEnabled = webSearchSupported && (props.webSearchEnabled ?? webSearchEnabledInternal)

    const handleReasoningToggle = (_event: React.ChangeEvent<HTMLInputElement>, checked: boolean) => {
        if (onReasoningToggle) {
            onReasoningToggle(checked)
            return
        }
        setReasoningEnabledInternal(checked)
    }

    const handleWebSearchToggle = (_event: React.ChangeEvent<HTMLInputElement>, checked: boolean) => {
        if (onWebSearchToggle) {
            onWebSearchToggle(checked)
            return
        }
        setWebSearchEnabledInternal(checked)
    }

    const isModelDisabled = (model: ModelChat) => {
        const contadorInput = props.contadorInput ?? 0
        const isClaude = model.display_name?.includes('Claude')
        const isVeryHighCapacity =
            model.display_name?.includes('Gemini 2.5 Pro') || model.display_name?.includes('GPT 4.1')
        if (contadorInput >= 680000) return true
        if (contadorInput >= 95000) return !isVeryHighCapacity
        if (contadorInput >= 60000) return !(isClaude || isVeryHighCapacity)
        return false
    }
    const [snapshotValues, setSnapshotValues] = useState<{
        llm_padrao: string
    }>({
        llm_padrao: preferences?.llm_padrao ?? ''
    })

    const handleSetDefault = useCallback(
        async (model: ModelChat, e: React.MouseEvent) => {
            e.stopPropagation()
            setSnapshotValues({ llm_padrao: model.display_name })
            try {
                await updatePreferences({ llm_padrao: model.display_name })
                handleAlert(
                    'success',
                    formatMessage('msg.modeloPadraoSelecionado', { modelo: model.display_name }),
                    1500
                )
            } catch (error) {
                console.error('Erro ao salvar modelo padrão:', error)
            }
        },
        [updatePreferences, handleAlert]
    )

    const isLegacy = (m: any): boolean => Boolean(m.is_legacy ?? m.legado)

    const groupModelsWithDefaultPinned = (models: ModelChat[], defaultModelName: string) => {
        const safeModels = Array.isArray(models) ? models : []

        const defaultModelCandidate = safeModels.find(m => m.display_name === defaultModelName)

        const defaultModel =
            defaultModelCandidate && !isLegacy(defaultModelCandidate) ? defaultModelCandidate : undefined

        const pinnedName = defaultModel?.display_name

        const legacyModels = safeModels.filter(m => isLegacy(m) && m.display_name !== pinnedName)

        const betaModels = safeModels.filter(m => m.is_beta && !isLegacy(m) && m.display_name !== pinnedName)

        const mainModels = safeModels.filter(m => !m.is_beta && !isLegacy(m) && m.display_name !== pinnedName)

        return {
            defaultModel,
            mainModels,
            betaModels,
            legacyModels
        }
    }

    const defaultModelName = snapshotValues.llm_padrao ?? preferences?.llm_padrao ?? ''

    const safeListModelChats = Array.isArray(listModelChats) ? listModelChats : []

    const { defaultModel, mainModels, betaModels, legacyModels } = groupModelsWithDefaultPinned(
        safeListModelChats,
        defaultModelName
    )

    const sortModelsPinned = (list: ModelChat[]) => {
        const defaultModel = snapshotValues.llm_padrao ?? preferences?.llm_padrao ?? ''
        const selected = modeloSelecionado
        const listArr = Array.isArray(list) ? list : []

        const ordered = listArr

        const pinned: ModelChat[] = []
        const seen = new Set<string>()

        const pushIfExists = (name: string | null | undefined) => {
            if (!name) return
            const m = ordered.find(x => x.display_name === name)
            if (!m) return
            if (seen.has(m.display_name)) return
            pinned.push(m)
            seen.add(m.display_name)
        }

        pushIfExists(defaultModel)
        if (selected && selected !== defaultModel) pushIfExists(selected)

        const rest = ordered.filter(m => !seen.has(m.display_name))
        return [...pinned, ...rest]
    }

    const hasBetaVersions = betaModels.length > 0
    const hasLegacyVersions = legacyModels.length > 0

    const getMaxHeight = () => {
        if (isMobile) return '50vh'
        if (isTablet) return '60vh'
        return '50vh'
    }

    const renderModelItem = (model: ModelChat, listItemClassName = 'select-model-chat__list-item') => (
        <ListItem
            disablePadding
            key={model.display_name}
            data-testid={`label-button-${model.display_name}`}>
            <Tooltip
                title={hoveringButton === model.display_name ? '' : model.description}
                arrow
                placement='right'>
                <ListItemButton
                    className={listItemClassName}
                    selected={model.selected}
                    disabled={props.imageOnInput || props.imageOnHistory ? !model.inputs.image : isModelDisabled(model)}
                    onClick={() => handleSelect(model)}
                    onMouseEnter={() => setHoveredModel(model.display_name)}
                    onMouseLeave={() => setHoveredModel(null)}>
                    <ListItemIcon className='select-model-chat__list-item-icone'>
                        <span className={model.icon} />
                    </ListItemIcon>
                    <Box className='select-model-chat__list-item-content'>
                        <Box className='select-model-chat__list-box-descricao'>
                            <Box className='select-model-chat__list-box-beta'>
                                <ListItemText
                                    className='select-model-chat__list-item-nome'
                                    primary={model.display_name}
                                />
                            </Box>
                        </Box>
                        <SelectionIndicator
                            isHovered={hoveredModel === model.display_name}
                            isDefault={snapshotValues.llm_padrao === model.display_name}
                            onSetDefault={e => handleSetDefault(model, e)}
                            onMouseEnter={() => setHoveringButton(model.display_name)}
                            onMouseLeave={() => setHoveringButton(null)}
                        />
                        {model.reasoning_support && (
                            <Tooltip
                                title='Raciocínio'
                                arrow
                                placement='top'
                                disableInteractive>
                                <span className='icon-reasoning' />
                            </Tooltip>
                        )}
                        {model.web_search_support && (
                            <Tooltip
                                title='Acessa internet'
                                arrow
                                placement='top'
                                disableInteractive>
                                <span className='icon-globe ' />
                            </Tooltip>
                        )}
                    </Box>
                </ListItemButton>
            </Tooltip>
        </ListItem>
    )

    const renderGroupedModels = (models: ModelChat[], listItemClassName = 'select-model-chat__list-item') => {
        const seen = new Map<string, ModelChat[]>()
        models.forEach(model => {
            const vendor = getModelVendor(model)
            if (!seen.has(vendor)) seen.set(vendor, [])
            seen.get(vendor)!.push(model)
        })
        const sortedVendors = sortVendors([...seen.keys()])
        const groups = sortedVendors.map(vendor => ({ vendor, items: seen.get(vendor)! }))
        return groups.map(({ vendor, items }, idx) => (
            <React.Fragment key={vendor}>
                <ListSubheader
                    className='select-model-chat__vendor-label'
                    disableSticky>
                    {vendor}
                </ListSubheader>
                {items.map(model => renderModelItem(model, listItemClassName))}
                {idx < groups.length - 1 && <Divider variant='middle' />}
            </React.Fragment>
        ))
    }

    const renderUnifiedGroupedModels = (
        main: ModelChat[],
        beta: ModelChat[],
        listItemClassName = 'select-model-chat__list-item'
    ) => {
        const vendorOrder: string[] = []
        const addVendor = (vendor: string) => {
            if (!vendorOrder.includes(vendor)) vendorOrder.push(vendor)
        }

        const mainByVendor = new Map<string, ModelChat[]>()
        main.forEach(m => {
            const v = getModelVendor(m)
            addVendor(v)
            if (!mainByVendor.has(v)) mainByVendor.set(v, [])
            mainByVendor.get(v)!.push(m)
        })

        const betaByVendor = new Map<string, ModelChat[]>()
        beta.forEach(m => {
            const v = getModelVendor(m)
            addVendor(v)
            if (!betaByVendor.has(v)) betaByVendor.set(v, [])
            betaByVendor.get(v)!.push(m)
        })

        const vendorsWithItems = sortVendors(vendorOrder).filter(
            v => (mainByVendor.get(v)?.length ?? 0) + (betaByVendor.get(v)?.length ?? 0) > 0
        )

        return vendorsWithItems.map((vendor, idx) => {
            const items = [...(mainByVendor.get(vendor) ?? []), ...(betaByVendor.get(vendor) ?? [])]
            return (
                <React.Fragment key={vendor}>
                    <ListSubheader
                        className='select-model-chat__vendor-label'
                        disableSticky>
                        {vendor}
                    </ListSubheader>
                    {items.map(model => renderModelItem(model, listItemClassName))}
                    {idx < vendorsWithItems.length - 1 && <Divider variant='middle' />}
                </React.Fragment>
            )
        })
    }

    return (
        <Box>
            <Box className='select-model-chat'>
                <Box className='select-model-chat__model-box'>
                    <ButtonUnio
                        size='small'
                        id='fade-button'
                        className={`select-model-chat__button-model${
                            isComponentDisabled ? ' select-model-chat__button-model--disabled' : ''
                        }`}
                        data-testid={'button-menu-model'}
                        aria-controls={open ? 'fade-menu' : undefined}
                        aria-haspopup='true'
                        aria-expanded={open ? 'true' : undefined}
                        onClick={handleClick}
                        disabled={isComponentDisabled}
                        endIcon={<span className='icon-chevron-down' />}
                        startIcon={<span className={iconeModeloSelecionado} />}>
                        <span className='select-model-chat__label'>{modeloSelecionado}</span>
                    </ButtonUnio>
                </Box>
            </Box>
            <Box id='select-model-chat__menu'>
                <Menu
                    id='fade-menu'
                    anchorEl={anchorEl}
                    open={open}
                    onClose={handleClose}
                    TransitionComponent={Fade}
                    anchorOrigin={{
                        vertical: 'bottom',
                        horizontal: 'left'
                    }}
                    transformOrigin={{
                        vertical: 'top',
                        horizontal: 'left'
                    }}
                    slotProps={{
                        paper: {
                            className: 'select-model-chat__menu-paper',
                            style: {
                                maxHeight: getMaxHeight()
                            }
                        }
                    }}>
                    <Typography
                        variant='subtitle2'
                        className='select-model-chat__menu-title-principal'>
                        Modelos de IA
                    </Typography>
                    <Divider variant='middle' />
                    <Box className='select-model-chat__submenu-list'>
                        <nav aria-label='modelos principais'>
                            <List className='select-model-chat__list'>
                                {defaultModel && (
                                    <React.Fragment>
                                        <ListSubheader
                                            className='select-model-chat__vendor-label select-model-chat__vendor-label--default'
                                            disableSticky>
                                            Padrão
                                        </ListSubheader>
                                        {renderModelItem(
                                            defaultModel,
                                            'select-model-chat__list-item select-model-chat__list-item-button'
                                        )}
                                        {(mainModels.length > 0 || hasBetaVersions) && <Divider variant='middle' />}
                                    </React.Fragment>
                                )}

                                {renderUnifiedGroupedModels(
                                    mainModels,
                                    betaModels,
                                    'select-model-chat__list-item select-model-chat__list-item-button'
                                )}
                            </List>
                        </nav>
                        <Divider variant='middle' />
                        {hasLegacyVersions && (
                            <Box
                                className='select-model-chat__submenu-row'
                                onClick={handleLegacyClick}>
                                <Typography variant='body2'>Modelos Legados</Typography>
                                <Box className='select-model-chat__submenu-row-actions'>
                                    <Tooltip
                                        title={'Modelos mais antigos, mantidos por compatibilidade.'}
                                        arrow
                                        placement='right'>
                                        <span className='icon-info' />
                                    </Tooltip>
                                    <span className='icon-chevron-right' />
                                </Box>
                            </Box>
                        )}
                    </Box>
                    <Divider variant='middle' />
                    <Box className='select-model-chat__switches'>
                        <Box className='select-model-chat__switches-header'>
                            <Typography
                                variant='subtitle2'
                                className='select-model-chat__menu-title'>
                                Configurações do chat
                            </Typography>
                            <Typography className='select-model-chat__menu-subtitle'>
                                Disponível em modelos específicos. Essas configurações podem afetar o tempo de resposta.
                            </Typography>
                        </Box>
                        <FormControlLabel
                            className='select-model-chat__switch-control'
                            labelPlacement='start'
                            control={
                                <ToggleUnio
                                    size='small'
                                    checked={reasoningEnabled}
                                    onChange={handleReasoningToggle}
                                    disabled={!reasoningSupported}
                                />
                            }
                            label={
                                <Box className='select-model-chat__switch-label'>
                                    <span className='select-model-chat__switch-icon'>
                                        <span className='icon-reasoning' />
                                    </span>
                                    <Box className='select-model-chat__switch-text'>
                                        <Typography className='select-model-chat__switch-title'>Raciocínio</Typography>
                                        <Typography className='select-model-chat__switch-subtitle'>
                                            Permite mais capacidade de pensamento
                                        </Typography>
                                    </Box>
                                </Box>
                            }
                        />
                        <Divider variant='middle' />
                        <FormControlLabel
                            className='select-model-chat__switch-control'
                            labelPlacement='start'
                            control={
                                <ToggleUnio
                                    size='small'
                                    checked={webSearchEnabled}
                                    onChange={handleWebSearchToggle}
                                    disabled={!webSearchSupported}
                                />
                            }
                            label={
                                <Box className='select-model-chat__switch-label'>
                                    <span className='select-model-chat__switch-icon icon-globe' />
                                    <Box className='select-model-chat__switch-text'>
                                        <Typography className='select-model-chat__switch-title'>
                                            Busca na web
                                        </Typography>
                                        <Typography className='select-model-chat__switch-subtitle'>
                                            Permite consultar conteúdos na internet
                                        </Typography>
                                    </Box>
                                </Box>
                            }
                        />
                    </Box>
                </Menu>
                {/* Menu Beta Separado */}
                <Menu
                    id='beta-menu'
                    anchorEl={betaMenuAnchorEl}
                    open={betaMenuOpen}
                    onClose={handleBetaClose}
                    anchorOrigin={{
                        vertical: 'top',
                        horizontal: 'right'
                    }}
                    transformOrigin={{
                        vertical: 'top',
                        horizontal: 'left'
                    }}>
                    <nav aria-label='modelos beta'>
                        <List className='select-model-chat__list'>
                            {renderGroupedModels(sortModelsPinned(betaModels))}
                        </List>
                    </nav>
                </Menu>

                <Menu
                    id='legacy-menu'
                    anchorEl={legacyMenuAnchorEl}
                    open={legacyMenuOpen}
                    onClose={handleLegacyClose}
                    anchorOrigin={{
                        vertical: 'top',
                        horizontal: 'right'
                    }}
                    transformOrigin={{
                        vertical: 'top',
                        horizontal: 'left'
                    }}>
                    <nav aria-label='modelos legados'>
                        <List className='select-model-chat__list'>
                            {renderGroupedModels(sortModelsPinned(legacyModels))}
                        </List>
                    </nav>
                </Menu>
            </Box>
        </Box>
    )
}

export default SelectModelChat
