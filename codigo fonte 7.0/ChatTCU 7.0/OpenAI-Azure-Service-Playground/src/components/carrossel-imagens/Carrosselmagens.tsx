import Lottie from 'lottie-react'
import React, { useCallback, useEffect, useState } from 'react'
import simpleLoading from 'src/assets/lotties/simple-loading.json'
import { fetchImagemCarrosselTamanhoReal } from 'src/infrastructure/api'

import { Box, MobileStepper, Typography, Button } from '@mui/material'
import KeyboardArrowLeft from '@mui/icons-material/KeyboardArrowLeft'
import KeyboardArrowRight from '@mui/icons-material/KeyboardArrowRight'

import DialogGeneric from '../dialog-generic/DialogGeneric'
import If from '../operator/if'

interface CarrosselImagensProps {
    imagens_hash: string[]
}

const CarrosselImagens: React.FC<CarrosselImagensProps> = ({ imagens_hash }) => {
    const [activeStep, setActiveStep] = useState<number | null>(null)
    const [fullImage, setFullImage] = useState<string | null>(null)
    const [isShowImage, setIsShowImage] = useState<boolean>(false)
    const [loadingFull, setLoadingFull] = useState(false)
    const [imagensBase64, setImagensBase64] = useState<string[]>([])

    const maxSteps = imagensBase64?.length ? imagensBase64.length : 0

    useEffect(() => {
        setImagensBase64([])
        fetchAllImagemCarrosselTamanhoReal()
    }, [])

    const handleThumbnailClick = async (index: number, imagemb64: string) => {
        setActiveStep(index)
        setIsShowImage(true)
        setFullImage(imagemb64)
    }

    const fetchAllImagemCarrosselTamanhoReal = useCallback(async () => {
        // único motivo de fazer chamadas isoladas é usufruir do balanceamento de
        // carga do backend, para mandar para diferentes instâncias.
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

    const handleActiveStepChange = (step: number | null) => {
        setActiveStep(step)
    }

    const handleNext = () => {
        setIsShowImage(false)
        setFullImage(null)
        if (activeStep === null) return
        handleActiveStepChange(activeStep + 1)
    }

    const handleBack = () => {
        setIsShowImage(false)
        setFullImage(null)
        if (activeStep === null) return
        handleActiveStepChange(activeStep - 1)
    }

    const handleCloseImageDialog = () => {
        setIsShowImage(false)
        setFullImage(null)
    }

    const handleOpenImageNewTab = () => {
        const image = `data:image/jpeg;base64,${fullImage}`
        const win = window.open()
        if (win) {
            const img = win.document.createElement('img')
            img.src = image
            img.style.maxWidth = '100vw'
            img.style.maxHeight = '100vh'
            img.style.display = 'block'
            img.style.margin = 'auto'
            win.document.body.appendChild(img)
        }
    }

    if (activeStep === null && imagensBase64?.length > 0) {
        handleActiveStepChange(0)
    }

    return (
        <Box className='carrossel-imagens'>
            <DialogGeneric
                open={isShowImage}
                onClose={handleCloseImageDialog}
                onCancel={handleCloseImageDialog}
                titulo={'Visualização de Imagem'}
                conteudoAsReactNode={
                    fullImage ? (
                        <Box
                            component='img'
                            className='carrossel-imagens__dialog-img'
                            src={`data:image/jpeg;base64,${fullImage}`}
                            alt={`imagem-${activeStep}`}
                            onClick={handleOpenImageNewTab}
                            title='Clique para abrir em nova aba.'
                        />
                    ) : (
                        <Box className='carrossel-imagens__dialog-loading'>
                            <Typography>Carregando imagem...</Typography>
                            <Box className='carrossel-imagens__thumbnail-placeholder-content'>
                                <Lottie
                                    animationData={simpleLoading}
                                    loop={true}
                                    autoplay={true}
                                />
                            </Box>
                        </Box>
                    )
                }
                showCancelButton={false}
                showConfirmButton={false}
                showCustomButton={false}
            />

            {/* Thumbnails */}
            <Box className='carrossel-imagens__thumbnails'>
                <If test={loadingFull}>
                    {imagens_hash.map((_, idx) => (
                        <Box
                            key={`${imagens_hash[idx]}-box-img-pequena-loading-${idx}`}
                            className='carrossel-imagens__thumbnail-placeholder'>
                            <Box className='carrossel-imagens__thumbnail-placeholder-inner'>
                                <Box className='carrossel-imagens__thumbnail-placeholder-content'>
                                    <Lottie
                                        animationData={simpleLoading}
                                        loop={true}
                                        autoplay={true}
                                    />
                                </Box>
                            </Box>
                        </Box>
                    ))}
                </If>
                {imagensBase64.map((img, idx) => {
                    if (img === null) return
                    const isActive = idx === activeStep
                    return (
                        <Box
                            key={`${imagens_hash[idx]}-box-img-pequena-${idx}`}
                            component='img'
                            onClick={() => handleThumbnailClick(idx, img)}
                            className={`carrossel-imagens__thumbnail${
                                isActive ? ' carrossel-imagens__thumbnail--active' : ''
                            }`}
                            src={`data:image/jpeg;base64,${img}`}
                            style={{ opacity: isActive ? 1 : 0.4 }}
                        />
                    )
                })}
            </Box>

            {activeStep !== null && (
                <MobileStepper
                    steps={maxSteps}
                    position='static'
                    activeStep={activeStep}
                    nextButton={
                        <Button
                            size='small'
                            onClick={handleNext}
                            disabled={activeStep === maxSteps - 1}>
                            Próxima
                            <KeyboardArrowRight />
                        </Button>
                    }
                    backButton={
                        <Button
                            size='small'
                            onClick={handleBack}
                            disabled={activeStep === 0}>
                            <KeyboardArrowLeft />
                            Voltar
                        </Button>
                    }
                />
            )}
        </Box>
    )
}

export default CarrosselImagens
