import React, { useEffect, useRef, useState } from 'react'
import { Box, IconButton, Modal } from '@mui/material'
import { v4 as uuidv4 } from 'uuid'
import './ThumbnailImage.scss'
import If from '../operator/if'

interface ThumbnailImageMessageProps {
    images: string[] | undefined
}

const ThumbnailImageMessage: React.FC<ThumbnailImageMessageProps> = ({ images = [] }) => {
    const [open, setOpen] = useState(false)
    const [selectedIndex, setSelectedIndex] = useState<number | null>(null)
    const [selectedImage, setSelectedImage] = useState<string | null>(null)

    const handleOpen = (index: number) => {
        setSelectedIndex(index)
        setSelectedImage(images[index])
        setOpen(true)
    }

    const handleClose = () => {
        setOpen(false)
        setSelectedIndex(null)
        setSelectedImage(null)
    }

    const handleNext = () => {
        if (selectedIndex !== null && selectedIndex < images.length - 1) {
            const newIndex = selectedIndex + 1
            setSelectedIndex(newIndex)
            setSelectedImage(images[newIndex])
        }
    }

    const handlePrev = () => {
        if (selectedIndex !== null && selectedIndex > 0) {
            const newIndex = selectedIndex - 1
            setSelectedIndex(newIndex)
            setSelectedImage(images[newIndex])
        }
    }

    const hasJpg = images.some(image_id => image_id.includes('.jpg'))
    const imageKeys = useRef<string[]>([])

    useEffect(() => {
        if (imageKeys.current.length !== images.length) {
            imageKeys.current = images.map(() => uuidv4())
        }
    }, [images])

    return (
        <Box className='thumbnail-image-question'>
            {images.map((image, index) => (
                <Box
                    className='thumbnail-image__container'
                    key={imageKeys.current[index] || uuidv4()}>
                    <If test={!hasJpg}>
                        <button
                            className='thumbnail-image__button'
                            onClick={() => handleOpen(index)}
                            aria-label={`View image ${index + 1}`}>
                            <img
                                className='thumbnail-image__image'
                                src={`data:image/jpeg;base64,${image}`}
                                alt={`Thumbnail ${index}`}
                                loading='lazy'
                            />
                        </button>
                    </If>
                </Box>
            ))}
            <Modal
                open={open}
                onClose={handleClose}
                aria-labelledby='modal-title'>
                <Box className='thumbnail-image__modal'>
                    {selectedImage && (
                        <>
                            <IconButton
                                onClick={handlePrev}
                                disabled={selectedIndex === 0}
                                aria-label='previous'>
                                <span className='icon-arrow-left' />
                            </IconButton>
                            <img
                                src={`data:image/jpeg;base64,${selectedImage}`}
                                alt='Full size'
                            />
                            <IconButton
                                onClick={handleNext}
                                disabled={selectedIndex === images.length - 1}
                                aria-label='next'>
                                <span className='icon-arrow-right' />
                            </IconButton>
                            <IconButton
                                onClick={handleClose}
                                aria-label='Fechar modal'>
                                <span className='icon-close' />
                            </IconButton>
                        </>
                    )}
                </Box>
            </Modal>
        </Box>
    )
}

export default ThumbnailImageMessage
