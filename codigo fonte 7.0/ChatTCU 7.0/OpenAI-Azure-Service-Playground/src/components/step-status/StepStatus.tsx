import React from 'react'
import { FaSpinner } from 'react-icons/fa'

import { Box, Typography } from '@mui/material'

import { EChunkStatusType } from '../../shared/enums/AgentPageEnums'
import If from '../operator/if'

import './StepStatus.scss'

interface StepStatusProps {
    streamRunning: boolean | null
    steps: { type_msg: string; content: string; status_node: EChunkStatusType }[]
}

const StepStatus: React.FC<StepStatusProps> = ({ streamRunning, steps }) => {
    return (
        <Box className='status-container'>
            <Box className='status-container__box'>
                <If test={streamRunning === true && steps.length > 0}>
                    <Box className='status-container__div'>
                        <Typography className='status-container__text'>
                            <FaSpinner className='status-container__spinner' /> &nbsp;
                            {steps && steps.length > 0 && <span>{steps[steps.length - 1].content}</span>}
                        </Typography>
                    </Box>
                </If>
            </Box>
        </Box>
    )
}

export default StepStatus
