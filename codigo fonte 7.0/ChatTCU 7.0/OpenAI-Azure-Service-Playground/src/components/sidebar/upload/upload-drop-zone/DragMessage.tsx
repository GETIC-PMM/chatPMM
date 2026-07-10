import React from 'react'
import { ButtonUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, Tooltip } from '@mui/material'

import { IUserInfo } from '../../../../hooks/useUserInfo'

import './DragMessage.scss'

interface IDragMessageProps {
    isDragAccept: boolean
    isDragReject: boolean
    isDragActive?: boolean
    profile?: IUserInfo
    desabledUpload?: boolean
    isGabiAgent?: boolean
}
export const DragMessage: React.FC<IDragMessageProps> = ({
    isDragAccept,
    isDragReject,
    desabledUpload,
    isGabiAgent
}) => {
    const whatClassName = () => {
        if (isDragAccept) return 'success'

        if (isDragReject) return 'error'

        return ''
    }
    return (
        <Tooltip
            title={
                <React.Fragment>
                    {isGabiAgent
                        ? 'Tipo de arquivo suportado: mp4, mp3 e wav'
                        : formatMessage('label.arquivoSuportado')}
                    <br />
                </React.Fragment>
            }
            arrow
            disableInteractive={desabledUpload}>
            <Box className={`drag-message ${desabledUpload ? 'disabled' : ''}`}>
                <Box className={whatClassName()}>
                    <Box className='drag-message__icon'>
                        <span className='icon-upload' />
                        <Box className='drag-message__texto'>
                            <Box className='drag-message__texto--titulo'>{formatMessage('label.arrastarESoltar')}</Box>
                        </Box>
                    </Box>
                </Box>
                <ButtonUnio
                    size='small'
                    variant='contained'>
                    {formatMessage('label.cliqueSelecionar')}
                </ButtonUnio>
            </Box>
        </Tooltip>
    )
}
