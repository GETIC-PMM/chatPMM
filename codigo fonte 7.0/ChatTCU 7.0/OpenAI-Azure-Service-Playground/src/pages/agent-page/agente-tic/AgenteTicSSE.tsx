import {
    Accordion,
    AccordionDetails,
    AccordionSummary,
    Box,
    Button,
    Dialog,
    DialogActions,
    DialogContent,
    DialogTitle,
    Divider,
    FormControl,
    IconButton,
    InputLabel,
    MenuItem,
    Paper,
    Select,
    TextField,
    Toolbar,
    Typography
} from '@mui/material'
import React, { useEffect, useState } from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { MaskedInput, MaskType } from 'src/components/masked-input'
import If from 'src/components/operator/if'
import { useAlert } from 'src/context/AlertContext'
import { listAllModels } from 'src/infrastructure/api'
import { EChunkResponseType } from 'src/shared/enums/AgentPageEnums'
import { IChunkResponse } from 'src/shared/interfaces/AgentPageInterfaces'
import { ModelChat } from 'src/shared/interfaces/ModelChat'

import { PDFDownloadLink } from '@react-pdf/renderer'
import { useQuery } from '@tanstack/react-query'
import CloseIcon from '@mui/icons-material/Close'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'
import PrintIcon from '@mui/icons-material/Print'
import SettingsIcon from '@mui/icons-material/Settings'

import getAccesToken from '../../../infrastructure/api/access_token'
import { useUserInfo } from '../../../hooks/useUserInfo'
import { AgenteTicPdf } from './AgenteTicPdf'

import './AgenteTic.scss'

interface Peca {
    numero: string
    mensagens: string[]
    status: 'processing' | 'done'
}

interface AnaliseItem {
    regra: string
    explicacao: string
    atendida: boolean
}

interface AnaliseResult {
    num_processo?: string
    modelo?: string
    analise?: AnaliseItem[]
}

const AgenteTicSSE: React.FC = () => {
    const [processo, setProcesso] = useState<string>('')
    const [modelo, setModelo] = useState<string>('GPT-4o')
    const [isLoading, setIsLoading] = useState<boolean>(false)
    const [pecas, setPecas] = useState<Map<string, Peca>>(new Map())
    const [analiseResult, setAnaliseResult] = useState<AnaliseResult | null>(null)
    const [models, setModels] = useState<ModelChat[]>([])
    const [maxConcurrentPecas, setMaxConcurrentPecas] = useState<number>(2)
    const [maxConcurrentPdfs, setMaxConcurrentPdfs] = useState<number>(2)
    const [openSettingsModal, setOpenSettingsModal] = useState<boolean>(false)
    const [tempMaxPecas, setTempMaxPecas] = useState<number>(2)
    const [tempMaxPdfs, setTempMaxPdfs] = useState<number>(2)
    const { handleAlert } = useAlert()
    const profile = useUserInfo()

    // Fetch models from API
    const { isLoading: isLoadingModels } = useQuery(['modelChats'], listAllModels, {
        onSuccess: data => {
            if (data?.modelos) {
                setModels(data.modelos)
            }
        },
        staleTime: Infinity,
        cacheTime: Infinity,
        refetchOnWindowFocus: false
    })

    // Extract número da peça from message
    const extractPecaNumero = (content: string): string | null => {
        const match = content.match(/(\d{8})/)
        return match ? match[1] : null
    }

    // Process SSE message
    const handleSSEMessage = (data: IChunkResponse) => {
        if (data.type_msg === EChunkResponseType.CHAT_CONTENT) {
            handleAlert('info', data.content)

            // Extract número da peça if present, otherwise use node_name as key
            const pecaNumero = extractPecaNumero(data.content)
            const chavePanel = pecaNumero || data.node_name

            setPecas(prevPecas => {
                const newPecas = new Map(prevPecas)
                const peca = newPecas.get(chavePanel) ?? {
                    numero: chavePanel,
                    mensagens: [],
                    status: 'processing' as const
                }
                // Evitar duplicação de mensagens
                if (!peca.mensagens.includes(data.content)) {
                    peca.mensagens.push(data.content)
                }
                if (data.status_node === 'DONE' || data.content.includes('Finalizado')) {
                    peca.status = 'done'
                }
                newPecas.set(chavePanel, peca)
                return newPecas
            })
        } else if (
            data.type_msg === EChunkResponseType.METADATA &&
            data.node_name === 'AnalisePrestacaoContasTIC' &&
            data.status_node === 'DONE'
        ) {
            try {
                const content = JSON.parse(data.content)
                setAnaliseResult({
                    num_processo: content.num_processo,
                    modelo: content.modelo,
                    analise: content.analise
                })
                handleAlert('success', 'Análise concluída com sucesso!')
            } catch (error) {
                console.error('Error parsing metadata:', error)
                handleAlert('error', 'Erro ao processar a resposta da análise.')
            }
        }
    }

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()

        if (!processo.trim()) {
            handleAlert('warning', 'Por favor, informe o número do processo.')
            return
        }

        setIsLoading(true)
        setPecas(new Map())
        setAnaliseResult(null)

        try {
            const accessToken = await getAccesToken()

            // Make POST request with Accept: * header for SSE streaming
            const backendUrl = process.env.REACT_APP_BACK_ENDPOINT || 'http://localhost:8000'
            const url = `${backendUrl}/api/v2/agent/tic?max_concurrent_pecas=${maxConcurrentPecas}&max_concurrent_pdfs=${maxConcurrentPdfs}`
            const response = await fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Authorization: `Bearer ${accessToken}`,
                    'X-Client-App': 'chat-tcu-playground',
                    Accept: '*'
                },
                body: JSON.stringify({
                    stream: true,
                    parametro_modelo_llm: modelo,
                    prompt_usuario: processo
                })
            })

            if (response.status !== 200 || !response.body) {
                throw new Error(`HTTP error! status: ${response.status}`)
            }

            // Process streaming response using TextDecoderStream (same as chat)
            const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
            let result = await reader.read()

            while (!result.done) {
                const chunk = result.value
                const lines = chunk.split('\n\n')

                // Process each line
                lines.forEach(line => {
                    if (line?.trim()) {
                        try {
                            // Remove 'data: ' prefix if present
                            let jsonStr = line.trim()
                            if (jsonStr.startsWith('data: ')) {
                                jsonStr = jsonStr.substring(6)
                            }

                            const data: IChunkResponse = JSON.parse(jsonStr)
                            handleSSEMessage(data)
                        } catch (error) {
                            console.error('Error parsing SSE message:', error)
                        }
                    }
                })

                result = await reader.read()
            }
        } catch (error) {
            console.error('Erro ao enviar solicitação:', error)
            handleAlert('error', 'Erro ao processar a solicitação. Por favor, tente novamente.')
            setIsLoading(false)
        }
    }

    // When analysis result is available, stop loading
    useEffect(() => {
        if (analiseResult && isLoading) {
            setIsLoading(false)
        }
    }, [analiseResult, isLoading])

    const handleOpenSettingsModal = () => {
        setTempMaxPecas(maxConcurrentPecas)
        setTempMaxPdfs(maxConcurrentPdfs)
        setOpenSettingsModal(true)
    }

    const handleCloseSettingsModal = () => {
        setOpenSettingsModal(false)
    }

    const handleSaveSettings = () => {
        setMaxConcurrentPecas(tempMaxPecas)
        setMaxConcurrentPdfs(tempMaxPdfs)
        setOpenSettingsModal(false)
        handleAlert('success', 'Configurações salvas com sucesso!')
    }

    const renderModelOptions = () => {
        if (isLoadingModels) {
            return <MenuItem value='GPT-4o'>Carregando modelos...</MenuItem>
        }

        if (models.length > 0) {
            return models.map(model => (
                <MenuItem
                    key={model.name}
                    value={model.name}>
                    {model.name}
                </MenuItem>
            ))
        }

        return <MenuItem value='GPT-4o'>GPT-4o</MenuItem>
    }

    return (
        <Box className='agente-tic'>
            <Toolbar />
            <Box className='agente-tic__header'>
                <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', position: 'relative' }}>
                    <Typography className='agente-tic__title'>Agente TIC - SSE (Área de Testes)</Typography>
                    <If test={profile?.perfilDev}>
                        <IconButton
                            onClick={handleOpenSettingsModal}
                            size='small'
                            title='Configurações'
                            sx={{ position: 'absolute', right: 0 }}>
                            <SettingsIcon />
                        </IconButton>
                    </If>
                </Box>
                <Typography className='agente-tic__subtitle'>
                    Preencha os campos abaixo para processar sua solicitação com atualização em tempo real
                </Typography>
                <Divider sx={{ my: 2 }} />
            </Box>

            <Box className='agente-tic__container'>
                {/* Form section */}
                <Paper
                    elevation={3}
                    sx={{ width: '100%', maxWidth: '600px', p: 3, mb: 3 }}>
                    <form
                        className='agente-tic__form'
                        onSubmit={handleSubmit}>
                        <Box sx={{ mb: 3 }}>
                            <Box sx={{ display: 'flex', gap: 2, alignItems: 'flex-end', mb: 3 }}>
                                <Box sx={{ flex: 1 }}>
                                    <MaskedInput
                                        label='Número do Processo'
                                        variant='outlined'
                                        fullWidth
                                        maskType={MaskType.PROCESSO}
                                        value={processo}
                                        onChange={setProcesso}
                                        required
                                        disabled={isLoading}
                                    />
                                </Box>
                                <Button
                                    type='submit'
                                    variant='contained'
                                    color='primary'
                                    disabled={isLoading}
                                    sx={{ height: 56 }}>
                                    {isLoading ? 'Processando...' : 'Enviar'}
                                </Button>
                            </Box>

                            <FormControl
                                fullWidth
                                variant='outlined'
                                required>
                                <InputLabel id='modelo-select-label'>Modelo</InputLabel>
                                <Select
                                    labelId='modelo-select-label'
                                    id='modelo-select'
                                    value={modelo}
                                    onChange={e => setModelo(e.target.value)}
                                    label='Modelo'
                                    disabled={isLoadingModels || isLoading}>
                                    {renderModelOptions()}
                                </Select>
                            </FormControl>
                        </Box>

                        <Box className='agente-tic__actions'>
                            <If test={analiseResult?.analise?.length}>
                                <PDFDownloadLink
                                    document={<AgenteTicPdf data={analiseResult} />}
                                    fileName={`analise-${processo}.pdf`}
                                    style={{ textDecoration: 'none', flex: 1 }}>
                                    {({ loading }) => (
                                        <Button
                                            variant='outlined'
                                            color='primary'
                                            fullWidth
                                            startIcon={<PrintIcon />}
                                            disabled={loading}>
                                            {loading ? 'Gerando PDF...' : 'Imprimir'}
                                        </Button>
                                    )}
                                </PDFDownloadLink>
                            </If>
                        </Box>
                    </form>
                </Paper>

                {/* Loading and Peças section */}
                {isLoading && (
                    <Box sx={{ width: '100%', maxWidth: '800px' }}>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 3 }}>
                            <SimpleLoading />
                            <Typography variant='h6'>Processando solicitação...</Typography>
                        </Box>

                        {/* Peças Accordion */}
                        {pecas.size > 0 && (
                            <Box>
                                <Typography
                                    variant='subtitle1'
                                    sx={{ mb: 2, fontWeight: 'bold' }}>
                                    Peças em processamento:
                                </Typography>
                                {Array.from(pecas.values()).map(peca => {
                                    const isPecaNumber = /^\d{8}$/.test(peca.numero)
                                    return (
                                        <Accordion
                                            key={peca.numero}
                                            defaultExpanded={peca.status === 'done'}
                                            sx={{ mb: 1, boxShadow: 2 }}>
                                            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                                                <Box
                                                    sx={{
                                                        display: 'flex',
                                                        alignItems: 'center',
                                                        gap: 2,
                                                        width: '100%'
                                                    }}>
                                                    {peca.status === 'processing' && isPecaNumber && <SimpleLoading />}
                                                    <Typography variant='body1'>{peca.numero}</Typography>
                                                    {isPecaNumber && (
                                                        <Typography
                                                            variant='caption'
                                                            sx={{
                                                                ml: 'auto',
                                                                color: peca.status === 'done' ? 'green' : 'orange'
                                                            }}>
                                                            {peca.status === 'done' ? 'Concluído' : 'Processando'}
                                                        </Typography>
                                                    )}
                                                </Box>
                                            </AccordionSummary>
                                            <AccordionDetails>
                                                {peca.mensagens.map(msg => (
                                                    <Typography
                                                        key={msg}
                                                        variant='body2'
                                                        sx={{ mb: 1, color: 'text.secondary' }}>
                                                        {msg}
                                                    </Typography>
                                                ))}
                                            </AccordionDetails>
                                        </Accordion>
                                    )
                                })}
                            </Box>
                        )}
                    </Box>
                )}

                {/* Result section */}
                {!isLoading && analiseResult && (
                    <Box className='agente-tic__result'>
                        <Typography
                            variant='h6'
                            sx={{ mb: 2 }}>
                            Resultado da Análise :
                        </Typography>
                        <Paper
                            elevation={3}
                            sx={{ p: 3, width: '100%', maxWidth: '800px' }}>
                            <Box className='agente-tic__result-content'>
                                {analiseResult.num_processo && (
                                    <Typography
                                        variant='subtitle1'
                                        sx={{ mb: 1 }}>
                                        <strong>Processo:</strong> {analiseResult.num_processo}
                                    </Typography>
                                )}

                                {analiseResult.modelo && (
                                    <Typography
                                        variant='subtitle1'
                                        sx={{ mb: 2 }}>
                                        <strong>Modelo utilizado:</strong> {analiseResult.modelo}
                                    </Typography>
                                )}

                                {analiseResult.analise && analiseResult.analise?.length > 0 && (
                                    <Box sx={{ mt: 2 }}>
                                        <Typography
                                            variant='subtitle1'
                                            sx={{ mb: 1 }}>
                                            <strong>Análise:</strong>
                                        </Typography>
                                        <Box className='agente-tic__analise-items'>
                                            {analiseResult.analise.map(item => (
                                                <Paper
                                                    key={item.regra}
                                                    elevation={1}
                                                    sx={{
                                                        p: 2,
                                                        mb: 2,
                                                        borderLeft: `4px solid ${item.atendida ? 'green' : 'red'}`
                                                    }}>
                                                    <Typography
                                                        variant='subtitle2'
                                                        sx={{ fontWeight: 'bold', mb: 1 }}>
                                                        {item.regra}
                                                    </Typography>
                                                    <Typography
                                                        variant='body2'
                                                        sx={{ mb: 1, whiteSpace: 'pre-wrap' }}>
                                                        {item.explicacao}
                                                    </Typography>
                                                    <Typography
                                                        variant='body2'
                                                        sx={{
                                                            color: item.atendida ? 'green' : 'red',
                                                            fontWeight: 'bold'
                                                        }}>
                                                        {item.atendida ? 'Atendida' : 'Não atendida'}
                                                    </Typography>
                                                </Paper>
                                            ))}
                                        </Box>
                                    </Box>
                                )}
                            </Box>
                        </Paper>
                    </Box>
                )}
            </Box>

            {/* Settings Modal */}
            <Dialog
                open={openSettingsModal}
                onClose={handleCloseSettingsModal}
                maxWidth='sm'
                fullWidth>
                <DialogTitle sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    Configurações de Concorrência
                    <IconButton
                        onClick={handleCloseSettingsModal}
                        size='small'>
                        <CloseIcon />
                    </IconButton>
                </DialogTitle>
                <DialogContent sx={{ pt: 2 }}>
                    <TextField
                        label='Máximo de Peças Simultâneas'
                        type='number'
                        fullWidth
                        value={tempMaxPecas}
                        onChange={e => setTempMaxPecas(Math.max(1, parseInt(e.target.value) || 1))}
                        inputProps={{ min: 1 }}
                        sx={{ mb: 2 }}
                    />
                    <TextField
                        label='Máximo de PDFs Simultâneos'
                        type='number'
                        fullWidth
                        value={tempMaxPdfs}
                        onChange={e => setTempMaxPdfs(Math.max(1, parseInt(e.target.value) || 1))}
                        inputProps={{ min: 1 }}
                    />
                </DialogContent>
                <DialogActions sx={{ p: 2 }}>
                    <Button onClick={handleCloseSettingsModal}>Cancelar</Button>
                    <Button
                        onClick={handleSaveSettings}
                        variant='contained'
                        color='primary'>
                        Salvar
                    </Button>
                </DialogActions>
            </Dialog>
        </Box>
    )
}

export default AgenteTicSSE
