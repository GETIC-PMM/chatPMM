import React, { useState } from 'react'
import {
    Box,
    Button,
    Divider,
    Paper,
    TextField,
    Toolbar,
    Typography,
    FormControl,
    InputLabel,
    Select,
    MenuItem
} from '@mui/material'
import { createAxiosInstance, listAllModels } from '../../../infrastructure/api'
import { useAlert } from '../../../context/AlertContext'
import { IChunkResponse } from '../../../shared/interfaces/AgentPageInterfaces'
import { EChunkResponseType } from '../../../shared/enums/AgentPageEnums'
import { ModelChat } from '../../../shared/interfaces/ModelChat'
import { useQuery } from '@tanstack/react-query'

import './AgenteTic.scss'
import If from 'src/components/operator/if'
import PrintIcon from '@mui/icons-material/Print'
import { PDFDownloadLink } from '@react-pdf/renderer'
import { AgenteTicPdf } from './AgenteTicPdf'
import { MaskedInput, MaskType } from 'src/components/masked-input'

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

const AgenteTic: React.FC = () => {
    const [processo, setProcesso] = useState<string>('')
    const [modelo, setModelo] = useState<string>('GPT-4o')
    const [isLoading, setIsLoading] = useState<boolean>(false)
    const [analiseResult, setAnaliseResult] = useState<AnaliseResult | null>(null)
    const [models, setModels] = useState<ModelChat[]>([])
    const { handleAlert } = useAlert()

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

    const processResponseData = (data: IChunkResponse[]) => {
        // Process alerts and chat content
        const chatMessages = data.filter(
            item => item.type_msg === EChunkResponseType.MESSAGE || item.type_msg === EChunkResponseType.CHAT_CONTENT
        )
        if (chatMessages.length > 0) {
            chatMessages.forEach(message => {
                const status =
                    message.status_node &&
                    ['success', 'info', 'warning', 'error'].includes(message.status_node.toLowerCase())
                        ? message.status_node.toLowerCase()
                        : 'info'
                handleAlert(status as 'success' | 'info' | 'warning' | 'error', message.content)
            })
        }

        // Extract final analysis result from metadata
        const metadataMessages = data.filter(
            item =>
                item.type_msg === EChunkResponseType.METADATA &&
                item.node_name === 'AnalisePrestacaoContasTIC' &&
                item.status_node === 'DONE'
        )

        if (metadataMessages.length > 0) {
            try {
                const content = JSON.parse(metadataMessages[0].content)
                setAnaliseResult({
                    num_processo: content.num_processo,
                    modelo: content.modelo,
                    analise: content.analise
                })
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
        setAnaliseResult(null)

        try {
            const axiosInstance = await createAxiosInstance()
            const response = await axiosInstance.post('/api/v2/agent/tic', {
                parametro_modelo_llm: modelo,
                prompt_usuario: processo
            })

            handleAlert('success', 'Solicitação enviada com sucesso!')

            // Process the response data
            if (Array.isArray(response.data)) {
                processResponseData(response.data)
            } else {
                console.error('Response data is not an array:', response.data)
                handleAlert('error', 'Formato de resposta inesperado.')
            }
        } catch (error) {
            console.error('Erro ao enviar solicitação:', error)
            handleAlert('error', 'Erro ao processar a solicitação. Por favor, tente novamente.')
        } finally {
            setIsLoading(false)
        }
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
                <Typography className='agente-tic__title'>Agente TIC (Área de Testes)</Typography>
                <Typography className='agente-tic__subtitle'>
                    Preencha os campos abaixo para processar sua solicitação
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
                            <MaskedInput
                                label='Número do Processo'
                                variant='outlined'
                                fullWidth
                                maskType={MaskType.PROCESSO}
                                value={processo}
                                onChange={setProcesso}
                                required
                                sx={{ mb: 3 }}
                            />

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
                                    {/* --- CHAMADA DA FUNÇÃO AUXILIAR --- */}
                                    {renderModelOptions()}
                                </Select>
                            </FormControl>
                        </Box>

                        <Box className='agente-tic__actions'>
                            <Button
                                type='submit'
                                variant='contained'
                                color='primary'
                                fullWidth
                                disabled={isLoading}>
                                {isLoading ? 'Processando...' : 'Enviar'}
                            </Button>

                            <If test={analiseResult?.analise?.length}>
                                <PDFDownloadLink
                                    document={<AgenteTicPdf data={analiseResult} />}
                                    fileName={`analise-${processo}.pdf`}
                                    style={{ textDecoration: 'none' }}>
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

                {/* Result section */}
                {isLoading && (
                    <Box className='agente-tic__loading'>
                        <Typography variant='h6'>Processando solicitação...</Typography>
                    </Box>
                )}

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

                                {analiseResult.analise && analiseResult.analise.length > 0 && (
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
        </Box>
    )
}

export default AgenteTic
