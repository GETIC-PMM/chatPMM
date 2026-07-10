import { DialogContentText } from '@mui/material'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { formatMessage } from 'src/locales/intlHelper'

interface DeleteFileModalProps {
    open: boolean
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const DeleteFileModal: React.FC<DeleteFileModalProps> = ({ open, onClose, onCancel, onConfirm }) => {
    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            onCancel={onCancel}
            onConfirm={onConfirm}
            titulo={formatMessage('label.excluirArquivo')}
            conteudoAsReactNode={
                <DialogContentText
                    id='alert-dialog-description'
                    className='delete-modal__box--text'>
                    <p className='dialog__conteudo'>{formatMessage('label.aposExclusao')}</p>
                </DialogContentText>
            }
            confirmText={formatMessage('label.confirmar')}
            cancelText={formatMessage('label.cancelar')}
        />
    )
}

export default DeleteFileModal
