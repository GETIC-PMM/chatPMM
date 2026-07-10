import {
    Box,
    Dialog,
    DialogActions,
    DialogContent,
    DialogContentText,
    DialogTitle,
    Divider,
    IconButton
} from '@mui/material'
import { ButtonUnio } from 'src/design-system'

import './DialogGeneric.scss'
import React from 'react'

interface IDialogGenericoProps {
    open: boolean
    onClose: () => void
    titulo: string | React.ReactNode
    subtitulo?: string | React.ReactNode
    onConfirm?: () => void
    onCancel?: () => void
    onCustom?: () => void
    confirmText?: string
    cancelText?: string
    customText?: string
    isDisabled?: boolean
    conteudoAsReactNode?: string | React.ReactNode
    showCancelButton?: boolean
    showConfirmButton?: boolean
    showCustomButton?: boolean
    reacao?: 'LIKED' | 'DISLIKED'
    hideTitleDivider?: boolean
    confirmButton?: React.ReactNode
}

/**
 * Podemos passar essas opções no colorCancel e colorConfirm:
 *   ('primary' | 'secondary' | 'error' | 'info' | 'success' | 'warning' | undefined)
 */

/**
 * Podemos passar essas opções no sizeCancel e sizeConfirm:
 *   ('small' | 'large' | 'large')
 */

const DialogGeneric: React.FC<IDialogGenericoProps> = ({
    open,
    onClose,
    titulo,
    subtitulo,
    onConfirm,
    onCancel,
    onCustom,
    confirmText,
    cancelText,
    customText,
    isDisabled = false,
    conteudoAsReactNode = <></>,
    showCancelButton = true,
    showConfirmButton = true,
    showCustomButton = false,
    reacao,
    hideTitleDivider = false,
    confirmButton
}) => {
    return (
        <Dialog
            open={open}
            onClose={onClose}>
            <Box className='dialog__box-modal'>
                <Box className='dialog__container'>
                    <Box className='dialog__header'>
                        <Box className='dialog__header-texto'>
                            <Box className='dialog__header-titulo-box'>
                                {reacao && (
                                    <IconButton
                                        aria-label='Reação'
                                        disabled>
                                        <span className={reacao === 'LIKED' ? 'icon-thumbs-up' : 'icon-thumbs-down'} />
                                    </IconButton>
                                )}
                                <Box className='dialog__header-titulo'>
                                    <DialogTitle className='dialog__titulo'>{titulo}</DialogTitle>
                                    {subtitulo && (
                                        <DialogContentText className='dialog__subtitulo'>{subtitulo}</DialogContentText>
                                    )}
                                </Box>
                            </Box>
                            <IconButton
                                aria-label='Fechar'
                                onClick={onClose}>
                                <span className='icon-x' />
                            </IconButton>
                        </Box>
                    </Box>
                    {!hideTitleDivider && <Divider />}
                    {conteudoAsReactNode && (
                        <Box>
                            <DialogContent className='dialog__conteudo'>{conteudoAsReactNode}</DialogContent>
                        </Box>
                    )}
                    {(showCancelButton || showConfirmButton || showCustomButton) && <Divider />}
                    <DialogActions className='dialog__botao'>
                        {showCustomButton && (
                            <ButtonUnio
                                variant='outlined'
                                data-testid='custom-button'
                                disableElevation
                                onClick={onCustom}>
                                {customText}
                            </ButtonUnio>
                        )}
                        {showCancelButton && (
                            <ButtonUnio
                                variant='outlined'
                                data-testid='cancel-clear-all-button'
                                disableElevation
                                onClick={onCancel}>
                                {cancelText}
                            </ButtonUnio>
                        )}
                        {showConfirmButton &&
                            (confirmButton ? (
                                confirmButton
                            ) : (
                                <ButtonUnio
                                    variant='contained'
                                    data-testid='confirm-clear-all-button'
                                    disableElevation
                                    onClick={onConfirm}
                                    disabled={isDisabled}>
                                    {confirmText}
                                </ButtonUnio>
                            ))}
                    </DialogActions>
                </Box>
            </Box>
        </Dialog>
    )
}

export default DialogGeneric
