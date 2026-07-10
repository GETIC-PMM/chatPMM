import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { formatMessage } from 'src/locales/intlHelper'

interface DeleteChatArchivedModalProps {
    open: boolean
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const DeleteChatArchivedModal: React.FC<DeleteChatArchivedModalProps> = ({ open, onClose, onCancel, onConfirm }) => {
    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            onCancel={onCancel}
            onConfirm={onConfirm}
            titulo={formatMessage('label.excluirChat')}
            conteudoAsReactNode={'Ao excluir este chat, caso haja compartilhamento, o link será revogado.'}
            confirmText={formatMessage('label.confirmar')}
            cancelText={formatMessage('label.cancelar')}
        />
    )
}

export default DeleteChatArchivedModal
