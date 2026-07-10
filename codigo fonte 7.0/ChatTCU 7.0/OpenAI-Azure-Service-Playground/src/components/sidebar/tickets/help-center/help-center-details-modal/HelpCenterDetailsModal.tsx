import {
    buscarImagensSolicitacao,
    getUrlCentralAjudaDownloadAnexos,
    getUrlCentralAjudaDownloadImagem
} from 'src/infrastructure/api'
import moment from 'moment'
import 'moment/locale/pt-br'
import React, { useCallback, useEffect, useState } from 'react'
import AccordionSumary from 'src/components/accordion-sumary/AccordionSumary'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { useHistoricoSolicitacao } from 'src/components/sidebar/tickets/utils/useHistorico'
import { useAlert } from 'src/context/AlertContext'
import { ButtonUnio } from 'src/design-system'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { ISolicitacao } from 'src/infrastructure/utils/types'

import { useQuery } from '@tanstack/react-query'
import { Accordion, AccordionDetails, Box, Dialog, DialogContent, Divider, IconButton } from '@mui/material'

import '../../historico-modal/HistoricoModal.scss'
import './HelpCenterDetailsModal.scss'

moment.locale('pt-br')

interface HelpCenterDetailsModalProps {
    open: boolean
    solicitacao: ISolicitacao
    profile: IUserInfo
    onClose: () => void
    onSolicitacaoUpdated: () => void
}

const HelpCenterDetailsModal: React.FC<HelpCenterDetailsModalProps> = ({ open, solicitacao, onClose }) => {
    const { handleAlert } = useAlert()

    const [currentImageIndex, setCurrentImageIndex] = useState(0)
    const [startIndex, setStartIndex] = useState(0)
    const itemsPerPage = 3
    const [previewOpen, setPreviewOpen] = useState(false)
    const [previewIndex, setPreviewIndex] = useState<number | null>(null)
    const [historicoOpen, setHistoricoOpen] = useState(false)

    const { historico, isLoading: loadingHistorico } = useHistoricoSolicitacao(
        solicitacao.id,
        historicoOpen && !!solicitacao.id
    )

    const formatarData = (dataISO: string) => moment(dataISO).format('DD/MM/YYYY')
    const formatarHora = (dataISO: string) => moment(dataISO).format('HH:mm')

    const getTipoAcao = (item: any): 'critico' | 'resolvido' | 'observacao' => {
        if (item.motivo_resolucao) return 'resolvido'
        const matchPara = item.descricao.match(/para\s+'([^']+)'/i)
        const destino = matchPara ? matchPara[1].toLowerCase() : item.descricao.toLowerCase()
        if (
            destino.includes('bug') ||
            destino.includes('critico') ||
            destino.includes('crítico') ||
            destino.includes('urgente') ||
            destino.includes('erro')
        )
            return 'critico'
        if (
            destino.includes('lido') ||
            destino.includes('resolvido') ||
            destino.includes('concluído') ||
            destino.includes('concluido') ||
            destino.includes('finalizado') ||
            destino.includes('aprovado')
        )
            return 'resolvido'
        return 'observacao'
    }

    const formatarTexto = (texto: string): string =>
        texto
            .split('_')
            .map(p => p.charAt(0).toUpperCase() + p.slice(1).toLowerCase())
            .join(' ')

    const hasHistorico = () =>
        !!(
            solicitacao.is_critical ||
            solicitacao.observacoes_equipe ||
            solicitacao.resolvido ||
            solicitacao.tem_historico
        )

    const getArquivoId = (arquivo: any): string | undefined =>
        typeof arquivo === 'string' ? arquivo : arquivo?.blob_name ?? arquivo?.id ?? undefined

    const getArquivoName = (arquivo: any): string =>
        typeof arquivo === 'string'
            ? arquivo
            : arquivo?.nome_original ?? arquivo?.blob_name ?? `anexo-${getArquivoId(arquivo)}`

    const normalizeImagemBase64 = (item: any): string | null => {
        if (!item) return null
        if (typeof item === 'string') return item.includes('base64,') ? item.split('base64,')[1] : item
        const imagem = item.imagem_base64 ?? item.base64 ?? null
        if (!imagem) return null
        return typeof imagem === 'string' && imagem.includes('base64,') ? imagem.split('base64,')[1] : imagem
    }

    const imagensQuery = useQuery({
        queryKey: ['solicitacaoImagens', solicitacao.id],
        queryFn: () => buscarImagensSolicitacao(solicitacao.id),
        enabled: !!solicitacao?.id && open,
        staleTime: Infinity,
        cacheTime: Infinity,
        refetchOnWindowFocus: false,
        refetchOnReconnect: false,
        refetchOnMount: false
    })

    const imagensData = imagensQuery.data ?? []
    const loadingImagens = imagensQuery.isFetching

    useEffect(() => {
        if (imagensQuery.isError) {
            handleAlert('error', 'Erro ao carregar anexos')
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [imagensQuery.isError])

    useEffect(() => {
        if (!open) {
            setCurrentImageIndex(0)
            setStartIndex(0)
            setPreviewOpen(false)
            setPreviewIndex(null)
            setHistoricoOpen(false)
        }
    }, [open])

    const formatDate = (dateString: string) => moment(dateString).format('DD/MM/YYYY')

    const getTipoLabel = (tipo: string) => {
        const labels: Record<string, string> = {
            problema: 'Relatar problema',
            recurso: 'Solicitar recurso',
            elogio: 'Fazer elogio'
        }
        return labels[tipo] || tipo
    }

    const handlePreviousImage = () => {
        if (!solicitacao.arquivos || solicitacao.arquivos.length === 0) return
        const newStartIndex = Math.max(0, startIndex - itemsPerPage)
        setStartIndex(newStartIndex)
        setCurrentImageIndex(newStartIndex)
    }

    const handleNextImage = () => {
        if (!solicitacao.arquivos || solicitacao.arquivos.length === 0) return
        const maxStart = Math.max(0, solicitacao.arquivos.length - itemsPerPage)
        const newStartIndex = Math.min(maxStart, startIndex + itemsPerPage)
        setStartIndex(newStartIndex)
        setCurrentImageIndex(newStartIndex)
    }

    const imagens = (imagensData ?? []).map(normalizeImagemBase64)

    const handleDownload = async (index: number) => {
        handleAlert('info', 'Iniciando download do anexo...', 0, true)
        if (!solicitacao.arquivos?.[index]) {
            handleAlert('error', 'Anexo não encontrado', 3000)
            return
        }
        try {
            const arquivoItem: any = solicitacao.arquivos[index]
            const imagemId = getArquivoId(arquivoItem)
            if (!imagemId) {
                handleAlert('error', 'Anexo inválido', 3000)
                return
            }
            const resp: any = await getUrlCentralAjudaDownloadImagem(imagemId)
            const imagem_base64 = resp?.imagem_base64 ?? resp?.imagem?.imagem_base64 ?? resp?.base64
            if (!imagem_base64) {
                handleAlert('error', 'Arquivo inválido', 3000)
                return
            }
            const base64Clean = imagem_base64.includes('base64,') ? imagem_base64.split('base64,')[1] : imagem_base64
            const byteCharacters = atob(base64Clean)
            const byteNumbers = new Array(byteCharacters.length)
            for (let i = 0; i < byteCharacters.length; i++) byteNumbers[i] = byteCharacters.charCodeAt(i)
            const byteArray = new Uint8Array(byteNumbers)
            const blob = new Blob([byteArray], { type: 'image/jpeg' })
            const url = window.URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = getArquivoName(arquivoItem)
            document.body.appendChild(a)
            a.click()
            document.body.removeChild(a)
            window.URL.revokeObjectURL(url)
            handleAlert('success', 'Download concluído com sucesso!', 6000)
        } catch {
            handleAlert('error', 'Erro ao baixar anexo', 4000)
        }
    }

    const handleDownloadAll = async () => {
        handleAlert('info', 'Iniciando download dos anexos...', 0, true)
        try {
            const blob = await getUrlCentralAjudaDownloadAnexos(solicitacao.id)
            const downloadUrl = window.URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = downloadUrl
            a.download = 'anexos.zip'
            document.body.appendChild(a)
            a.click()
            document.body.removeChild(a)
            window.URL.revokeObjectURL(downloadUrl)
            handleAlert('success', 'Download de todos os anexos concluído!', 6000)
        } catch {
            handleAlert('error', 'Erro ao baixar anexos', 4000)
        }
    }

    const handlePreview = useCallback((index: number) => {
        setPreviewIndex(index)
        setPreviewOpen(true)
        setCurrentImageIndex(index)
    }, [])

    const closePreview = useCallback(() => {
        setPreviewOpen(false)
        setPreviewIndex(null)
    }, [])

    const previewPrev = useCallback(() => {
        if (previewIndex === null) return
        const prev = Math.max(0, previewIndex - 1)
        setPreviewIndex(prev)
        setCurrentImageIndex(prev)
        if (prev < startIndex) setStartIndex(Math.max(0, prev - (itemsPerPage - 1)))
    }, [previewIndex, startIndex, itemsPerPage])

    const previewNext = useCallback(() => {
        if (previewIndex === null) return
        const next = Math.min((solicitacao.arquivos?.length ?? 1) - 1, previewIndex + 1)
        setPreviewIndex(next)
        setCurrentImageIndex(next)
        if (next >= startIndex + itemsPerPage)
            setStartIndex(Math.min(next, (solicitacao.arquivos?.length ?? 1) - itemsPerPage))
    }, [previewIndex, startIndex, itemsPerPage, solicitacao.arquivos?.length])

    useEffect(() => {
        if (!previewOpen) return
        const onKey = (e: KeyboardEvent) => {
            if (e.key === 'Escape') closePreview()
            if (e.key === 'ArrowLeft') previewPrev()
            if (e.key === 'ArrowRight') previewNext()
        }
        window.addEventListener('keydown', onKey)
        return () => window.removeEventListener('keydown', onKey)
    }, [previewOpen, closePreview, previewPrev, previewNext])

    const qtdArquivos = solicitacao.arquivos?.length ?? 0
    let dialogMaxWidth: 'sm' | 'md' | 'lg'
    if (qtdArquivos >= 3) {
        dialogMaxWidth = 'lg'
    } else if (qtdArquivos === 2) {
        dialogMaxWidth = 'md'
    } else {
        dialogMaxWidth = 'sm'
    }

    const showAttathcmentTitle = () => {
        const count = solicitacao.arquivos?.length ?? 0
        return count === 1 ? `Anexo ${count}` : `Anexos ${count}`
    }

    const canShowPrevPreview = () => previewIndex !== null && previewIndex > 0
    const canShowNextPreview = () =>
        previewIndex !== null && solicitacao.arquivos && previewIndex < solicitacao.arquivos.length - 1
    const getDownloadButtonText = () => ((solicitacao.arquivos?.length ?? 0) === 1 ? 'Baixar' : 'Baixar arquivos')
    const canShowPrevCarouselPage = () =>
        solicitacao.arquivos && solicitacao.arquivos.length > itemsPerPage && startIndex > 0
    const canShowNextCarouselPage = () =>
        solicitacao.arquivos &&
        solicitacao.arquivos.length > itemsPerPage &&
        startIndex + itemsPerPage < solicitacao.arquivos.length

    const getArquivoLabel = (arquivo: any): string =>
        typeof arquivo === 'string' ? arquivo : arquivo?.nome_original ?? arquivo?.blob_name ?? 'Imagem-anexada.png'

    const renderHistoricoContent = () => {
        if (loadingHistorico) {
            return (
                <Box style={{ display: 'flex', justifyContent: 'center', padding: '16px 0' }}>
                    <SimpleLoading />
                </Box>
            )
        }
        if (historico.length === 0) {
            return <Box style={{ fontSize: 14, color: '#717172' }}>Nenhuma ação registrada ainda.</Box>
        }
        return (
            <Box className='historico-modal__timeline'>
                {historico.map(item => {
                    const tipoAcao = getTipoAcao(item)
                    return (
                        <Box
                            key={item.id}
                            className='historico-modal__item'>
                            <Box className='historico-modal__timeline-column'>
                                <Box className={`historico-modal__dot historico-modal__dot--${tipoAcao}`} />
                            </Box>
                            <Box className='historico-modal__date-column'>
                                <Box className='historico-modal__date'>{formatarData(item.data_acao)}</Box>
                                <Box className='historico-modal__time'>{formatarHora(item.data_acao)}</Box>
                            </Box>
                            <Box className='historico-modal__card'>
                                <Box className='historico-modal__card-header'>
                                    <Box className='historico-modal__action-title'>{formatarTexto(item.descricao)}</Box>
                                </Box>
                                <Box className='historico-modal__metadata'>
                                    <Box className='historico-modal__metadata-label'>Enviado por:</Box>
                                    <Box className='historico-modal__metadata-value'>{item.usuario_nome}</Box>
                                </Box>
                                {item.observacoes_equipe && (
                                    <Box className='historico-modal__observation-box'>
                                        <Box className='historico-modal__observation-text'>
                                            {item.observacoes_equipe}
                                        </Box>
                                    </Box>
                                )}
                                {item.motivo_resolucao && (
                                    <Box className='historico-modal__observation-box'>
                                        <Box className='historico-modal__observation-label'>Motivo da resolução:</Box>
                                        <Box className='historico-modal__observation-text'>{item.motivo_resolucao}</Box>
                                    </Box>
                                )}
                            </Box>
                        </Box>
                    )
                })}
            </Box>
        )
    }

    return (
        <Dialog
            open={open}
            onClose={onClose}
            maxWidth={dialogMaxWidth}
            fullWidth
            className='help-center-details-modal'>
            <Box className='help-center-details-modal__header-container'>
                <Box className='help-center-details-modal__header'>
                    <Box className='help-center-details-modal__title'>{getTipoLabel(solicitacao.tipo)}</Box>
                    <IconButton
                        className='help-center-details-modal__close-btn'
                        onClick={onClose}
                        size='small'>
                        <i className='icon-x' />
                    </IconButton>
                </Box>
                <Box className='help-center-details-modal__subtitle'>Detalhes da solicitação</Box>
            </Box>

            <DialogContent className='help-center-details-modal__content'>
                <Box className='help-center-details-modal__detail'>
                    <Box className='help-center-details-modal__detail-item'>
                        <Box className='help-center-details-modal__detail-label'>Usuário:</Box>
                        <Box className='help-center-details-modal__detail-value'>{solicitacao.usuario_nome}</Box>
                    </Box>
                    <Box className='help-center-details-modal__detail-item'>
                        <Box className='help-center-details-modal__detail-label'>Data:</Box>
                        <Box className='help-center-details-modal__detail-value'>
                            {formatDate(solicitacao.data_criacao)}
                        </Box>
                    </Box>
                    <Box className='help-center-details-modal__detail-item'>
                        <Box className='help-center-details-modal__detail-label'>Tipo:</Box>
                        <Box className='help-center-details-modal__detail-value'>{getTipoLabel(solicitacao.tipo)}</Box>
                    </Box>
                    <Box className='help-center-details-modal__section'>
                        <Box className='help-center-details-modal__section-title'>Descrição completa:</Box>
                        <Box className='help-center-details-modal__description'>{solicitacao.descricao}</Box>
                    </Box>
                </Box>

                {/* Anexos */}
                {solicitacao.arquivos && solicitacao.arquivos.length > 0 ? (
                    <Box className='help-center-details-modal__attachments'>
                        <Box className='help-center-details-modal__attachments-header'>
                            <Box className='help-center-details-modal__attachments-title'>{showAttathcmentTitle()}</Box>
                            <ButtonUnio
                                variant='outlined'
                                size='small'
                                onClick={handleDownloadAll}>
                                {getDownloadButtonText()}
                            </ButtonUnio>
                        </Box>
                        <Box className='help-center-details-modal__carousel'>
                            {canShowPrevCarouselPage() && (
                                <IconButton
                                    className='help-center-details-modal__nav-button help-center-details-modal__nav-button--left'
                                    onClick={handlePreviousImage}
                                    disabled={startIndex === 0}>
                                    <i className='icon-chevron-left' />
                                </IconButton>
                            )}
                            <Box className='help-center-details-modal__thumbnails'>
                                {loadingImagens ? (
                                    <Box className='help-center-details-modal__loading'>
                                        <SimpleLoading />
                                        <div className='info-text'>Carregando anexos...</div>
                                    </Box>
                                ) : (
                                    solicitacao.arquivos
                                        .slice(startIndex, startIndex + itemsPerPage)
                                        .map((arquivo, index) => {
                                            const originalIndex = startIndex + index
                                            const base64 = imagens[originalIndex]
                                            return (
                                                <Box
                                                    key={originalIndex}
                                                    component='button'
                                                    tabIndex={0}
                                                    aria-label={`Selecionar arquivo ${getArquivoLabel(arquivo)}`}
                                                    className={`help-center-details-modal__thumbnail ${
                                                        originalIndex === currentImageIndex
                                                            ? 'help-center-details-modal__thumbnail--active'
                                                            : ''
                                                    }`}
                                                    onClick={() => handlePreview(originalIndex)}
                                                    onKeyDown={e => {
                                                        if (e.key === 'Enter' || e.key === ' ') {
                                                            e.preventDefault()
                                                            handlePreview(originalIndex)
                                                        }
                                                    }}>
                                                    <Box className='help-center-details-modal__thumbnail-image'>
                                                        {base64 ? (
                                                            <img
                                                                className='help-center-details-modal__thumbnail-img'
                                                                src={`data:image/jpeg;base64,${base64}`}
                                                                alt={`Anexo ${originalIndex + 1}`}
                                                                onError={e => {
                                                                    e.currentTarget.style.display = 'none'
                                                                }}
                                                            />
                                                        ) : (
                                                            <i className='icon-file' />
                                                        )}
                                                    </Box>
                                                    <Box className='help-center-details-modal__thumbnail-name'>
                                                        <span className='help-center-details-modal__thumbnail-name-text'>
                                                            {getArquivoLabel(arquivo)}
                                                        </span>
                                                        <Box
                                                            component='button'
                                                            tabIndex={0}
                                                            aria-label='Baixar arquivo'
                                                            className='icon-download help-center-details-modal__thumbnail-download'
                                                            onClick={e => {
                                                                e.stopPropagation()
                                                                handleDownload(originalIndex)
                                                            }}
                                                            onKeyDown={e => {
                                                                if (e.key === 'Enter' || e.key === ' ') {
                                                                    e.preventDefault()
                                                                    e.stopPropagation()
                                                                    handleDownload(originalIndex)
                                                                }
                                                            }}
                                                        />
                                                    </Box>
                                                </Box>
                                            )
                                        })
                                )}
                            </Box>
                            {canShowNextCarouselPage() && (
                                <IconButton
                                    className='help-center-details-modal__nav-button help-center-details-modal__nav-button--right'
                                    onClick={handleNextImage}
                                    disabled={startIndex + itemsPerPage >= solicitacao.arquivos.length}>
                                    <i className='icon-chevron-right' />
                                </IconButton>
                            )}
                        </Box>
                    </Box>
                ) : (
                    <Box className='help-center-details-modal__no-attachments'>
                        <Box className='help-center-details-modal__no-attachments-icon'>
                            <span
                                className='icon-folder'
                                style={{ fontSize: '20px' }}
                            />
                        </Box>
                        <p className='help-center-details-modal__no-attachments-title'>Nenhum anexo disponível</p>
                        <Box className='help-center-details-modal__no-attachments-subtitle'>
                            Esta solicitação não possui arquivos anexados.
                        </Box>
                    </Box>
                )}

                {/* Accordion Histórico */}
                {hasHistorico() && (
                    <Accordion
                        expanded={historicoOpen}
                        onChange={() => setHistoricoOpen(prev => !prev)}>
                        <AccordionSumary
                            className='comment-details-modal__accordion-summary'
                            summaryClassName='comment-details-modal__summary'
                            summaryTitle='Histórico'
                            summaryClassNameTitle='comment-details-modal__summary-title'
                            summaryAriaControls='historico-content'
                            summaryId='historico-header'
                            expanded={historicoOpen}
                            handleClick={() => {}}
                            counter={0}
                            hideMenuIcon={true}
                            hideCounter={true}
                        />
                        <AccordionDetails className='historico-modal__content'>
                            {renderHistoricoContent()}
                        </AccordionDetails>
                    </Accordion>
                )}
            </DialogContent>

            {/* Preview Modal */}
            <Dialog
                open={previewOpen}
                onClose={closePreview}
                maxWidth='md'
                fullWidth
                className='help-center-details-modal'>
                <Box className='help-center-details-modal__header-container'>
                    <Box className='help-center-details-modal__header'>
                        <Box className='help-center-details-modal__title'>
                            Visualizar Anexo{' '}
                            {previewIndex !== null
                                ? `(${previewIndex + 1} de ${solicitacao.arquivos?.length ?? 0})`
                                : ''}
                        </Box>
                        <IconButton
                            className='help-center-details-modal__close-btn'
                            onClick={closePreview}
                            size='small'>
                            <i className='icon-x' />
                        </IconButton>
                    </Box>
                </Box>
                <DialogContent className='help-center-details-modal__content'>
                    <Box
                        display='flex'
                        alignItems='center'
                        justifyContent='space-between'
                        gap={2}>
                        {canShowPrevPreview() ? (
                            <IconButton
                                onClick={previewPrev}
                                className='help-center-details-modal__nav-button'
                                size='small'>
                                <i className='icon-chevron-left' />
                            </IconButton>
                        ) : (
                            <Box width={34} />
                        )}
                        <Box
                            textAlign='center'
                            flex='1'>
                            {previewIndex !== null && imagens[previewIndex] ? (
                                <img
                                    src={`data:image/jpeg;base64,${imagens[previewIndex]}`}
                                    alt={`Preview ${previewIndex + 1}`}
                                    style={{ maxWidth: '100%', maxHeight: '70vh', borderRadius: 8 }}
                                />
                            ) : (
                                <Box p={4}>Preview indisponível</Box>
                            )}
                        </Box>
                        {canShowNextPreview() ? (
                            <IconButton
                                onClick={previewNext}
                                className='help-center-details-modal__nav-button'
                                size='small'>
                                <i className='icon-chevron-right' />
                            </IconButton>
                        ) : (
                            <Box width={34} />
                        )}
                    </Box>
                </DialogContent>
                <Box className='help-center-details-modal__footer'>
                    <Divider />
                    <Box className='help-center-details-modal__footer-actions'>
                        <ButtonUnio
                            variant='contained'
                            size='medium'
                            onClick={() => previewIndex !== null && handleDownload(previewIndex)}>
                            Baixar
                        </ButtonUnio>
                        <ButtonUnio
                            variant='outlined'
                            size='medium'
                            onClick={closePreview}>
                            Fechar
                        </ButtonUnio>
                    </Box>
                </Box>
            </Dialog>

            <Box className='help-center-details-modal__footer'>
                <Divider />
                <Box className='help-center-details-modal__footer-actions'>
                    <ButtonUnio
                        variant='outlined'
                        onClick={onClose}>
                        Fechar
                    </ButtonUnio>
                </Box>
            </Box>
        </Dialog>
    )
}

export default HelpCenterDetailsModal
