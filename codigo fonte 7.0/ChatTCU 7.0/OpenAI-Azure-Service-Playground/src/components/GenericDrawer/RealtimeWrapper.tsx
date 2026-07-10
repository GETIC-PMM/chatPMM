import { Box, Typography } from '@mui/material'
import AudioControl from 'src/components/realtime-audio/AudioControl'
import React from 'react'

interface RealtimeWrapperProps {
    audioControlRef: React.RefObject<any>
}

const RealtimeWrapper: React.FC<RealtimeWrapperProps> = ({ audioControlRef }) => {
    return (
        <Box className='realtime-wrapper'>
            <AudioControl ref={audioControlRef} />
            <Box className='realtime-wrapper__info'>
                <Typography variant='body2'>
                    {'Há possibilidade de pesquisar no índice normas, ex.: ' +
                        "'Qual a norma que trata a permanência de pessoas no âmbito do TCU?'"}
                </Typography>
            </Box>
        </Box>
    )
}

export default RealtimeWrapper
