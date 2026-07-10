import React from 'react'
import { Box } from '@mui/material'
import { NAV_ITEMS } from './Novidades.constants'
//interface
interface FloatingNavProps {
    activeSection: string
    onNavigate: (sectionId: string) => void
}

const FloatingNav: React.FC<FloatingNavProps> = ({ activeSection, onNavigate }) => (
    <Box className='novidades-page__floating-nav'>
        <nav className='novidades-page__nav-menu'>
            {NAV_ITEMS.map(item => (
                <button
                    key={item.section}
                    className={`novidades-page__nav-item ${
                        activeSection === item.section ? 'novidades-page__nav-item--active' : ''
                    }`}
                    onClick={() => onNavigate(item.section)}
                    title={item.title}>
                    <span className={item.icon} />
                </button>
            ))}
        </nav>
    </Box>
)

export default FloatingNav
