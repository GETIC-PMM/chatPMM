import React, { useEffect } from 'react'

import { Box, IconButton } from '@mui/material'

import './UploadError.scss'

interface IUploadErrorProps {
    name: string
    msgError: string
    removeErrorMessage: (fileName: string) => void
    icon: string
}
export const UploadError: React.FC<IUploadErrorProps> = ({ name, msgError, removeErrorMessage, icon }) => {
    useEffect(() => {
        const timer = setTimeout(() => {
            removeErrorMessage(name)
        }, 6000)

        return () => clearTimeout(timer)
    }, [name, removeErrorMessage])

    return (
        <Box className='upload-error__wrapper'>
            <Box
                data-testid='upload-error'
                className={'upload-error'}>
                <span className={`upload-error__icone ${icon}`} />
                <Box className='upload-error__content'>
                    <Box className='upload-error__name'>{name}</Box>
                    <Box className='upload-error__msg-error'>{msgError}</Box>
                </Box>
                <IconButton
                    aria-label='fechar'
                    size='small'
                    className='icon-x-circle'
                    data-testid='cancel-button'
                    onClick={() => removeErrorMessage(name)}
                />
            </Box>
        </Box>
    )
}

export default UploadError
