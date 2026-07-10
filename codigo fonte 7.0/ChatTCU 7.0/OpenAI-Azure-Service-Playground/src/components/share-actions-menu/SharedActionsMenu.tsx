import { useState } from 'react'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, Divider, Menu, MenuItem, Typography } from '@mui/material'
import IconButton from '@mui/material/IconButton'

import { ISharedChat } from '../../infrastructure/utils/types'
import { useAlert } from '../../context/AlertContext'
import { handleCopyLink } from '../sidebar/sharing/ClipBoardUtils'

import '../../assets/icons/style.css'

export enum SharedActionMenuType {
    SENT = 'sent',
    RECEIVED = 'received'
}

interface SideBarProps {
    item: ISharedChat
    onDeleteItem: (item: ISharedChat) => void
    type: SharedActionMenuType
}

const SharedActionsMenu: React.FC<SideBarProps> = ({ type, item, onDeleteItem }) => {
    const [anchorElItem, setAnchorElItem] = useState(null)
    const { handleAlert } = useAlert()

    // ✅ NOVA LINHA: Detecta se qualquer menu/modal está aberto
    const isMenuOpen = Boolean(anchorElItem)

    const handleClickItem = event => {
        event.stopPropagation()
        setAnchorElItem(event.currentTarget)
    }

    const handleCloseItem = event => {
        event.stopPropagation()
        setAnchorElItem(null)
    }

    const handleCopy = (event: React.MouseEvent<HTMLElement>) => {
        event.stopPropagation() // Evita que o clique no ícone afete o clique no chat
        handleCopyLink(item.id, handleAlert)
        handleCloseItem(event)
    }

    return (
        // <Box>
        <Box className={`shared-actions ${isMenuOpen ? 'shared-actions--menu-open' : ''}`}>
            <IconButton
                size='small'
                data-testid='more-button'
                onClick={handleClickItem}
                className='icon-more-vertical'
                style={{ fontSize: '15px' }}
            />
            <Menu
                anchorEl={anchorElItem}
                open={Boolean(anchorElItem)}
                onClose={handleCloseItem}>
                {type === SharedActionMenuType.SENT && (
                    <MenuItem onClick={handleCopy}>
                        <Box
                            className='chat-actions__box-acoes'
                            data-testid='item-teste-button'
                            color='secondary'>
                            <span className='icon-copy' />
                            <Typography>{formatMessage('label.copiarLink')}</Typography>
                        </Box>
                    </MenuItem>
                )}
                <Divider variant='middle' />
                <MenuItem onClick={handleCloseItem}>
                    <Box
                        className='chat-actions__box-acoes'
                        data-testid='item-teste-button'
                        color='secondary'
                        onClick={() => onDeleteItem(item)}>
                        <span className='icon-link' />
                        {type === SharedActionMenuType.SENT ? (
                            <Typography>{formatMessage('label.revogarLink')}</Typography>
                        ) : (
                            <Typography>Excluir chat recebido</Typography>
                        )}
                    </Box>
                </MenuItem>
            </Menu>
        </Box>
    )
}

export default SharedActionsMenu
