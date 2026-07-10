import React, { useCallback, useEffect, useMemo, useState } from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { fetchImagemCarrosselTamanhoReal } from 'src/infrastructure/api'
import { sanitizarHTMLparaTCU } from 'src/infrastructure/utils/sanitizadorHtmlTCU'

import { Accordion, AccordionSummary, AccordionDetails, Typography, Box } from '@mui/material'

import DialogGeneric from '../dialog-generic/DialogGeneric'

import './ContentRendererCitation.scss'

interface ContentRendererCitationProps {
    conteudo: string
    imagens_hash: string[]
}

const ContentRendererCitation: React.FC<ContentRendererCitationProps> = ({ conteudo, imagens_hash }) => {
    const [activeStep, setActiveStep] = useState<number | null>(null)
    const [fullImage, setFullImage] = useState<string | null>(null)
    const [isShowImage, setIsShowImage] = useState<boolean>(false)
    const [loadingFull, setLoadingFull] = useState(false)
    const [imagensBase64, setImagensBase64] = useState<string[]>([])

    useEffect(() => {
        setImagensBase64([])
        fetchAllImagemCarrosselTamanhoReal()
    }, [])

    const fetchAllImagemCarrosselTamanhoReal = useCallback(async () => {
        if (!imagens_hash || imagens_hash.length === 0) return

        setLoadingFull(true)
        try {
            const promises = imagens_hash.map(hash => fetchImagemCarrosselTamanhoReal(hash))
            const results = await Promise.all(promises)
            if (results.length === 0) return
            setImagensBase64(results)
            setActiveStep(0)
        } catch (error) {
            console.error('Erro ao buscar imagens do carrossel:', error)
        } finally {
            setLoadingFull(false)
        }
    }, [imagens_hash])

    const handleThumbnailOpenDialog = async (hashId: string) => {
        setIsShowImage(true)
        const img = getImagemByHashIdFromLocalImaggesBase64(hashId)
        setFullImage(img)
    }

    const handleCloseImageDialog = () => {
        setIsShowImage(false)
        setFullImage(null)
    }

    const handleOpenImageNewTab = () => {
        const image = `data:image/jpeg;base64,${fullImage}`
        const win = window.open()
        if (win) {
            win.document.body.innerHTML = `<img src="${image}" alt="imagem" style="max-width:100vw;max-height:100vh;display:block;margin:auto;" />`
        }
    }

    const getImagemByHashIdFromLocalImaggesBase64 = (hashId: string): string | null => {
        if (!hashId || hashId.trim() === '') return ''
        if (!imagens_hash || imagens_hash.length === 0) return ''
        if (!imagensBase64 || imagensBase64.length === 0) return ''

        const index = imagens_hash.findIndex(hash => hash === hashId)
        if (index !== -1) {
            return imagensBase64[index]
        }
        return ''
    }

    const conteudoSanitizado = useMemo(() => {
        return sanitizarHTMLparaTCU(conteudo, true)
    }, [conteudo])

    const parts = conteudoSanitizado.split(/(<imagem_interpretada>[\s\S]*?<\/imagem_interpretada>)/g).filter(Boolean)
    return (
        <>
            <DialogGeneric
                open={isShowImage}
                onClose={handleCloseImageDialog}
                onCancel={handleCloseImageDialog}
                titulo={'Visualização de Imagem'}
                conteudoAsReactNode={
                    fullImage ? (
                        <Box
                            component='img'
                            className='citation-content__full-image'
                            src={`data:image/jpeg;base64,${fullImage}`}
                            alt={`imagem-${activeStep}`}
                            onClick={handleOpenImageNewTab}
                            title='Clique para abrir em nova aba.'
                        />
                    ) : (
                        <Box className='citation-content__loading'>
                            <Typography>Carregando imagem...</Typography>
                            <SimpleLoading />
                        </Box>
                    )
                }
                showCancelButton={false}
                showConfirmButton={false}
                showCustomButton={false}
            />

            {parts.map(part => {
                if (!part) return null
                const isImageTag = part.startsWith('<imagem_interpretada>')
                if (isImageTag) {
                    const decricaoImagemMatch = /<imagem_interpretada>([\s\S]*?)<\/imagem_interpretada>/.exec(part)
                    const conteudoDescricaoImagem = decricaoImagemMatch ? decricaoImagemMatch[1] : ''

                    const hashIdMatch = /<hashid_imagem>([\s\S]*?)<\/hashid_imagem>/.exec(conteudoDescricaoImagem)
                    const hashId = hashIdMatch ? hashIdMatch[1] : ''
                    const descricaoImagemFinal = conteudoDescricaoImagem.replace(
                        /<hashid_imagem>[\s\S]*?<\/hashid_imagem>/,
                        ''
                    )

                    return (
                        <Accordion
                            key={`img-${hashId || descricaoImagemFinal.slice(0, 50)}`}
                            className='citation-content__accordion'
                            disableGutters>
                            <AccordionSummary
                                expandIcon={<span className='icon-chevron-down' />}
                                className='citation-content__accordion-summary'>
                                {loadingFull ? (
                                    <SimpleLoading />
                                ) : (
                                    <Box
                                        component='img'
                                        className='citation-content__thumbnail'
                                        src={`data:image/jpeg;base64,${getImagemByHashIdFromLocalImaggesBase64(
                                            hashId
                                        )}`}
                                        alt={`imagem-${activeStep}`}
                                        onClick={() => handleThumbnailOpenDialog(hashId)}
                                        title='Clique para abrir em nova aba.'
                                    />
                                )}
                                <Box className='citation-content__description-text'>
                                    clique para ver a descrição da imagem
                                </Box>
                            </AccordionSummary>
                            <AccordionDetails className='citation-content__accordion-details'>
                                <Box>{descricaoImagemFinal}</Box>
                            </AccordionDetails>
                        </Accordion>
                    )
                } else {
                    return (
                        <Box
                            key={`text-${part.slice(0, 80)}`}
                            dangerouslySetInnerHTML={{
                                __html: sanitizarHTMLparaTCU(part, true)
                            }}
                        />
                    )
                }
            })}
        </>
    )
}

export default ContentRendererCitation
