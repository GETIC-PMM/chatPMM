import React, { useContext, useState } from 'react'

import { ListItemIcon } from '@mui/material'
import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import IconButton from '@mui/material/IconButton'
// import { Logout } from '@mui/icons-material'
import Menu from '@mui/material/Menu'
import MenuItem from '@mui/material/MenuItem'
import Tooltip from '@mui/material/Tooltip'

import { Environment, EnvironmentContext } from 'src/context/AppContext'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { logOut } from 'src/browser-auth'
import If from '../operator/if'

import './Header.scss'
import { formatUserName } from 'src/utils/FormatUserName'
import { useAvatar } from 'src/hooks/useAvatar'

interface IAvatarMenu {
    profile: IUserInfo
}

const AvatarMenu: React.FC<IAvatarMenu> = ({ profile }) => {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams
    const { avatar, isLoading, isError } = useAvatar()
    const [anchorElUser, setAnchorElUser] = useState(null)

    const executeLogOut = async () => {
        await logOut()
        handleCloseUserMenu()
    }

    const handleOpenUserMenu = event => {
        setAnchorElUser(event.currentTarget)
    }

    const handleCloseUserMenu = () => {
        setAnchorElUser(null)
    }

    return (
        <Box className='avatar-menu'>
            <Tooltip title={inTeams ? formatUserName(profile.name) : decodeURIComponent(profile.name)}>
                <IconButton
                    data-testid='iconButtonMenu'
                    onClick={handleOpenUserMenu}>
                    <If test={!isError}>
                        <Avatar src={!isLoading && avatar ? `data:image/png;base64,${avatar}` : undefined}>
                            {isLoading || !avatar ? profile.initialLetters : null}
                        </Avatar>
                    </If>
                    <If test={isError}>
                        <Avatar>{profile.initialLetters}</Avatar>
                    </If>
                </IconButton>
            </Tooltip>
            <If test={!inTeams}>
                <Menu
                    id='menu-appbar'
                    anchorEl={anchorElUser}
                    keepMounted
                    open={Boolean(anchorElUser)}
                    onClose={handleCloseUserMenu}>
                    <MenuItem
                        className='avatar-menu__icon'
                        data-testid='itemMenuSair'
                        onClick={() => executeLogOut()}>
                        <ListItemIcon>
                            <span className='icon-logout' />
                        </ListItemIcon>
                        Sair
                    </MenuItem>
                </Menu>
            </If>
        </Box>
    )
}

export default AvatarMenu
