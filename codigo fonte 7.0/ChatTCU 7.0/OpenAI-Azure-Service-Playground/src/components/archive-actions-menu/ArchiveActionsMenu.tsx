import React, { useState } from 'react'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, Divider, Menu, MenuItem, Typography } from '@mui/material'
import IconButton from '@mui/material/IconButton'

import { IChat } from 'src/infrastructure/utils/types'
import DeleteChatArchivedModal from './components/delete-chat-archived-modal/DeleteChatArchivedModal'

import '../../assets/icons/style.css'

interface SideBarProps {
    chat: IChat
    handleDeleteChat
    onUnArchive: (item: IChat) => void
}

const ArchiveActionsMenu: React.FC<SideBarProps> = ({ chat, handleDeleteChat, onUnArchive }) => {
    const [anchorElItem, setAnchorElItem] = useState<HTMLElement | null>(null)
    const [isOpenModalDeleteChat, setIsOpenModalDeleteChat] = useState<boolean>(false)

    // ✅ NOVA LINHA: Detecta se qualquer menu/modal está aberto
    const isMenuOpen = Boolean(anchorElItem) || isOpenModalDeleteChat

    const handleClickItem = event => {
        event.stopPropagation()
        setAnchorElItem(event.currentTarget)
    }

    const handleCloseItem = event => {
        event.stopPropagation()
        setAnchorElItem(null)
    }

    const handleDeleteAndCloseModal = () => {
        if (chat) {
            handleDeleteChat(chat)
            setIsOpenModalDeleteChat(false) // Feche o modal após a exclusão
        }
    }
    const openModalDeletChat = () => {
        setIsOpenModalDeleteChat(true)
        setAnchorElItem(null)
    }

    const handleUnArchive = (chat: IChat) => {
        onUnArchive(chat)
        setAnchorElItem(null)
    }

    return (
        <Box className={`archive-actions ${isMenuOpen ? 'archive-actions--menu-open' : ''}`}>
            <IconButton
                size='small'
                onClick={handleClickItem}
                className='icon-more-vertical'
                style={{ fontSize: '15px' }}
            />
            <DeleteChatArchivedModal
                open={isOpenModalDeleteChat}
                onClose={() => setIsOpenModalDeleteChat(false)}
                onCancel={() => setIsOpenModalDeleteChat(false)}
                onConfirm={handleDeleteAndCloseModal}
            />
            <Menu
                className='sidebar__menu'
                anchorEl={anchorElItem}
                data-testid={'menu-button'}
                open={Boolean(anchorElItem)}
                onClose={handleCloseItem}>
                <MenuItem
                    onClick={() => handleUnArchive(chat)}
                    data-testid={`unarchive-button-${chat.id}`}
                    className='chat-actions__icone-deletar'>
                    <Box className='chat-actions__box-acoes'>
                        <span className='icon-archive' />
                        <Typography className='chat-actions__texto'>{formatMessage('label.desarquivar')}</Typography>
                    </Box>
                </MenuItem>
                <Divider variant='middle' />
                <MenuItem
                    onClick={() => openModalDeletChat()}
                    data-testid={`delete-button-${chat.id}`}
                    className='chat-actions__icone-deletar'>
                    <Box className='chat-actions__box-acoes'>
                        <span
                            className='icon-trash'
                            aria-hidden='true'
                        />
                        <Typography className='chat-actions__texto'>{formatMessage('label.excluir')}</Typography>
                    </Box>
                </MenuItem>
            </Menu>
        </Box>
    )
}

export default ArchiveActionsMenu
