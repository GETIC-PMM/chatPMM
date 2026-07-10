import React from 'react'

import { Box, Typography } from '@mui/material'
// import { Close } from '@mui/icons-material'

import { LinearProgressWithLabel } from './linearprogress-with-label/LinearProgressWithLabel'

import './UploadProgress.scss'

interface IUploadProgressProps {
    name: string
    size: string
    readableSize: string
    error?: boolean
    errorMsg?: string
    progress: number
    onCancel: () => void
    icon: string
}
export const UploadProgress: React.FC<IUploadProgressProps> = ({
    name,
    /*size,*/
    // readableSize,
    progress,
    // onCancel,
    error = false,
    errorMsg = '',
    icon
}) => {
    return (
        <Box
            data-testid='upload-progress'
            className={`upload-progress ${error ? 'error' : ''}`}>
            <Box className='upload-progress__content'>
                <Box className='upload-progress__labels'>
                    <Box>
                        <Typography className='upload-progress__name'>
                            <span className={`upload-progress__icone ${icon}`} />
                            {name}
                        </Typography>
                        {error && errorMsg && <Typography className='error'>{errorMsg}</Typography>}
                    </Box>
                </Box>
                <LinearProgressWithLabel
                    data-testid={'progressbar'}
                    value={progress}
                />
            </Box>
        </Box>
    )
}
