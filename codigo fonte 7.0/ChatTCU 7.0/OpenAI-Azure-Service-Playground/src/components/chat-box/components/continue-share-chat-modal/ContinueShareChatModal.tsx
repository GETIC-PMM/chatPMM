import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'

import { Box } from '@mui/material'

interface ContinueShareChatModalProps {
    open: boolean
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const ContinueShareChatModal: React.FC<ContinueShareChatModalProps> = ({ open, onClose, onCancel, onConfirm }) => {
    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            titulo={'Continuar Chat Compartilhado ?'}
            conteudoAsReactNode={
                <Box>Este chat foi compartilhado com você. Ao continuar, ele será adicionado à sua lista de chats.</Box>
            }
            onCancel={onCancel}
            onConfirm={onConfirm}
            cancelText='Cancelar'
            confirmText='Confirmar'
        />
    )
}

export default ContinueShareChatModal
