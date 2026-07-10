import SimpleLoading from 'src/components/simple-loading/SimpleLoading'

import { Box } from '@mui/system'

import './Progress.css'

const Progress = () => {
    return (
        <Box
            className='backgroud-progress'
            data-testid='background-progress'>
            <Box
                className='modal-progress'
                data-testid='modal-progress'>
                <SimpleLoading />
            </Box>
        </Box>
    )
}

export default Progress
