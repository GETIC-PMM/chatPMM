import React from 'react'
import { ButtonUnio } from 'src/design-system'

import { Box, Divider, IconButton } from '@mui/material'

import './UploadFileList.scss'

interface UploadFileListProps {
    files: File[]
    onSend: (files: File[]) => void
    onCloseModal: () => void
    onRemoveFile?: (index: number) => void
}

const typePDF = 'application/pdf'

export const UploadFileList: React.FC<UploadFileListProps> = ({ files, onSend, onCloseModal, onRemoveFile }) => {
    if (files.length === 0) return null

    return (
        <Box className='upload-list'>
            <Box className='upload-list-box'>
                <Box className='upload-list__title'>Itens prontos para envio</Box>

                <Box className='upload-list__item'>
                    {files.map((file, index) => {
                        const fileSizeMB = (file.size / (1024 * 1024)).toFixed(2)

                        return (
                            <Box
                                key={file.name + file.lastModified}
                                className='upload-list__box-upload'>
                                <Box>
                                    <Box className='upload-list__name'>{file.name}</Box>
                                    <Box className='upload-list__size'>
                                        {file.type === typePDF ? fileSizeMB + ' MB' : ''}{' '}
                                    </Box>
                                </Box>

                                {onRemoveFile && (
                                    <IconButton
                                        className='upload-list__remove-btn'
                                        size='small'
                                        color='inherit'
                                        onClick={() => onRemoveFile(index)}>
                                        <span className='icon-x' />
                                    </IconButton>
                                )}
                            </Box>
                        )
                    })}
                </Box>
            </Box>
            <Divider />
            <Box className='upload-list__actions-buttons'>
                <ButtonUnio
                    disableElevation
                    variant='outlined'
                    color='primary'
                    onClick={onCloseModal}>
                    Cancelar
                </ButtonUnio>

                <ButtonUnio
                    disableElevation
                    variant='contained'
                    color='primary'
                    onClick={() => onSend(files)}>
                    Enviar
                </ButtonUnio>
            </Box>
        </Box>
    )
}
