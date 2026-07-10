import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'

interface DeleteChatsSelectedModalProps {
    open: boolean
    selectedCount: number
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const DeleteChatsSelectedModal: React.FC<DeleteChatsSelectedModalProps> = ({
    open,
    selectedCount,
    onClose,
    onCancel,
    onConfirm
}) => {
    return (
        <DialogGeneric
            data-testid='delete-selected-modal'
            open={open}
            onClose={onClose}
            titulo={selectedCount === 1 ? 'Excluir chat selecionado' : 'Excluir chats selecionados'}
            conteudoAsReactNode={
                <>
                    {selectedCount === 1
                        ? 'Ao excluir o chat, caso haja compartilhamento, o link será revogado.'
                        : 'Ao excluir os chats, caso haja compartilhamento, os links serão revogados.'}
                </>
            }
            onCancel={onCancel}
            onConfirm={onConfirm}
            cancelText='Cancelar'
            confirmText='Confirmar'
        />
    )
}

export default DeleteChatsSelectedModal
