import React, { useState } from 'react'
import { ButtonUnio } from 'src/design-system'
import { LOCALES, messages } from 'src/locales'

import { Tooltip } from '@mui/material'
import { AlertColor } from '@mui/material/Alert'

interface CopyLinkProps {
    url: string
    handleAlert: (severity: AlertColor | undefined, message: string, duration?: number) => void
}

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const CopyLink: React.FC<CopyLinkProps> = ({ url, handleAlert }) => {
    const [copied, setCopied] = useState<boolean>(false)

    const handleCopy = (event: React.MouseEvent<HTMLElement>) => {
        // Bloqueia completamente a propagação do evento
        event.preventDefault()
        event.stopPropagation()

        navigator.clipboard
            .writeText(url)
            .then(() => {
                setCopied(true)
                handleAlert('success', `${getMessage('msg.linkCopiadoAreaTransferencia')}`)
                setTimeout(() => setCopied(false), 2000)
            })
            .catch(err => {
                console.error('Erro ao copiar: ', err)
                handleAlert('error', `${getMessage('msg.linkErroCopiar')}`)
            })
    }

    return (
        <Tooltip title={copied ? 'Link copiado!' : 'Copiar link'}>
            <ButtonUnio
                variant='contained'
                size='medium'
                data-testid='copy-link-container'
                onClick={handleCopy}>
                Copiar link
            </ButtonUnio>
        </Tooltip>
    )
}

export default CopyLink
