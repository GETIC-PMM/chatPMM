import React, { useState, useEffect } from 'react'
import { v4 as uuid } from 'uuid'

import { Alert, Snackbar } from '@mui/material'

import './MessageToast.scss'

interface IMessageToastErrorProps {
    show: boolean
    initialMsg: any[]
    duration?: number | null
    onClose: () => void
    datatestid?: string
    index?: number
}

const MessageToastError: React.FC<IMessageToastErrorProps> = ({
    show = false,
    initialMsg,
    duration = null,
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

    const messageErrors = initialMsg.map(item => item.erro).join('\n')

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
            style={getSnackbarStyles()}
            autoHideDuration={duration ? duration * 1000 : null}>
            <Alert
                className='mensagem__erro'
                onClose={handleLocalClose}
                severity='error'
                variant='filled'
                sx={{ width: '100%' }}>
                {messageErrors.split('\n').map(line => (
                    <React.Fragment key={`error-${uuid()}`}>
                        {line}
                        <br />
                    </React.Fragment>
                ))}
            </Alert>
        </Snackbar>
    )
}

export default MessageToastError
