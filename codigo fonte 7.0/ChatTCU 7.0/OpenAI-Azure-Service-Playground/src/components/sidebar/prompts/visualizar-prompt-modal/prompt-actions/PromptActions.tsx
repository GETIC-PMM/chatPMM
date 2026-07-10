import React, { useState } from 'react'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { IPrompt } from 'src/infrastructure/utils/types'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, IconButton } from '@mui/material'
import Tooltip from '@mui/material/Tooltip'

import './PromptActions.scss'

interface PromptActionsProps {
    onEdit?: () => void
    onCloneForEdit?: () => void
    onClone?: () => void
    onCopy?: (event: React.MouseEvent<HTMLButtonElement, MouseEvent>) => void
    onFavoritar?: () => void
    prompt: IPrompt
    profile?: IUserInfo
    isCloning?: boolean
}

const PromptActions: React.FC<PromptActionsProps> = ({
    onEdit,
    onCloneForEdit,
    onClone,
    onCopy,
    onFavoritar,
    prompt,
    profile,
    isCloning = false
}) => {
    const [isCopied, setIsCopied] = useState(false)
    const isAuthor = prompt.authorId?.toLowerCase() === profile?.login.split('@')[0].toLowerCase()

    const handleCopyClick = (event: React.MouseEvent<HTMLButtonElement, MouseEvent>) => {
        setIsCopied(true)
        onCopy?.(event)
    }

    const handleAnimationEnd = (event: React.AnimationEvent<HTMLButtonElement>) => {
        if (event.animationName === 'copyBounce') {
            setIsCopied(false)
        }
    }

    return (
        <Box className='prompt-actions'>
            {isAuthor && (
                <Tooltip title={formatMessage('label.editar')}>
                    <IconButton
                        aria-label='Editar'
                        onClick={onEdit}
                        size='small'>
                        <span className='icon-edit' />
                    </IconButton>
                </Tooltip>
            )}

            {onCloneForEdit && (
                <Tooltip title='Clonar e Editar'>
                    <IconButton
                        aria-label='Clonar e Editar'
                        onClick={onCloneForEdit}
                        disabled={isCloning}
                        size='small'>
                        <span className='icon-edit-clone' />
                    </IconButton>
                </Tooltip>
            )}

            {onClone && (
                <Tooltip title='Clonar'>
                    <IconButton
                        aria-label='Clonar'
                        onClick={onClone}
                        size='small'>
                        <span className='icon-clone' />
                    </IconButton>
                </Tooltip>
            )}

            <Tooltip title={isCopied ? 'Copiado!' : formatMessage('label.copiar')}>
                <span>
                    <IconButton
                        onClick={handleCopyClick}
                        disabled={isCopied}
                        size='small'
                        aria-label={isCopied ? 'Copiado' : 'Copiar'}
                        onAnimationEnd={handleAnimationEnd}
                        className={isCopied ? 'copied' : ''}>
                        {isCopied ? <span className='icon-check' /> : <span className='icon-copy' />}
                    </IconButton>
                </span>
            </Tooltip>

            <Tooltip title={prompt.isFavorito ? 'Remover dos favoritos' : formatMessage('label.favoritarPrompt')}>
                <IconButton
                    aria-label='Favoritar'
                    onClick={onFavoritar}
                    size='small'>
                    <span className={prompt.isFavorito ? 'icon-star-filled' : 'icon-star'} />
                </IconButton>
            </Tooltip>
        </Box>
    )
}

export default PromptActions
