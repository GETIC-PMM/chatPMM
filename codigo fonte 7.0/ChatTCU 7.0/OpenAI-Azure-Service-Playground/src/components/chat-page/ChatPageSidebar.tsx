import React from 'react'
import { Drawer, IconButton, Tooltip, useTheme } from '@mui/material'
import If from '../operator/if'
import NewSidebar from '../sidebar/NewSidebar'
import { IChat, ISharedChat } from '../../infrastructure/utils/types'
import { AgentModel } from '../../shared/interfaces/AgentModel'
import { ISelectedFiles } from '../../shared/interfaces/SelectedFiles'
import { IUserInfo } from '../../hooks/useUserInfo'

interface ChatPageSidebarProps {
    // sidebar state (useSidebarState)
    isShowSidebar: boolean
    isShowDesktopSidebar: boolean
    isMenuClose: boolean
    isTelaMedia: boolean
    drawerWidth: number
    currentDrawerWidth: number
    handleMenuButtonClick: () => void
    handleClikShowSidebar: () => void
    handleClickShowSidebarOrTabSwitcher: (show: boolean) => void
    // NewSidebar props (espelho exato de INewSidebar exceto isShow, isMobile, hideSidebar, hasMoreChats, onClickShowSidebar, isMenuClose)
    profile: IUserInfo
    chatsHistory: IChat[]
    isLoading: boolean
    isSuccess: boolean
    isFetching: boolean
    activeChat: IChat | null
    setActiveChat: any
    onChatClick: (chat: IChat | null, newChat?: boolean) => void
    updateChatHistory: React.Dispatch<React.SetStateAction<IChat[]>>
    updatedFoldersFromChipsActions: any[]
    filesSelected: ISelectedFiles[]
    setFilesSelected: React.Dispatch<React.SetStateAction<ISelectedFiles[]>>
    onSharedChatSelect: (sharedChat: ISharedChat) => void
    onUnArchiveChat: (chat: IChat | null) => void
    isArchive: boolean
    isAgentSelectionEnabled: boolean
    setSelectedAgent: any
    selectedAgent: AgentModel | undefined
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
    setToClearImages: React.Dispatch<React.SetStateAction<boolean>>
    setToClearLLMSettings: React.Dispatch<React.SetStateAction<boolean>>
    handleDefaultNavigation: () => void
}

const ChatPageSidebar: React.FC<ChatPageSidebarProps> = ({
    isShowSidebar,
    isShowDesktopSidebar,
    isMenuClose,
    isTelaMedia,
    drawerWidth,
    currentDrawerWidth,
    handleMenuButtonClick,
    handleClikShowSidebar,
    handleClickShowSidebarOrTabSwitcher,
    ...sidebarProps
}) => {
    const theme = useTheme()

    const sidebarContent = (
        <NewSidebar
            isShow={isShowSidebar || !isTelaMedia}
            isMobile={isTelaMedia}
            hideSidebar={handleClikShowSidebar}
            hasMoreChats={true}
            onClickShowSidebar={handleClickShowSidebarOrTabSwitcher}
            isMenuClose={isMenuClose}
            {...sidebarProps}
        />
    )

    return (
        <>
            <Drawer
                variant='temporary'
                data-testid='drawer-temporary'
                open={isShowSidebar}
                onClose={handleClikShowSidebar}
                ModalProps={{ keepMounted: true }}
                className='chat-page__drawer-temporary'
                sx={{ '& .MuiDrawer-paper': { width: drawerWidth } }}>
                {sidebarContent}
            </Drawer>

            <If test={!isTelaMedia}>
                <Drawer
                    variant='permanent'
                    data-testid='drawer-permanent'
                    open={isShowDesktopSidebar}
                    className='chat-page__drawer-permanent'
                    sx={{ '& .MuiDrawer-paper': { width: currentDrawerWidth } }}
                    PaperProps={{
                        sx: {
                            position: 'fixed',
                            top: theme.mixins.toolbar.minHeight,
                            overflow: 'auto',
                            borderRight: '1px solid',
                            borderColor: 'divider'
                        }
                    }}>
                    {sidebarContent}
                </Drawer>
            </If>

            <If test={!isTelaMedia}>
                <Tooltip
                    title={isMenuClose ? 'Abrir menu' : 'Fechar menu'}
                    placement='right'
                    arrow>
                    <IconButton
                        data-testid='sidebar-toggle'
                        className='chat-page__sidebar-toggle'
                        onClick={handleMenuButtonClick}
                        size='small'
                        sx={{
                            position: 'fixed',
                            left: `${currentDrawerWidth}px`,
                            top: `calc(${theme.mixins.toolbar.minHeight}px + 35px)`,
                            zIndex: theme.zIndex.drawer - 1
                        }}>
                        <span className='icon-sidebar' />
                    </IconButton>
                </Tooltip>
            </If>
        </>
    )
}

export default ChatPageSidebar
