import React from 'react'

import { Box } from '@mui/material'

import './UploadPreparing.scss'

interface IUploadPreparingProps {
    name: string
    size: string
    icon: string
}
export const UploadPreparing: React.FC<IUploadPreparingProps> = ({ name, size, icon }) => {
    return (
        <Box
            data-testid='upload-preparing'
            className={'upload-preparing'}>
            <span className={`upload-preparing__icone ${icon}`} />
            <Box className='upload-preparing__content'>
                <Box className='upload-preparing__name'>
                    {name}
                    <Box className='upload-preparing__arquivo-uso'>Preparando arquivo para uso...</Box>
                </Box>
                <Box className='upload-preparing__arquivo-tamanho'>{size}MB</Box>
            </Box>
        </Box>
    )
}

export default UploadPreparing
