import React, { useState } from 'react'
import { LOCALES, messages } from 'src/locales'
import { formatMessage } from 'src/locales/intlHelper'

import { Menu, MenuItem, Box, Typography, Divider } from '@mui/material'

import './DownloadMenu.scss'
import { useFileDownload } from 'src/hooks/useFileDownload'
import { useAlert } from 'src/context/AlertContext'

interface DownloadMenuProps {
    file: any
    handleCloseMenuMain?: () => void
}
export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const DownloadMenu: React.FC<DownloadMenuProps> = ({ file, handleCloseMenuMain }) => {
    const { handleAlert } = useAlert()
    const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null)

    const { downloadSingleFile } = useFileDownload()

    const handleOpenMenu = (event: React.MouseEvent<HTMLElement>) => {
        setAnchorEl(event.currentTarget)
    }

    const handleMenuClose = () => {
        setAnchorEl(null)
    }

    const handleDownload = async (transcricao?: boolean, ata?: boolean) => {
        handleMenuClose()

        if (handleCloseMenuMain) {
            handleCloseMenuMain()
        }
        if (file) {
            handleAlert('info', `${getMessage('msg.arquivoInicioBaixado')}`, 0, true)

            try {
                await downloadSingleFile(
                    {
                        id: file.id,
                        nome: file.nome
                    },
                    transcricao,
                    ata
                )

                handleAlert('success', `${getMessage('msg.arquivoBaixadoSucesso')}`, 6000)
            } catch (error) {
                console.error(`${getMessage('msg.downloadFailed')}`, error)
                handleAlert('error', `${getMessage('msg.arquivoErroBaixar')}`, 6000)
            }

            handleMenuClose()
        }
    }

    const isTranscricaoEnabled = (() => {
        if (!file.nome) return false

        const audioExtensions = ['.mp3', '.wav', '.ogg', '.m4a', '.aac', '.flac']
        const videoExtensions = ['.mp4', '.avi', '.mov', '.wmv', '.mkv', '.webm']
        const extensions = [...audioExtensions, ...videoExtensions]

        const lowerName = file.nome.toLowerCase()
        return extensions.some(ext => lowerName.endsWith(ext))
    })()

    return (
        <Box className={'downloadMenu'}>
            <Box>
                <MenuItem onClick={handleOpenMenu}>
                    <Box className='download-item'>
                        <Box className='download-item__content'>
                            <span className='icon-download' />
                            <Typography className='download-item__label'>{formatMessage('label.baixar')}</Typography>
                        </Box>
                        <span className='icon-chevron-right' />
                    </Box>
                </MenuItem>
                <Divider variant='middle' />
            </Box>

            <Menu
                anchorEl={anchorEl}
                open={Boolean(anchorEl)}
                onClose={handleMenuClose}
                anchorOrigin={{ vertical: 'top', horizontal: 'right' }}
                transformOrigin={{ vertical: 'top', horizontal: 'left' }}
                className={'downloadSubmenu'}>
                <MenuItem
                    onClick={() => handleDownload(false)}
                    className={'downloadItem'}>
                    <Box className='download-item__content'>
                        {/* <span className='icon-download' /> */}
                        <Typography className='download-item__label'>{formatMessage('label.arquivo')}</Typography>
                    </Box>
                </MenuItem>
                {isTranscricaoEnabled && (
                    <MenuItem
                        onClick={() => handleDownload(true)}
                        className={'downloadItem'}>
                        <Box className='download-item__content'>
                            {/* <span className='icon-download' /> */}
                            <Typography className='download-item__label'>
                                {formatMessage('label.transcricao')}
                            </Typography>
                        </Box>
                    </MenuItem>
                )}
            </Menu>
        </Box>
    )
}

export default DownloadMenu
