import { useState } from 'react'

import { formatMessage } from 'src/locales/intlHelper'

import { Box, Divider, Menu, MenuItem, Typography } from '@mui/material'
import IconButton from '@mui/material/IconButton'

import { IChat } from '../../infrastructure/utils/types'
import { IUserInfo } from '../../hooks/useUserInfo'
import DeleteChatModal from './components/delete-chat-modal/DeleteChatModal'
import EditChatModal from '../edit-chat-modal/EditChatModal'
import If from '../operator/if'

import './ChatActionsMenu.scss'
import '../../assets/icons/style.css'

interface SideBarProps {
    profile: IUserInfo
    chat: IChat | null
    handleFixOnTop: (chat: IChat) => void
    handleArchiveChat: (chat: IChat) => void
    handleStartShareChat: (chat: IChat) => void
    handleEditChat: (chat: IChat) => void
    handleDeleteChat: (chat: IChat) => void
    handleInputChange: (chatId: string, newTitle: string) => void
    isPinned: boolean
}

const ChatActionsMenu: React.FC<SideBarProps> = ({
    profile,
    chat,
    handleFixOnTop,
    handleArchiveChat,
    handleStartShareChat,
    handleInputChange,
    handleEditChat,
    handleDeleteChat,
    isPinned
}) => {
    const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null)
    const [isOpenModalEditChat, setIsOpenModalEditChat] = useState<boolean>(false)
    const [isOpenModalDeleteChat, setIsOpenModalDeleteChat] = useState<boolean>(false)

    // ✅ NOVA LINHA: Detecta se qualquer menu/modal está aberto
    const isMenuOpen = Boolean(anchorEl) || isOpenModalEditChat || isOpenModalDeleteChat

    const handleMenuClick = (event: React.MouseEvent<HTMLElement>) => {
        setAnchorEl(event.currentTarget)
    }

    const handleMenuClose = () => {
        setAnchorEl(null)
    }

    const handleShareClick = () => {
        handleStartShareChat(chat!)
        setAnchorEl(null)
    }

    const openModalEditChat = () => {
        setIsOpenModalEditChat(true)
        setAnchorEl(null)
    }

    const openModalDeletChat = () => {
        setIsOpenModalDeleteChat(true)
        setAnchorEl(null)
    }

    const handleDeleteAndCloseModal = () => {
        if (chat) {
            handleDeleteChat(chat)
            setIsOpenModalDeleteChat(false)
        }
    }

    const handlePinUnpin = (chat: IChat) => {
        handleFixOnTop(chat)
        setAnchorEl(null)
    }

    const handleArchive = (chat: IChat) => {
        handleArchiveChat(chat)
        setAnchorEl(null)
    }

    if (!chat) {
        return null
    }

    return (
        <div className={`chat-actions ${isMenuOpen ? 'chat-actions--menu-open' : ''}`}>
            <IconButton
                size='small'
                aria-controls={`menu-${chat.id}`}
                aria-haspopup='true'
                onClick={handleMenuClick}
                data-testid={`menu-button-${chat.id}`}>
                <span
                    className='icon-more-vertical'
                    style={{ fontSize: '15px' }}
                />
            </IconButton>
            <EditChatModal
                openModalEditChat={isOpenModalEditChat}
                chat={chat}
                handleOpenModal={setIsOpenModalEditChat}
                handleEditChat={handleEditChat}
                //handleInputChange={handleInputChange}
            />
            <DeleteChatModal
                open={isOpenModalDeleteChat}
                onClose={() => setIsOpenModalDeleteChat(false)}
                onCancel={() => setIsOpenModalDeleteChat(false)}
                onConfirm={handleDeleteAndCloseModal}
            />
            <Menu
                className='chat-actions__menu'
                id={`menu-${chat.id}`}
                anchorEl={anchorEl}
                keepMounted
                open={Boolean(anchorEl)}
                onClose={handleMenuClose}>
                <If test={isPinned}>
                    <MenuItem
                        onClick={() => handlePinUnpin(chat)}
                        data-testid={`unpin-button-actions-${chat.id}`}
                        className='chat-actions__icone-desfixar'>
                        <Box className='chat-actions__box-acoes'>
                            <span
                                className='icon-pin-off'
                                key={chat.id}
                                aria-hidden='true'
                            />
                            <Typography className='chat-actions__texto'>
                                {formatMessage('label.desfavoritar')}
                            </Typography>
                        </Box>
                    </MenuItem>
                    <Divider variant='middle' />
                </If>
                <If test={!isPinned}>
                    <MenuItem
                        onClick={() => handlePinUnpin(chat)}
                        data-testid={`pin-button-${chat.id}`}
                        className='icone-fixar'>
                        <Box className='chat-actions__box-acoes'>
                            <span
                                className='icon-pin'
                                key={chat.id}
                                aria-hidden='true'
                            />
                            <Typography className='chat-actions__texto'>{formatMessage('label.favoritar')}</Typography>
                        </Box>
                    </MenuItem>
                    <Divider variant='middle' />
                </If>
                <MenuItem
                    onClick={() => openModalEditChat()}
                    data-testid={`edit-button-${chat.id}`}
                    className='chat-actions__icone-editar'>
                    <Box className='chat-actions__box-acoes'>
                        <span className='icon-edit' />
                        <Typography className='chat-actions__texto'>{formatMessage('label.renomear')}</Typography>
                    </Box>
                </MenuItem>
                <If test={!chat?.id_agente || profile.perfilDev}>
                    <Divider
                        key='divider-share'
                        variant='middle'
                        className='divider-acoes'
                    />
                    <MenuItem
                        key='share-chat'
                        onClick={handleShareClick}
                        data-testid={`share-chat-button-${chat.id}`}
                        className='chat-actions__icone-share-chat'>
                        <Box className='chat-actions__box-acoes'>
                            <span className='icon-share' />
                            <Typography className='chat-actions__texto'>
                                {formatMessage('label.compartilharChat')}
                            </Typography>
                        </Box>
                    </MenuItem>
                </If>
                <Divider
                    key='divider-archive'
                    variant='middle'
                    className='divider-acoes'
                />
                <MenuItem
                    key='archive-chat'
                    onClick={() => handleArchive(chat)}
                    data-testid={`archive-chat-button-${chat.id}`}
                    className='chat-actions__icone-share-chat'>
                    <Box className='chat-actions__box-acoes'>
                        <span className='icon-archive' />
                        <Typography className='chat-actions__texto'>{formatMessage('label.arquivar')}</Typography>
                    </Box>
                </MenuItem>
                <Divider
                    variant='middle'
                    className='divider-acoes'
                />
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
        </div>
    )
}

export default ChatActionsMenu
