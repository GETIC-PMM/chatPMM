import { DialogContentText } from '@mui/material'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { formatMessage } from 'src/locales/intlHelper'
import { capitalizeFirstLetter } from 'src/shared/utils/Text'

interface DeleteFolderModalProps {
    open: boolean
    folder: any
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const DeleteFolderModal: React.FC<DeleteFolderModalProps> = ({ open, folder, onClose, onCancel, onConfirm }) => {
    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            onCancel={onCancel}
            onConfirm={onConfirm}
            titulo={formatMessage('label.excluirpasta')}
            conteudoAsReactNode={
                <DialogContentText
                    id='alert-dialog-description'
                    className='dialog__conteudo'>
                    Deseja excluir a pasta <b>&apos;{capitalizeFirstLetter(folder.nome)}&apos;</b>?
                </DialogContentText>
            }
            confirmText={formatMessage('label.confirmar')}
            cancelText={formatMessage('label.cancelar')}
        />
    )
}

export default DeleteFolderModal
