import React, { useState, useEffect } from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'

import { Alert, IconButton, Snackbar, Box } from '@mui/material'

import './MessageToast.scss'

export interface IMessageToastDownloadProps {
    show: boolean
    message: string
    onClose?: () => void
    datatestid?: string
    index?: number
}

const MessageToastDownload: React.FC<IMessageToastDownloadProps> = ({
    show = false,
    message,
    onClose,
    datatestid,
    index = 0
}) => {
    // Estado local para controlar a visibilidade
    const [isVisible, setIsVisible] = useState(show)

    // Sincronizar estado local com prop externa
    useEffect(() => {
        setIsVisible(show)
    }, [show])

    // Lidar com o fechamento localmente primeiro
    const handleLocalClose = (event?: React.SyntheticEvent | Event) => {
        // Prevent event bubbling
        if (event) {
            event.stopPropagation()
        }

        // Primeiro, esconder o toast
        setIsVisible(false)

        // Depois de um pequeno delay, chamar o callback externo uma única vez
        const timeoutId = setTimeout(() => {
            if (onClose) {
                onClose()
            }
        }, 100)

        return () => clearTimeout(timeoutId)
    }

    const action = (
        <IconButton
            data-testid='btn-close-download-message'
            color='inherit'
            size='small'
            aria-label='close'
            onClick={handleLocalClose}>
            <span className='icon-x' />
        </IconButton>
    )

    // Calcular posição escalonada para empilhamento
    const offsetY = index * 80

    // Determinar CSS de posição para o componente Snackbar
    const getSnackbarStyles = () => {
        const styles: React.CSSProperties = {}
        // Usar escalonamento vertical para evitar sobreposição
        styles.marginTop = `${offsetY}px`
        return styles
    }

    return (
        <Snackbar
            open={isVisible}
            onClose={handleLocalClose}
            data-testid={datatestid}
            style={getSnackbarStyles()}>
            <Alert
                className='mensagem__info-container'
                severity='info'
                variant='filled'
                action={action}
                onClose={handleLocalClose}
                sx={{ width: '100%' }}>
                <Box style={{ textAlign: 'center', padding: '16px' }}>
                    <SimpleLoading />
                    {message}
                </Box>
            </Alert>
        </Snackbar>
    )
}

export default MessageToastDownload
