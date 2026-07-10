import React from 'react'
import { formatMessage } from 'src/locales/intlHelper'

import Box from '@mui/material/Box'
import IconButton from '@mui/material/IconButton'
import Tooltip from '@mui/material/Tooltip'

import { useThemeContext } from './context/ThemeContext'

import './DarkModeToggle.scss'

const DarkModeToggle: React.FC = () => {
    const { darkMode, toggleTheme } = useThemeContext()

    const tooltipText = darkMode ? formatMessage('label.modoClaro') : formatMessage('label.modoEscuro')

    const themeIcon = darkMode ? <span className='icon-sun' /> : <span className='icon-moon' />

    return (
        <Tooltip
            title={tooltipText}
            arrow>
            <Box component='span'>
                <IconButton
                    className='dark-mode__icon'
                    color='inherit'
                    onClick={toggleTheme}>
                    {themeIcon}
                </IconButton>
            </Box>
        </Tooltip>
    )
}

export default DarkModeToggle
