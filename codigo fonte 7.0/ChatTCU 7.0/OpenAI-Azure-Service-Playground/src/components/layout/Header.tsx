import { useNextStep } from 'nextstepjs'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { CssBaseline, IconButton, Tooltip, Badge } from '@mui/material'
import AppBar from '@mui/material/AppBar'
import Box from '@mui/material/Box'
import Link from '@mui/material/Link'
import Toolbar from '@mui/material/Toolbar'

import HelpCenterDashboard from '../sidebar/tickets/help-center/help-center-dashboard/HelpCenterDashboard'
import { IUserInfo } from '../../hooks/useUserInfo'
import { formatMessage } from '../../locales/intlHelper'
import DarkModeToggle from '../../DarkModeToggle'
import GenericDrawer from '../GenericDrawer/GenericDrawer'
import If from '../operator/if'
import HelpCenterDialog from './central-ajuda/HelpCenterDialog'
import AvatarMenu from './AvatarMenu'

import './Header.scss'

interface IHeaderProps {
    profile: IUserInfo
    onClickShowSidebar: (isToggleSidebarClick?: any) => void
}

const Header: React.FC<IHeaderProps> = ({ profile, onClickShowSidebar }) => {
    const navigate = useNavigate()
    const { startNextStep, isNextStepVisible } = useNextStep()
    const [openHelpCenter, setOpenHelpCenter] = useState(false)
    const [openHelpCenterDrawer, setOpenHelpCenterDrawer] = useState(false)

    const [showBadge, setShowBadge] = useState(() => {
        const stored = localStorage.getItem('showBadge')
        if (!stored || stored === 'undefined') {
            return true
        }
        try {
            return JSON.parse(stored)
        } catch (error) {
            console.warn('Erro ao parsear showBadge do localStorage:', error)
            return true
        }
    })

    const isAdmin = profile?.perfilDashboard ?? false

    const handleNotificationClick = () => {
        if (isNextStepVisible) return
        setShowBadge(false)
        localStorage.setItem('showBadge', JSON.stringify(false))
        navigate('/novidades')
    }

    const handleOpenHelpCenter = () => {
        if (isNextStepVisible) return
        setOpenHelpCenter(true)
    }

    const handleOpenHelpCenterDrawer = () => {
        if (isNextStepVisible) return
        setOpenHelpCenterDrawer(true)
    }

    const handleHelpCenterClose = () => {
        setOpenHelpCenter(false)
    }

    const handleHelpCenterDrawerClose = () => {
        setOpenHelpCenterDrawer(false)
    }

    const handleStartTour = () => {
        setOpenHelpCenter(false)
        setOpenHelpCenterDrawer(false)
        navigate('/')
        startNextStep('welcomeTour')
    }

    return (
        <>
            <CssBaseline />
            <AppBar
                color='default'
                className={'header'}
                position='fixed'
                sx={{ zIndex: theme => theme.zIndex.drawer + 1 }}>
                <Toolbar
                    disableGutters
                    className='header__itens'>
                    <Box
                        className='header__item-left'
                        sx={{ paddingLeft: '16px' }}>
                        <Link
                            href='/'
                            className='logo'>
                            <Box className='logo' />
                        </Link>
                        <IconButton
                            data-testid='menu-button'
                            aria-controls='menu-appbar'
                            aria-haspopup='true'
                            aria-label='account of current user'
                            color='inherit'
                            size='medium'
                            onClick={() => onClickShowSidebar(true)}
                            sx={{ display: { md: 'none' } }}>
                            <span
                                className='icon-sidebar'
                                aria-label='iconemenu'
                                style={{ fontSize: 18 }}
                            />
                        </IconButton>
                    </Box>
                    <Box className='header__dark-login'>
                        <DarkModeToggle />

                        <If test={profile?.perfilDev}>
                            <Tooltip
                                title='Tutorial do ChatTCU'
                                arrow>
                                <IconButton
                                    aria-label='Iniciar tutorial'
                                    className='button-icon-info'
                                    onClick={handleStartTour}
                                    data-testid='tour-button'>
                                    <span className='icon-onboarding-tour' />
                                </IconButton>
                            </Tooltip>
                        </If>
                        <Tooltip
                            title={formatMessage('label.faleConosco')}
                            arrow>
                            <IconButton
                                aria-label={formatMessage('label.centralAjuda')}
                                onClick={handleOpenHelpCenter}>
                                <span className='icon-contact-us' />
                            </IconButton>
                        </Tooltip>

                        <If test={isAdmin}>
                            <Tooltip
                                title='Dashboard'
                                arrow>
                                <IconButton
                                    aria-label='Dashboard Admin'
                                    className='button-icon-dashboard'
                                    onClick={handleOpenHelpCenterDrawer}>
                                    <span className='icon-dashboard' />
                                </IconButton>
                            </Tooltip>
                        </If>

                        <Tooltip
                            title={formatMessage('label.novidades')}
                            arrow>
                            <Badge
                                className='header__notification'
                                variant='dot'
                                invisible={!showBadge}>
                                <IconButton
                                    aria-label={formatMessage('label.novidades')}
                                    onClick={handleNotificationClick}>
                                    <span className='icon-bell' />
                                </IconButton>
                            </Badge>
                        </Tooltip>
                        <Box>
                            <AvatarMenu profile={profile} />
                        </Box>
                    </Box>
                </Toolbar>
            </AppBar>

            <HelpCenterDialog
                open={openHelpCenter}
                onClose={handleHelpCenterClose}
            />

            <GenericDrawer
                open={openHelpCenterDrawer}
                onClose={handleHelpCenterDrawerClose}
                title='Dashboard do Fale Conosco'
                width='90%'>
                <HelpCenterDashboard profile={profile} />
            </GenericDrawer>
        </>
    )
}

export default Header
