import { DialogContentText } from '@mui/material'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { formatMessage } from 'src/locales/intlHelper'

interface DeleteSelectedFileModalProps {
    open: boolean
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const DeleteSelectedFileModal: React.FC<DeleteSelectedFileModalProps> = ({ open, onClose, onCancel, onConfirm }) => {
    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            onCancel={onCancel}
            onConfirm={onConfirm}
            titulo={formatMessage('label.excluirArquivosSelecionados')}
            conteudoAsReactNode={
                <DialogContentText id='alert-dialog-description'>
                    <p className='dialog__conteudo'>{formatMessage('label.excluirArquivosSelecionadosConfirm')}</p>
                </DialogContentText>
            }
            confirmText={formatMessage('label.confirmar')}
            cancelText={formatMessage('label.cancelar')}
        />
    )
}

export default DeleteSelectedFileModal
