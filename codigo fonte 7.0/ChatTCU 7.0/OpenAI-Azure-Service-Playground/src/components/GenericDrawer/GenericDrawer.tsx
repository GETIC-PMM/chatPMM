import React from 'react'
import { Box, Drawer, IconButton, Typography } from '@mui/material'
import './GenericDrawer.scss'

interface GenericDrawerProps {
    open: boolean
    onClose: () => void
    title: string
    children: React.ReactNode
    className?: string
    width?: string // 👈 ADICIONAR esta prop
}

const GenericDrawer: React.FC<GenericDrawerProps> = ({
    open,
    onClose,
    title,
    children,
    className = '',
    width = '450px' // 👈 Valor padrão
}) => {
    return (
        <Drawer
            anchor='right'
            open={open}
            onClose={onClose}
            className={`prompt-library-drawer ${className}`}
            sx={{
                '& .MuiDrawer-paper': {
                    width: width,
                    maxWidth: '100vw'
                }
            }}>
            <Box className='prompt-library-drawer__container'>
                <Box className='prompt-library-drawer__header'>
                    <Typography className='prompt-library-drawer__title'>{title}</Typography>
                    <IconButton
                        onClick={onClose}
                        className='prompt-library-drawer__close-button'
                        aria-label='Fechar drawer'>
                        <span className='icon-x' />
                    </IconButton>
                </Box>
                <Box className='prompt-library-drawer__content'>{children}</Box>
            </Box>
        </Drawer>
    )
}

export default GenericDrawer
