import { Box, DialogContentText } from '@mui/material'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { formatMessage } from 'src/locales/intlHelper'

interface DeleteChatModalProps {
    open: boolean
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const DeleteChatModal: React.FC<DeleteChatModalProps> = ({ open, onClose, onCancel, onConfirm }) => {
    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            onCancel={onCancel}
            onConfirm={onConfirm}
            titulo={formatMessage('label.excluirChat')}
            conteudoAsReactNode={
                <DialogContentText id='alert-dialog-description'>
                    <Box className='dialog__conteudo'>{formatMessage('label.linkRevogado')}</Box>
                </DialogContentText>
            }
            confirmText={formatMessage('label.confirmar')}
            cancelText={formatMessage('label.cancelar')}
        />
    )
}

export default DeleteChatModal
