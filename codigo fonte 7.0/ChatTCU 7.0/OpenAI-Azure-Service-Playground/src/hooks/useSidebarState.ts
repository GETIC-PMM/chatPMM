import { useState } from 'react'
import { useMediaQuery, useTheme } from '@mui/material'

const DEFAULT_DRAWER_WIDTH = 355
const LARGE_DRAWER_WIDTH = 530

export interface UseSidebarStateReturn {
    isShowSidebar: boolean
    isShowDesktopSidebar: boolean
    isMenuClose: boolean
    isTelaMedia: boolean
    drawerWidth: number
    currentDrawerWidth: number
    handleMenuButtonClick: () => void
    handleClikShowSidebar: () => void
    handleClickShowSidebarOrTabSwitcher: (showSidebar: boolean) => void
}

export function useSidebarState(): UseSidebarStateReturn {
    const [isShowSidebar, setIsShowSidebar] = useState(false)
    const [isShowDesktopSidebar, setIsShowDesktopSidebar] = useState(true)
    const [isMenuClose, setIsMenuClose] = useState(false)

    const theme = useTheme()
    const isTelaMedia = useMediaQuery(theme.breakpoints.down('md'))
    const isTelaGrande = useMediaQuery('(min-width:1367px)')

    const drawerWidth = isTelaGrande ? LARGE_DRAWER_WIDTH : DEFAULT_DRAWER_WIDTH

    const currentDrawerWidth = (() => {
        if (isShowDesktopSidebar) return drawerWidth
        if (!isMenuClose) return 550
        return 70
    })()

    const handleMenuButtonClick = () => {
        if (isTelaMedia) {
            setIsShowSidebar(prev => !prev)
        } else {
            setIsShowDesktopSidebar(prev => !prev)
            setIsMenuClose(prev => !prev)
        }
    }

    const handleClikShowSidebar = () => {
        if (isTelaMedia) {
            setIsShowSidebar(false)
        }
    }

    const handleClickShowSidebarOrTabSwitcher = (showSidebar: boolean) => {
        if (isTelaMedia) {
            setIsShowSidebar(showSidebar)
        } else {
            setIsShowDesktopSidebar(showSidebar)
            setIsMenuClose(!showSidebar)
        }
    }

    return {
        isShowSidebar,
        isShowDesktopSidebar,
        isMenuClose,
        isTelaMedia,
        drawerWidth,
        currentDrawerWidth,
        handleMenuButtonClick,
        handleClikShowSidebar,
        handleClickShowSidebarOrTabSwitcher
    }
}
