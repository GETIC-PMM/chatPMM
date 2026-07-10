import React, { useEffect } from 'react'
import { resizeImage } from './ResizeImage'

interface InputImageProps {
    images: File[]
    onImagesConverted: (base64Images: string[]) => void
    setBase64Images: (base64Images: string[]) => void
    disabled: boolean
}

const InputImage: React.FC<InputImageProps> = ({ images, onImagesConverted, setBase64Images, disabled }) => {
    useEffect(() => {
        if (disabled) return
        const convertImagesToBase64 = async () => {
            await new Promise(resolve => setTimeout(resolve, 0))

            if (images.length === 0) {
                onImagesConverted([])
                return
            }
            const convertedImages = await Promise.all(images.map(image => resizeImage(image, 512)))

            setBase64Images(convertedImages)
            onImagesConverted(convertedImages)
        }

        convertImagesToBase64()
    }, [images, onImagesConverted, setBase64Images, disabled])

    return null // This component doesn't render anything
}

export default InputImage
