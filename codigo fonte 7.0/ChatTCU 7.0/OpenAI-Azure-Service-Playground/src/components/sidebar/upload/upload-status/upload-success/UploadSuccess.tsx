import React, { useEffect } from 'react'

import { Box, IconButton } from '@mui/material'

import './UploadSuccess.scss'

interface IUploadSuccessProps {
    name: string
    removeSuccessMessage: (fileName: string) => void
    icon?: string
}

const UploadSuccess: React.FC<IUploadSuccessProps> = ({ name, removeSuccessMessage, icon }) => {
    useEffect(() => {
        const timer = setTimeout(() => {
            removeSuccessMessage(name)
        }, 6000)

        return () => clearTimeout(timer)
    }, [name, removeSuccessMessage])
    return (
        <Box
            data-testid='upload-success'
            className={'upload-success'}>
            <span className={`upload-success__icone ${icon}`} />
            <Box className='upload-success__content'>
                <Box className='upload-success__name'>{name}</Box>
            </Box>
            <IconButton
                aria-label='fechar'
                size='small'
                className='icon-x-circle'
                data-testid='cancel-button'
                onClick={() => removeSuccessMessage(name)}
            />
        </Box>
    )
}

export default UploadSuccess
