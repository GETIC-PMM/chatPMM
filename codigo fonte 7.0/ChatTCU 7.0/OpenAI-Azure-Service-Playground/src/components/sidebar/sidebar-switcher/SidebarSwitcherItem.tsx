import React, { useRef } from 'react'
import { ContentType } from 'src/shared/types/content-type'

import { Box, Button, Tooltip, Typography, useMediaQuery } from '@mui/material'

import './SidebarSwitcher.scss'

interface ISidebarSwitcherItem {
    label: string
    contentType: ContentType
    icon: React.ReactNode
    className: string
    onContentTypeChange: (contentType: ContentType) => void
    isExpanded?: boolean
    isMenuClose?: boolean
    description?: string
}

const SidebarSwitcherItem: React.FC<ISidebarSwitcherItem> = ({
    className,
    label,
    contentType,
    icon,
    onContentTypeChange,
    isExpanded = true,
    isMenuClose,
    description
}) => {
    const isSmallScreen = useMediaQuery('(max-width:1366px)')
    const isCollapsed = isMenuClose || isSmallScreen

    const isDisabled = className.includes('disabled-item')

    // Ref para possível uso futuro
    const labelRef = useRef<HTMLSpanElement>(null)

    const tooltipTitle = description ? (
        <Box className='sidebar-switcher__popover'>
            <Typography
                component='div'
                className='sidebar-switcher__popover-title'>
                {label}
            </Typography>
            <Typography
                component='div'
                className='sidebar-switcher__popover-description'>
                {description}
            </Typography>
        </Box>
    ) : (
        label
    )

    return (
        <Tooltip
            title={tooltipTitle}
            placement='right-start'
            arrow
            slotProps={{
                tooltip: {
                    className: description ? 'sidebar-switcher__popover-tooltip' : undefined
                }
            }}>
            <span>
                <Box className='new-sidebar-switcher__button'>
                    <Button
                        disableElevation
                        fullWidth
                        className={`${className} sidebar-button`}
                        color='primary'
                        size='medium'
                        variant='text'
                        disabled={isDisabled}
                        onClick={() => {
                            onContentTypeChange(contentType)
                        }}
                        style={{
                            opacity: isDisabled ? 0.5 : 1
                        }}>
                        {icon}
                        {!isCollapsed && isExpanded && (
                            <span
                                className='sidebar-label'
                                ref={labelRef}>
                                {label}
                            </span>
                        )}
                    </Button>
                </Box>
            </span>
        </Tooltip>
    )
}

export default SidebarSwitcherItem
