import React, { useState } from 'react'
import { useCitation } from 'src/context/CitationContext'
import { ButtonUnio } from 'src/design-system'

import { Box, Collapse, Divider, IconButton, Typography } from '@mui/material'

import { downloadFile } from 'src/infrastructure/api'
import { CircularProgressWithLabel } from '../circularprogress-with-label/CircularProgressWithLabel'
import If from '../operator/if'

import './CitationInner.scss'
import DownloadArquivoAgente from '../download-arquivo-agente/DownloadArquivoAgente'
import ContentRendererCitation from './ContentRendererCitation'
export interface ICitation {
    key: string | undefined
    isFile: boolean
    trecho: any
    disabled: boolean | undefined
    index: number
    messageCodigo: string
    occurrenceId?: string
}

export interface ICitationProps {
    citation: ICitation
    tipoBusca?: string
}

const CitationInner: React.FC<ICitationProps> = ({ citation, tipoBusca }) => {
    const [showProgress, setShowProgress] = useState<boolean>(false)
    const { isOpen, close } = useCitation()

    const { key, isFile, trecho, disabled, index, messageCodigo, occurrenceId } = citation

    if (!trecho || disabled || !occurrenceId) return null

    const conteudoFormatado =
        trecho && trecho.pagina_arquivo !== null ? trecho?.conteudo : trecho?.conteudo.replaceAll('RESUMO', '')

    const conteudoImagensHashIds: string[] = []
    if (trecho?.conteudo) {
        const regex = /<hashid_imagem>(.*?)<\/hashid_imagem>/g
        let match: RegExpExecArray | null
        while ((match = regex.exec(trecho.conteudo)) !== null) {
            if (match[1]) {
                conteudoImagensHashIds.push(match[1])
            }
        }
    }

    const handleDownloadFile = async () => {
        setShowProgress(true)
        try {
            const data = await downloadFile(trecho.id_arquivo_mongo)
            const blob = new Blob([data], { type: 'application/pdf' })
            const url = window.URL.createObjectURL(blob)

            const link = document.createElement('a')
            link.href = url
            link.target = '_blank'
            link.rel = 'noopener noreferrer'
            link.download = trecho.id_arquivo_mongo

            document.body.appendChild(link)
            link.click()
            document.body.removeChild(link)
            window.URL.revokeObjectURL(url)
        } finally {
            setShowProgress(false)
        }
    }

    const handleLinkClick = () => {
        window.open(trecho.link_sistema, '_blank')
    }

    const tituloReferencia = isFile ? trecho.id_registro?.split(' - número ')[0] : trecho.id_registro?.split('_')[0]

    const handleClose = () => {
        close(messageCodigo, index, occurrenceId)
    }

    return (
        <Collapse
            className='trecho__collapse'
            key={`collapse-inner-${key}`}
            in={isOpen(messageCodigo, index, occurrenceId)}>
            {' '}
            <Box
                key={`box-citation-inner-${key}`}
                className='trecho'>
                {isFile ? (
                    <Box className='trecho__container'>
                        <Box className='trecho__header'>
                            <Box className='trecho__header-left'>
                                <sup className='trecho__citacao-box'>{index}</sup>
                                <Typography className='trecho__titulo'>{tituloReferencia}</Typography>
                            </Box>
                            <IconButton
                                data-testid='button-upper-close'
                                onClick={handleClose}>
                                <span className='icon-x' />
                            </IconButton>
                        </Box>
                        <Divider className='trecho__divider' />
                        <Box>
                            <ContentRendererCitation
                                conteudo={conteudoFormatado}
                                imagens_hash={conteudoImagensHashIds}
                            />
                        </Box>
                        {/* <Box key={`box-carousel-images-${trecho.id_trecho}`}>
                            {conteudoImagensHashIds && conteudoImagensHashIds.length > 0 && (
                                <CarrosselImagens imagens_hash={conteudoImagensHashIds} />
                            )}
                        </Box> */}
                        <Divider />
                        <Box className='trecho-file__box-botao'>
                            {tipoBusca && tipoBusca !== 'Arquivos' ? (
                                <Box
                                    className='trecho-file__box-botao'
                                    data-ignore-collapse>
                                    <DownloadArquivoAgente
                                        hash={trecho.id_arquivo_mongo}
                                        nomeArquivo={trecho.link_sistema}
                                    />
                                </Box>
                            ) : (
                                <ButtonUnio
                                    data-testid='cit-inner-btn-download-file'
                                    variant='outlined'
                                    disableElevation
                                    size='medium'
                                    disabled={showProgress}
                                    onClick={handleDownloadFile}>
                                    <Typography>Download</Typography>
                                    <If test={showProgress}>
                                        <Box className='trecho-file__box-botao--progress'>
                                            <CircularProgressWithLabel data-testid={'progressbar'} />
                                        </Box>
                                    </If>
                                </ButtonUnio>
                            )}
                        </Box>
                    </Box>
                ) : (
                    <Box className='trecho__container'>
                        <Box className='trecho__header'>
                            <Box className='trecho__header-left'>
                                <sup className='trecho__citacao-box'>{index}</sup>
                                <Typography className='trecho__titulo'>{tituloReferencia}</Typography>
                            </Box>
                            <IconButton
                                data-testid='button-upper-close'
                                className='trecho__header__fechar'
                                onClick={handleClose}>
                                <span className='icon-x' />
                            </IconButton>
                        </Box>
                        <Divider />
                        <Box>
                            <Typography className='trecho__texto'>
                                <ContentRendererCitation
                                    conteudo={trecho.conteudo}
                                    imagens_hash={conteudoImagensHashIds}
                                />
                            </Typography>
                        </Box>
                        <Box>
                            <Typography
                                key='trecho-link'
                                data-testid='trecho-link'
                                className='trecho__link'
                                onClick={handleLinkClick}
                                dangerouslySetInnerHTML={{ __html: trecho.link_sistema }}
                            />
                        </Box>
                    </Box>
                )}
            </Box>
        </Collapse>
    )
}

export default CitationInner
