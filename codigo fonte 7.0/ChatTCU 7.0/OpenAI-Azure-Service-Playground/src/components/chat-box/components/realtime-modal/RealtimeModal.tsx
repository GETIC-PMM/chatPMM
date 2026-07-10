import { Box, Typography } from '@mui/material'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import AudioControl from 'src/components/realtime-audio/AudioControl'

interface RealtimeModalProps {
    open: boolean
    audioControlRef: React.RefObject<any>
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const RealtimeModal: React.FC<RealtimeModalProps> = ({ open, audioControlRef, onClose, onCancel, onConfirm }) => {
    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            onCancel={onCancel}
            onConfirm={onConfirm}
            titulo='POC - Assistente Virtual Realtime Áudio TCU, Tela Experimental.'
            conteudoAsReactNode={
                <Box className='modal-realtime-content'>
                    <AudioControl ref={audioControlRef} />
                    <Box className='modal-realtime-info'>
                        <Typography variant='body2'>
                            {'Há possibilidade de pesquisar no índice normas, ex.:' +
                                "'Qual a norma que trata a permanência de pessoas no âmbito do TCU?'"}
                        </Typography>
                    </Box>
                </Box>
            }
            confirmText='Fechar'
            cancelText=''
            showCancelButton={false}
        />
    )
}

export default RealtimeModal
