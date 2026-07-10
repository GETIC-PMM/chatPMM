import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'

interface DeleteAllChatsRecentModalProps {
    open: boolean
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const DeleteAllChatsRecentModal: React.FC<DeleteAllChatsRecentModalProps> = ({
    open,
    onClose,
    onCancel,
    onConfirm
}) => {
    return (
        <DialogGeneric
            data-testid='delete-recent-modal'
            open={open}
            onClose={onClose}
            titulo='Excluir todos os chats recentes'
            conteudoAsReactNode={
                <>
                    Tem certeza que deseja excluir todos os chats?
                    <br />
                    <br />
                    Ao excluir todos os chats, caso haja compartilhamento, os links serão revogados.
                </>
            }
            icone='icon-trash'
            onCancel={onCancel}
            onConfirm={onConfirm}
            cancelText='Cancelar'
            confirmText='Confirmar'
        />
    )
}

export default DeleteAllChatsRecentModal
