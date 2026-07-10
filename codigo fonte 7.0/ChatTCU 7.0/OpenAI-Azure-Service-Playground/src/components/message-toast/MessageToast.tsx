import React, { useEffect, useState } from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'

import { Alert, AlertColor, AlertTitle, IconButton, Snackbar, SnackbarOrigin } from '@mui/material'

import If from '../operator/if'

import './MessageToast.scss'

export interface IMessageToastProps {
    id?: string
    show: boolean
    msg: string | React.ReactNode
    severity?: AlertColor
    variant?: 'outlined' | 'filled' | 'standard'
    title?: string
    duration?: number
    onClose?: () => void
    datatestid?: string
    position?: SnackbarOrigin
    index?: number
    isLoading?: boolean
}

const iconSuccess = <span className='icon-ok-chek-circle' />

const iconInfo = <span className='icon-info' />

const iconWarning = <span className='icon-alert-triangle' />

const iconError = <span className='icon-alert-circle' />

const MessageToast: React.FC<IMessageToastProps> = ({
    id,
    show = true,
    msg = 'Erro',
    severity,
    variant = 'filled',
    title,
    duration = null,
    onClose,
    datatestid,
    position = { vertical: 'top', horizontal: 'center' },
    index = 0,
    isLoading = false
}) => {
    const [isVisible, setIsVisible] = useState(show)

    useEffect(() => {
        setIsVisible(show)
    }, [show])

    const handleLocalClose = (event?: React.SyntheticEvent | Event) => {
        event?.stopPropagation()
        setIsVisible(false)
        setTimeout(() => {
            onClose?.()
        }, 100)
    }

    const alertClass =
        'mensagem__container' +
        (severity === 'error' ? ' mensagem__erro' : '') +
        (severity === 'success' ? ' mensagem__sucesso' : '') +
        (severity === 'info' ? ' mensagem__info' : '') +
        (severity === 'warning' ? ' mensagem__warning' : '')

    const getIcon = () => {
        if (severity === 'info') return iconInfo
        if (severity === 'warning') return iconWarning
        if (severity === 'success') return iconSuccess
        if (severity === 'error') return iconError
        return undefined
    }

    const getIconOrLoading = () => {
        if (isLoading) {
            return <SimpleLoading />
        }
        return getIcon()
    }

    const getAutoHideDuration = () => {
        if (isLoading) return null
        if (duration) return duration * 1000
        return null
    }

    const TOAST_HEIGHT_PLUS_GAP = 48
    const INITIAL_TOP_OFFSET = 0
    const offsetY = INITIAL_TOP_OFFSET + index * TOAST_HEIGHT_PLUS_GAP

    const snackbarStyle: React.CSSProperties = {
        marginTop: `${offsetY}px`
    }

    return (
        <If test={severity}>
            <Snackbar
                id={id}
                open={isVisible}
                onClose={handleLocalClose}
                data-testid={datatestid}
                autoHideDuration={getAutoHideDuration()}
                className='mensagem'
                anchorOrigin={position}
                style={snackbarStyle}>
                <Alert
                    className={alertClass}
                    variant={variant}
                    icon={getIconOrLoading()}
                    severity={severity}
                    action={
                        <IconButton
                            data-testid='close-button-toast'
                            aria-label='Fechar'
                            onClick={handleLocalClose}>
                            <span className='icon-x' />
                        </IconButton>
                    }>
                    <If test={title}>
                        <AlertTitle>{title}</AlertTitle>
                    </If>
                    {msg}
                </Alert>
            </Snackbar>
        </If>
    )
}

export default MessageToast
