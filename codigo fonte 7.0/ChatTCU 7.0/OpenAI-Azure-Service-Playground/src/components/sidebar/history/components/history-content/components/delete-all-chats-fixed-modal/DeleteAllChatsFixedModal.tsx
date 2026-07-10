import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'

interface DeleteAllChatsFixedModalProps {
    open: boolean
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const DeleteAllChatsFixedModal: React.FC<DeleteAllChatsFixedModalProps> = ({ open, onClose, onCancel, onConfirm }) => {
    return (
        <DialogGeneric
            data-testid='delete-fixed-modal'
            open={open}
            onClose={onClose}
            titulo='Excluir todos os chats favoritos'
            conteudoAsReactNode=' Ao excluir todos os chats, caso haja compartilhamento, os links serão revogados.'
            icone='icon-trash'
            onCancel={onCancel}
            onConfirm={onConfirm}
            cancelText='Cancelar'
            confirmText='Confirmar'
        />
    )
}

export default DeleteAllChatsFixedModal
