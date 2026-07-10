import Lottie from 'lottie-react'
import { Box } from '@mui/material'
import simpleLoading from 'src/assets/lotties/simple-loading.json'

interface SimpleLoadingProps {
    size?: number
}

const SimpleLoading: React.FC<SimpleLoadingProps> = ({ size = 30 }) => (
    <Box style={{ textAlign: 'center', padding: '16px' }}>
        <Lottie
            animationData={simpleLoading}
            loop={true}
            autoplay={true}
            style={{ width: size, height: size, margin: '0 auto' }}
        />
    </Box>
)

export default SimpleLoading
