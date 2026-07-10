/* @refresh reset */
import {
    Accordion,
    AccordionDetails,
    AccordionSummary,
    AlertColor,
    Box,
    Collapse,
    Divider,
    FormGroup,
    IconButton,
    InputAdornment,
    MenuItem,
    Select,
    Typography
} from '@mui/material'
import { Dispatch, SetStateAction, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import MarkdownLink from 'src/components/chat-box/message/markdown-link/markdown-link'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { ButtonUnio, CheckboxUnio, FormControlUnio, TextFieldUnio } from 'src/design-system'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { sendCommandComponentConfig } from 'src/infrastructure/api'
import { IChat } from 'src/infrastructure/utils/types'
import { LOCALES, messages } from 'src/locales'
import { ETipoDocumentoEquivalente, ETipoDocumentoEquivalenteUtils } from 'src/shared/enums/AgentPageEnums'
import { ICommandRequest, IComponentConfig, IDocumentoVotePartProcess } from 'src/shared/interfaces/AgentPageInterfaces'
import { BusinessException } from 'src/utils/exceptions/BusinessException'

import ExpandMoreIcon from '@mui/icons-material/ExpandMore'

import DialogGeneric from '../../../components/dialog-generic/DialogGeneric'
import { DialogInsertPartContent } from './DialogInsertPartContent'

import './PartsProcess.scss'

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

export const getMaxLimitsDocsParts = (tipoGeracao: string) => {
    if (tipoGeracao === 'EMBARGO_DECLARACAO' || tipoGeracao === 'embargo_declaracao') {
        return {
            EMBARGO_ACORDAO: { MIN: 1, MAX: 1 },
            EMBARGO_VOTO: { MIN: 1, MAX: 1 },
            EMBARGO_RELATORIO: { MIN: 1, MAX: 1 },
            EMBARGO_RECURSO: { MIN: 1, MAX: 1 }
        }
    } else {
        return {
            INSTRUCAO: { MIN: 1, MAX: 1000 },
            PARECER: { MAX: 1000 },
            ALEGACAO: { MAX: 1000 },
            DESPACHO_ADMISSIBILIDADE: { MAX: 1000 },
            DECISAO_CONDENATORIA: { MAX: 1000 },
            OUTRAS_INFORMACOES: { MAX: 1000 }
        }
    }
}

const CustomIcon = ({ open, ...props }: any) => {
    return (
        <span
            {...props}
            className={`${props.className} ${open ? 'icon-chevron-up' : 'icon-chevron-down'}`}
        />
    )
}

// TODO: refator isso no futuro
export const tipoDocumentoEquivalenteInferido = (
    part: IDocumentoVotePartProcess,
    _tipoGeracao: string
): ETipoDocumentoEquivalente | '' => {
    const assuntoLower = (part.assunto ?? '').toLowerCase()
    const tipoDocumentoLower = (part.tipo_documento ?? '').toLowerCase()
    if (_tipoGeracao.toUpperCase() === 'EMBARGO_DECLARACAO') {
        if (assuntoLower?.includes('relatório') || tipoDocumentoLower?.includes('relatório')) {
            return ETipoDocumentoEquivalenteUtils.getKeyByValue(
                ETipoDocumentoEquivalente.EMBARGO_RELATORIO
            ) as ETipoDocumentoEquivalente
        } else if (assuntoLower?.includes('voto') || tipoDocumentoLower?.includes('voto')) {
            return ETipoDocumentoEquivalenteUtils.getKeyByValue(
                ETipoDocumentoEquivalente.EMBARGO_VOTO
            ) as ETipoDocumentoEquivalente
        } else if (assuntoLower?.includes('acórdão') || tipoDocumentoLower?.includes('acórdão')) {
            return ETipoDocumentoEquivalenteUtils.getKeyByValue(
                ETipoDocumentoEquivalente.EMBARGO_ACORDAO
            ) as ETipoDocumentoEquivalente
        } else if (assuntoLower?.includes('recurso') || tipoDocumentoLower?.includes('recurso')) {
            return ETipoDocumentoEquivalenteUtils.getKeyByValue(
                ETipoDocumentoEquivalente.EMBARGO_RECURSO
            ) as ETipoDocumentoEquivalente
        } else {
            return '' as ETipoDocumentoEquivalente
        }
    }

    if (assuntoLower?.includes('instrução') || tipoDocumentoLower?.includes('instrução')) {
        return ETipoDocumentoEquivalenteUtils.getKeyByValue(
            ETipoDocumentoEquivalente.INSTRUCAO
        ) as ETipoDocumentoEquivalente
    } else if (assuntoLower?.includes('parecer') || tipoDocumentoLower?.includes('parecer')) {
        return ETipoDocumentoEquivalenteUtils.getKeyByValue(
            ETipoDocumentoEquivalente.PARECER
        ) as ETipoDocumentoEquivalente
    } else if (assuntoLower?.includes('despacho') || tipoDocumentoLower?.includes('despacho')) {
        return ETipoDocumentoEquivalenteUtils.getKeyByValue(
            ETipoDocumentoEquivalente.DESPACHO_ADMISSIBILIDADE
        ) as ETipoDocumentoEquivalente
    } else {
        return ETipoDocumentoEquivalenteUtils.getKeyByValue(
            ETipoDocumentoEquivalente.ALEGACAO
        ) as ETipoDocumentoEquivalente
    }
}

export interface PartsProcessListProps {
    partsProcess: IDocumentoVotePartProcess[]
    setNewPartsProcess: (_parts: IDocumentoVotePartProcess[]) => void
    gerarVoto: () => Promise<void>
    handleNewProcess: Dispatch<SetStateAction<boolean>>
    handleAlert: (tipo: AlertColor, conteudo: string) => void
    disabled?: boolean
    sendCommandUpsertConfigSelectedParts: (parts: IDocumentoVotePartProcess[]) => Promise<any>
    isToInferirTipoDocumento: boolean
    partsProcessVisible: boolean
    isGenerateVoteButtonEnabled: boolean
    profile: IUserInfo
    tipoGeracao: string
    activeChat: IChat | null
    threadIdCheckpoint: string
    messageIdUnique?: string | number
    numeroProcessoInicial: string | number
    getAgentId: () => string
    handleStopChatProcess: () => Promise<void>
    streamRunning: boolean
}

export default function PartsProcessList({
    partsProcess,
    setNewPartsProcess,
    gerarVoto,
    handleNewProcess,
    handleAlert,
    disabled,
    sendCommandUpsertConfigSelectedParts,
    isToInferirTipoDocumento,
    partsProcessVisible,
    isGenerateVoteButtonEnabled,
    profile,
    tipoGeracao,
    activeChat,
    threadIdCheckpoint,
    messageIdUnique,
    numeroProcessoInicial,
    getAgentId,
    handleStopChatProcess,
    streamRunning
}: PartsProcessListProps) {
    const [autocompletePosition, setAutoCompletePosition] = useState('')
    const [openDialogInsertPart, setOpenDialogInsertPart] = useState(false)
    const [openDialogTempestividadePart, setOpenDialogTempestividadePart] = useState(false)
    const [numberNewPart, setNumberNewPart] = useState('')
    const [mensagemExibicao, setMensagemExibicao] = useState('')
    const [newPartSearched, setNewPartSearched] = useState<IDocumentoVotePartProcess>({} as IDocumentoVotePartProcess)
    const [isLoading, setIsLoading] = useState(false)

    const [respostaTempestividade, setRespostaTempestividade] = useState('')
    const [relatorioTempestividade, setRelatorioTempestividade] = useState('')

    const inputRefAutoComplete = useRef<HTMLInputElement>(null)
    const inputRefNumberNewPart = useRef<HTMLInputElement>(null)

    const getButtonText = () => {
        if (tipoGeracao === 'TCE' || tipoGeracao === 'AC' || tipoGeracao === 'CC') {
            return 'Gerar histórico'
        }
        return 'Gerar minuta'
    }
    useEffect(() => {
        if (isToInferirTipoDocumento) {
            const partsProcessUpdated = partsProcess.map(p => ({
                ...p,
                tipo_documento_equivalente:
                    p.checked || p.selecionado
                        ? tipoDocumentoEquivalenteInferido(p, tipoGeracao)
                        : p.tipo_documento_equivalente
            }))
            setNewPartsProcess(partsProcessUpdated)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [])

    useEffect(() => {
        // se o campo não estiver vazio e estiver visível, mantém o foco
        if (autocompletePosition && inputRefAutoComplete.current) {
            inputRefAutoComplete.current.focus()
        }
    }, [autocompletePosition])

    useEffect(() => {
        if (numberNewPart && inputRefNumberNewPart.current) {
            inputRefNumberNewPart.current.focus()
        }
    }, [numberNewPart])

    const validarSelecaoTipoDocumento = useCallback(
        (key_selected: ETipoDocumentoEquivalente, _partsProcess: IDocumentoVotePartProcess[]) => {
            const maxLimit = getMaxLimitsDocsParts(tipoGeracao ?? activeChat?.id_agente ?? 'voto')[key_selected].MAX

            const partsSelected = _partsProcess.filter(p => p.checked && p.tipo_documento_equivalente === key_selected)
            if (partsSelected?.length >= maxLimit)
                throw new BusinessException(
                    `No máximo ${maxLimit} peças de ${key_selected.toLowerCase()} podem ser selecionadas!`
                )
        },
        [activeChat?.id_agente, tipoGeracao]
    )

    const handleToggleItemPeca = useCallback(
        async (part: IDocumentoVotePartProcess) => {
            try {
                const updatedParts = partsProcess.map(p =>
                    p.codigo === part.codigo
                        ? {
                              ...p,
                              checked: !p.checked,
                              tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | ''
                          }
                        : p
                )
                setAutoCompletePosition('')
                setNewPartsProcess(updatedParts)

                // persiste o estado alterado.
                await sendCommandUpsertConfigSelectedParts(updatedParts)
            } catch (error) {
                handleAlert('error', (error as Error).message)
            }
        },
        [partsProcess, setNewPartsProcess, sendCommandUpsertConfigSelectedParts, handleAlert]
    )

    const handleSelectDocEquivalente = useCallback(
        async (part: IDocumentoVotePartProcess, key_selected: any) => {
            try {
                validarSelecaoTipoDocumento(key_selected, partsProcess)

                const updatedParts = partsProcess.map(p =>
                    p.codigo === part.codigo ? { ...p, tipo_documento_equivalente: key_selected } : p
                )
                setNewPartsProcess(updatedParts)

                // persiste o estado alterado.
                await sendCommandUpsertConfigSelectedParts(updatedParts)
            } catch (error) {
                if (error instanceof BusinessException) {
                    handleAlert('warning', `${getMessage('msg.partsAtencao')}` + error.message)
                } else {
                    console.error('erro: ', error)
                }
            }
        },
        [
            partsProcess,
            validarSelecaoTipoDocumento,
            sendCommandUpsertConfigSelectedParts,
            handleAlert,
            setNewPartsProcess
        ]
    )

    const filteredPartsProcess = useMemo(() => {
        const searchTerm = autocompletePosition.toLowerCase()
        // números
        if (!isNaN(Number(searchTerm)) && Number(searchTerm) > 0) {
            return partsProcess
                .filter(part => part.numero_ordem_peca === Number(autocompletePosition))
                .sort((a, b) => {
                    if (a.checked !== b.checked || a.selecionado !== b.selecionado) {
                        return a.checked ? -1 : 1
                    }
                    return b.numero_ordem_peca - a.numero_ordem_peca
                })
                .sort((c, d) => {
                    if (c.is_searched_part !== d.is_searched_part) {
                        return c.is_searched_part ? 1 : -1
                    }
                    return c.is_searched_part ? 1 : -1
                })
        } else if (isNaN(Number(searchTerm)) && searchTerm.trim() !== '') {
            // caracteres
            return partsProcess
                .filter(part => part.assunto?.toLowerCase().includes(searchTerm))
                .sort((a, b) => {
                    if (a.checked !== b.checked || a.selecionado !== b.selecionado) {
                        return a.checked ? -1 : 1
                    }
                    return b.numero_ordem_peca - a.numero_ordem_peca
                })
                .sort((c, d) => {
                    if (c.is_searched_part !== d.is_searched_part) {
                        return c.is_searched_part ? 1 : -1
                    }
                    return c.is_searched_part ? -1 : 1
                })
        } else {
            return [...partsProcess]
                .sort((a, b) => {
                    if (a.checked !== b.checked || a.selecionado !== b.selecionado) {
                        return a.checked ? -1 : 1
                    }
                    return b.numero_ordem_peca - a.numero_ordem_peca
                })
                .sort((c, d) => {
                    if (c.is_searched_part !== d.is_searched_part) {
                        return c.is_searched_part ? -1 : 1
                    }
                    return 0
                })
        }
    }, [autocompletePosition, partsProcess])

    const listEnabledTypesForSelectByTipoGeracao = () => {
        if (tipoGeracao === 'ACORDAO') {
            return [ETipoDocumentoEquivalente.INSTRUCAO, ETipoDocumentoEquivalente.PARECER]
        } else if (tipoGeracao === 'EMBARGO_DECLARACAO') {
            return [
                ETipoDocumentoEquivalente.EMBARGO_RECURSO,
                ETipoDocumentoEquivalente.EMBARGO_RELATORIO,
                ETipoDocumentoEquivalente.EMBARGO_VOTO,
                ETipoDocumentoEquivalente.EMBARGO_ACORDAO
            ]
        }
        return [
            ETipoDocumentoEquivalente.INSTRUCAO,
            ETipoDocumentoEquivalente.PARECER,
            ETipoDocumentoEquivalente.ALEGACAO,
            ETipoDocumentoEquivalente.DESPACHO_ADMISSIBILIDADE,
            ETipoDocumentoEquivalente.DECISAO_CONDENATORIA,
            ETipoDocumentoEquivalente.OUTRAS_INFORMACOES
        ]
    }

    const bodyBuilderGetPartRequest = (_activeChat, _threadIdCheckpoint, _numero_processo, _numero_ordem_peca) => {
        const componentConfig: IComponentConfig = {
            chat_id: _activeChat.id,
            agent_id: getAgentId(),
            component_name: 'PartsProcessLegacy',
            thread_id: _threadIdCheckpoint,
            content_data: [{ numero_processo: _numero_processo, numero_ordem_peca: _numero_ordem_peca }]
        }

        const commandBody: ICommandRequest = {
            command: 'part_process_get_part_command',
            content_object: componentConfig
        }
        return commandBody
    }

    const bodyBuilderCheckTempestividadeRequest = (
        _activeChat,
        _threadIdCheckpoint,
        _numero_processo: string,
        _codidgo_recurso: string,
        _codigo_acordao: string
    ) => {
        const componentConfig: IComponentConfig = {
            chat_id: _activeChat.id,
            agent_id: getAgentId(),
            component_name: 'PartsProcessLegacy',
            thread_id: _threadIdCheckpoint,
            content_data: [
                { codigo_processo: _numero_processo, codigo_recurso: _codidgo_recurso, codigo_acordao: _codigo_acordao }
            ]
        }

        const commandBody: ICommandRequest = {
            command: 'part_process_check_tempestividade_command',
            content_object: componentConfig
        }
        return commandBody
    }

    /**
     * Método que busca a peça do processo com o número de ordem informado.
     * @param _numero_ordem_peca_str
     * @returns
     */
    function extractNumeroProcessoFromMessages(mensagens: any[], numeroProcessoInicial: any) {
        let numeroProcesso = 0
        mensagens.forEach(message => {
            if (message.papel === 'USER') {
                numeroProcesso = parseInt(message.conteudo.replace(/\D/g, ''))
            }
        })
        if (!numeroProcesso || numeroProcesso === 0) {
            numeroProcesso = parseInt(numeroProcessoInicial.toString().replace(/\D/g, ''))
        }
        return numeroProcesso
    }

    function handleBusinessException(_numero_ordem_peca: number, _numero_processo: number, setMensagemExibicao: any) {
        setMensagemExibicao(`Não foi possivel resgatar a peça: ${_numero_ordem_peca} do processo ${_numero_processo}`)
    }

    function handleGenericException(_numero_ordem_peca: number, _numero_processo: number, handleAlert: any) {
        handleAlert('error', `Erro ao tentar resgatar peça: ${_numero_ordem_peca} do processo ${_numero_processo}`)
    }

    const sendCommandToGetPartProcess = async (_numero_ordem_peca_str: string) => {
        setMensagemExibicao('')
        const _numero_ordem_peca = Number(_numero_ordem_peca_str)
        if (isNaN(_numero_ordem_peca)) {
            handleAlert('error', `${getMessage('msg.partsNumeroPecasInvalido')}`)
            return
        }

        let _numero_processo = 0
        try {
            if (activeChat?.id && threadIdCheckpoint) {
                _numero_processo = extractNumeroProcessoFromMessages(activeChat.mensagens, numeroProcessoInicial)
                const commandBody: ICommandRequest = bodyBuilderGetPartRequest(
                    activeChat,
                    threadIdCheckpoint,
                    _numero_processo,
                    _numero_ordem_peca
                )

                const data = await sendCommandComponentConfig(commandBody)
                if (data && data?.status >= 300) {
                    throw new BusinessException(data.data)
                }

                const peca = data as IDocumentoVotePartProcess
                if (peca) {
                    peca.checked = true
                    setNewPartSearched(peca)
                } else {
                    handleBusinessException(_numero_ordem_peca, _numero_processo, setMensagemExibicao)
                }
                return peca
            } else {
                throw new BusinessException('chatId ou threadIdCheckpoint não estão definidos')
            }
        } catch (error) {
            if (error instanceof BusinessException) {
                handleBusinessException(_numero_ordem_peca, _numero_processo, setMensagemExibicao)
            } else {
                handleGenericException(_numero_ordem_peca, _numero_processo, handleAlert)
            }
        }
    }

    /**
     * Método que testa a tempestividade de um recurso em relação a um acórdão.
     * @param
     * @returns
     */
    const sendCommandToCheckTempestividade = async () => {
        setMensagemExibicao('')
        setIsLoading(true)
        let _numero_processo = 0
        let _codigo_acordao = ''
        let _codigo_recurso = ''
        try {
            if (activeChat?.id && threadIdCheckpoint) {
                activeChat.mensagens.forEach(message => {
                    if (message.papel === 'USER') {
                        _numero_processo = parseInt(message.conteudo.replace(/\D/g, ''))
                    }
                })

                // se não existem em mensagens, é pq é a pré-requisição inicial
                if (!_numero_processo || _numero_processo === 0) {
                    _numero_processo = parseInt(numeroProcessoInicial.toString().replace(/\D/g, ''))
                }

                partsProcess.forEach(part => {
                    const tipo = part.tipo_documento_equivalente
                    if (part.checked || part.selecionado) {
                        if (ETipoDocumentoEquivalente[tipo] === ETipoDocumentoEquivalente.EMBARGO_ACORDAO)
                            _codigo_acordao = String(part.codigo)
                        if (ETipoDocumentoEquivalente[tipo] === ETipoDocumentoEquivalente.EMBARGO_RECURSO)
                            _codigo_recurso = String(part.codigo)
                    }
                })
                if (!_codigo_acordao || !_codigo_recurso) {
                    // handleAlert('warning', `${getMessage('msg.parts.necessario.selecionar.acordao.recurso')}`)
                    handleAlert(
                        'warning',
                        'É necessário selecionar um acórdão e um recurso para verificar a tempestividade.'
                    )
                    return
                }

                const commandBody: ICommandRequest = bodyBuilderCheckTempestividadeRequest(
                    activeChat,
                    threadIdCheckpoint,
                    String(_numero_processo),
                    _codigo_recurso,
                    _codigo_acordao
                )

                const data = await sendCommandComponentConfig(commandBody)
                if (data && data?.status >= 300) {
                    throw new BusinessException(data.data)
                }
                setRespostaTempestividade(data.data.resposta)
                setRelatorioTempestividade(data.data.relatorio)
                setOpenDialogTempestividadePart(true)
                return data
            } else {
                throw new BusinessException('chatId ou threadIdCheckpoint não estão definidos')
            }
        } catch (error) {
            if (error instanceof BusinessException) {
                handleAlert('warning', `${error.message}`)
            } else {
                handleAlert('error', `Erro ao tentar checar a tempestividade do processo ${_numero_processo}`)
            }
        } finally {
            setIsLoading(false)
        }
    }

    const handleConfirmInsertPart = useCallback(async () => {
        try {
            if (newPartSearched) {
                const partExists = partsProcess.some(
                    part => part.numero_ordem_peca === newPartSearched.numero_ordem_peca
                )

                if (partExists) {
                    // se existir só deixa marcado
                    partsProcess.forEach(part => {
                        if (part.numero_ordem_peca === newPartSearched.numero_ordem_peca) {
                            part.checked = true
                            part.is_searched_part = true
                        }
                    })
                    setNewPartsProcess(partsProcess)
                } else {
                    const updatedParts = [
                        ...partsProcess,
                        { ...newPartSearched, checked: true, is_searched_part: true }
                    ]
                    setNewPartsProcess(updatedParts)
                }
                handleAlert('success', `Peça ${newPartSearched.numero_ordem_peca} adicionada na lista com sucesso!`)
            } else {
                handleAlert('warning', `${getMessage('msg.partsNaoPecasSelecionadas')}`)
            }
        } catch (error) {
            handleAlert('error', (error as Error).message)
        } finally {
            setOpenDialogInsertPart(false)
        }
    }, [newPartSearched, partsProcess, setNewPartsProcess, handleAlert])

    const handleOpenDialogInsertPart = () => {
        setOpenDialogInsertPart(true)
        setNumberNewPart('')
        setNewPartSearched({} as IDocumentoVotePartProcess)
        setMensagemExibicao('')
    }
    return (
        <Collapse
            key={`collapse-inner-vote-${messageIdUnique}`}
            in={true}
            className='parts-process'
            style={{ visibility: partsProcessVisible ? 'visible' : 'hidden' }}>
            <DialogGeneric
                key={`dialog-tempestividade-part${messageIdUnique}`}
                open={openDialogTempestividadePart}
                onClose={() => setOpenDialogTempestividadePart(false)}
                titulo='Análise de Tempestividade'
                conteudoAsReactNode={
                    <>
                        <MarkdownLink
                            data-testid='markdown-link-resposta-tempestividade'
                            conteudo={respostaTempestividade}
                            key={'mdlink-1'}
                        />
                        <Accordion>
                            <AccordionSummary expandIcon={<ExpandMoreIcon />}>Relatório:</AccordionSummary>
                            <AccordionDetails>
                                <MarkdownLink
                                    data-testid='markdown-link-relatorio-tempestividade'
                                    conteudo={relatorioTempestividade}
                                    key={'mdlink-2'}
                                />
                            </AccordionDetails>
                        </Accordion>
                    </>
                }
                showCancelButton={false}
                showConfirmButton={false}
                onCancel={() => setOpenDialogTempestividadePart(false)}
                onConfirm={() => setOpenDialogTempestividadePart(false)}
                cancelText='Cancelar'
                confirmText='Confirmar'
                isDisabled={true}
            />
            <DialogGeneric
                key={`dialog-insert-part${messageIdUnique}`}
                open={openDialogInsertPart}
                onClose={() => setOpenDialogInsertPart(false)}
                titulo='Adicionar peça na lista'
                conteudoAsReactNode={
                    <DialogInsertPartContent
                        numberNewPart={numberNewPart}
                        setNumberNewPart={setNumberNewPart}
                        inputRefNumberNewPart={inputRefNumberNewPart}
                        sendCommandToGetPartProcess={sendCommandToGetPartProcess}
                        newPartSearched={newPartSearched}
                        setNewPartSearched={setNewPartSearched}
                        mensagemExibicao={mensagemExibicao}
                    />
                }
                onCancel={() => {
                    setOpenDialogInsertPart(false)
                    setNewPartSearched({} as IDocumentoVotePartProcess)
                }}
                onConfirm={() => handleConfirmInsertPart()}
                cancelText='Cancelar'
                confirmText='Confirmar'
                isDisabled={!newPartSearched?.assunto}
            />
            <Box>
                {!disabled && (
                    <Box className='parts-process__cabecalho'>
                        <TextFieldUnio
                            size='medium'
                            fullWidth
                            id='autocomplete-position'
                            inputRef={inputRefAutoComplete}
                            placeholder='Filtrar peça ou incluir uma já existente'
                            value={autocompletePosition}
                            onChange={e => setAutoCompletePosition(e.target.value)}
                            margin='none'
                            InputProps={{
                                startAdornment: (
                                    <InputAdornment
                                        position='start'
                                        className='icon-search'
                                    />
                                ),
                                endAdornment: (
                                    <>
                                        {autocompletePosition && autocompletePosition.length > 0 && (
                                            <InputAdornment position='end'>
                                                <IconButton
                                                    className=''
                                                    size='small'
                                                    onClick={() => setAutoCompletePosition('')}>
                                                    <span className='icon-x' />
                                                </IconButton>
                                            </InputAdornment>
                                        )}
                                    </>
                                )
                            }}
                        />

                        <Box>
                            <InputAdornment position='start'>
                                <ButtonUnio
                                    size='medium'
                                    disableElevation
                                    variant='contained'
                                    onClick={() => {
                                        handleOpenDialogInsertPart()
                                    }}>
                                    Adicionar peça
                                </ButtonUnio>
                            </InputAdornment>
                        </Box>
                    </Box>
                )}
                <Box className='parts-process__container'>
                    <FormGroup className='parts-process__form'>
                        {filteredPartsProcess.map(part => (
                            <Box
                                className='parts-process__box-form'
                                key={part.codigo}>
                                <CheckboxUnio
                                    id={`checkbox-peca${part.codigo}`}
                                    name={`n-checkbox-peca${part.codigo}`}
                                    checked={!!(part.checked || part.selecionado)}
                                    onChange={() => handleToggleItemPeca(part)}
                                    size='small'
                                    disabled={disabled}
                                />

                                <Box className='parts-process__peca-combo'>
                                    <Box className='parts-process__processo-label'>
                                        <Box>
                                            <a
                                                href={part.link_documento}
                                                target='_blank'
                                                rel='noopener noreferrer'
                                                style={{
                                                    cursor: 'pointer',
                                                    textDecoration: 'none',
                                                    color: 'inherit'
                                                }}>
                                                <Typography className='parts-process__peca'>
                                                    {`${part.numero_ordem_peca} - ${
                                                        part.assunto?.length > 80
                                                            ? `${part.assunto?.substring(0, 80)}...`
                                                            : part.assunto
                                                    }`}
                                                </Typography>
                                            </a>
                                        </Box>
                                        <Box className='parts-process__box-data'>
                                            <span className='parts-process__data'>
                                                {new Date(part.data_hora_juntada).toLocaleString('pt-BR', {
                                                    day: '2-digit',
                                                    month: '2-digit',
                                                    year: '2-digit'
                                                }) +
                                                    ' - ' +
                                                    part.tipo_documento?.substring(0, 45) || ''}
                                            </span>
                                        </Box>
                                    </Box>
                                    <Box>
                                        <FormControlUnio
                                            size='small'
                                            variant='outlined'>
                                            <Select
                                                style={{ fontSize: '12px,' }}
                                                value={part.tipo_documento_equivalente ?? ''}
                                                onChange={e => handleSelectDocEquivalente(part, e.target.value)}
                                                displayEmpty
                                                disabled={disabled}
                                                sx={part.checked || part.selecionado ? undefined : { display: 'none' }}
                                                IconComponent={CustomIcon}>
                                                <MenuItem
                                                    value=''
                                                    disabled
                                                    sx={{
                                                        fontSize: '1px',
                                                        fontWeight: 600
                                                    }}>
                                                    <Box sx={{ fontSize: '12px', color: '#A0A0A0' }}>Selecione</Box>
                                                </MenuItem>
                                                {Object.entries(ETipoDocumentoEquivalente).map(([key, value]) => (
                                                    <MenuItem
                                                        sx={{ fontSize: '12px' }}
                                                        key={key}
                                                        value={key}
                                                        style={{
                                                            display: listEnabledTypesForSelectByTipoGeracao().includes(
                                                                value as ETipoDocumentoEquivalente
                                                            )
                                                                ? 'block'
                                                                : 'none'
                                                        }}>
                                                        {value}
                                                    </MenuItem>
                                                ))}
                                            </Select>
                                        </FormControlUnio>
                                    </Box>
                                </Box>
                            </Box>
                        ))}
                        {filteredPartsProcess && filteredPartsProcess.length === 0 && (
                            <Box className='parts-process__nenhuma-peca'>
                                <Box className='parts-process__nenhuma-peca-icon'>
                                    <span className='icon-folder-open' />
                                </Box>
                                <p className='parts-process__nenhuma-peca-title'>Nenhum peça encontrada</p>
                                <Box className='parts-process__nenhuma-peca-subtitle'>
                                    Verifique se o número inserido está correto
                                </Box>
                            </Box>
                        )}
                    </FormGroup>
                </Box>
                <Divider className='parts-process__divider' />
                <Box className='parts-process__botoes'>
                    <ButtonUnio
                        style={getAgentId().toUpperCase() === 'EMBARGO_DECLARACAO' ? {} : { display: 'none' }}
                        variant='outlined'
                        disabled={isLoading || disabled}
                        onClick={() => sendCommandToCheckTempestividade()}>
                        {isLoading && <SimpleLoading />}
                        Analisar tempestividade
                    </ButtonUnio>
                    <ButtonUnio
                        variant='outlined'
                        disabled={disabled}
                        onClick={() => handleNewProcess(false)}>
                        Trocar processo
                    </ButtonUnio>
                    {!streamRunning && (
                        <ButtonUnio
                            disableElevation
                            variant='contained'
                            disabled={disabled || !isGenerateVoteButtonEnabled}
                            onClick={() => gerarVoto()}>
                            {getButtonText()}
                        </ButtonUnio>
                    )}
                    {streamRunning && (
                        <ButtonUnio
                            variant='contained'
                            onClick={() => handleStopChatProcess()}>
                            {'Parar Geração'}
                        </ButtonUnio>
                    )}
                </Box>
            </Box>
        </Collapse>
    )
}
