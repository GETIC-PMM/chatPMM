import React from 'react'

import { Box, Typography } from '@mui/material'

import './AgenteVoto.scss'

interface AgenteVotoHeaderProps {
    descricao?: string
}

const AgenteVotoHeader: React.FC<AgenteVotoHeaderProps> = ({ descricao = 'Voto Recon' }) => {
    return (
        <Box className='agente-voto__header'>
            <Box className='agente-voto__avatar-titulo'>
                <Box className='agente-voto__avatar-container'>
                    <span className='icon-chat-bot' />
                </Box>
                <Box className='agente-voto__box-titulo'>
                    <Typography className='agente-voto__box-titulo__title'>{descricao}</Typography>
                    <Typography className='agente-voto__box-titulo__subtitle'>
                        Elabora a versão inicial de {descricao} a partir de peças do processo{' '}
                    </Typography>
                </Box>
            </Box>
        </Box>
    )
}

export default AgenteVotoHeader
