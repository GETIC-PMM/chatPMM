import React from 'react'

import { Typography, Select, MenuItem, FormControl, CircularProgress, Box } from '@mui/material'
import { useFileModal } from '../../hooks/useFileModal'
import DialogGeneric from '../dialog-generic/DialogGeneric'

import './MoveFileModal.scss'
import { ButtonUnio } from 'src/design-system'
import { IFile } from 'src/shared/interfaces/Folder'

interface MoveFileModalProps {
    openModalMoveFile: boolean
    hiddenFolder: string
    file: IFile | null
    filteredFolder: any[]
    handleOpenModal: (isOpen: boolean) => void
    onMoveFile: (data: any, oldFile: any, oldFolderUpdated: any) => void
}

const MoveFileModal: React.FC<MoveFileModalProps> = ({
    openModalMoveFile,
    hiddenFolder,
    file,
    filteredFolder,
    handleOpenModal,
    onMoveFile
}) => {
    const { selectedFolder, isFolder, isLoading, handleClose, handleConfirm, handleFolderChange } = useFileModal({
        handleOpenModal,
        file,
        filteredFolder,
        onMoveFile
    })

    if (!file) return null

    return (
        <DialogGeneric
            open={openModalMoveFile}
            onClose={handleClose}
            titulo={
                <Typography className='move-file-modal__titulo'>
                    {isFolder ? 'Mover arquivos selecionados' : 'Mover arquivo '}
                </Typography>
            }
            subtitulo={
                <Typography className='move-file-modal__subtitulo'>
                    {isFolder
                        ? 'Selecione a pasta de destino para mover os arquivos.'
                        : 'Selecione a pasta de destino para mover o arquivo.'}
                </Typography>
            }
            conteudoAsReactNode={
                <FormControl fullWidth>
                    <Select
                        id='folder-select'
                        value={selectedFolder}
                        onChange={handleFolderChange}
                        disabled={isLoading}
                        displayEmpty
                        placeholder='Pasta de destino'
                        renderValue={selected => {
                            if (!selected) {
                                return <span className='move-file-modal__placeholder'>Pasta de destino</span>
                            }
                            const folder = filteredFolder.find(f => f.id === selected)
                            return folder ? folder.nome : ''
                        }}>
                        {filteredFolder
                            .filter(folder => folder.id.toString() !== hiddenFolder.toString())
                            .map(folder => (
                                <MenuItem
                                    className='list-select'
                                    key={`list-select-${folder.id}`}
                                    value={folder.id}>
                                    {folder.nome}
                                </MenuItem>
                            ))}
                    </Select>
                </FormControl>
            }
            onCancel={handleClose}
            onConfirm={handleConfirm}
            cancelText='Cancelar'
            confirmButton={
                <ButtonUnio
                    variant='contained'
                    data-testid='confirm-move-button'
                    disableElevation
                    onClick={handleConfirm}
                    disabled={isLoading || !selectedFolder}>
                    {isLoading ? (
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <CircularProgress
                                size={16}
                                sx={{ color: 'white' }}
                            />
                            Movendo arquivos
                        </Box>
                    ) : (
                        'Confirmar'
                    )}
                </ButtonUnio>
            }
        />
    )
}

export default MoveFileModal
