import React, { useEffect, useRef, useState } from 'react'
import { formatMessage } from 'src/locales/intlHelper'
import { ISelectedFiles } from 'src/shared/interfaces/SelectedFiles'

import { Box, Divider, Menu, MenuItem, Typography } from '@mui/material'
import IconButton from '@mui/material/IconButton'

import { IFile } from '../../shared/interfaces/Folder'
import { getMidiaByExtensao, MidiasAceitasEnum } from '../../utils/enum/MidiasAceitasEnum'
import { useAlert } from '../../context/AlertContext'
import DeleteFileModal from './components/delete-file-modal/DeleteFileModal'
import InformationModal from './components/information-modal/InformationModal'
import EditFileModal from '../edit-file-modal/EditFileModal'
import MoveFileModal from '../move-file-modal/MoveFileModal'
import If from '../operator/if'
import DownloadMenu from './DownloadMenu'

import './FileActionsMenu.scss'
import '../../assets/icons/style.css'

interface FileActionMenuProps {
    file: IFile | null
    filteredFolder: any[]
    handleEditFile: (file: IFile) => Promise<boolean>
    handleDeleteFile: (folderId: string, file: string) => void
    handleMovedFile: (file: any, oldFile: any, mensagem: string) => void
    filesSelected: ISelectedFiles[]
}

const FileActionsMenu: React.FC<FileActionMenuProps> = ({
    file,
    filteredFolder,
    handleEditFile,
    handleDeleteFile,
    handleMovedFile,
    filesSelected
}) => {
    // Verifica se há arquivos selecionados de pastas diferentes
    // const hasFilesFromDifferentFolders = filesSelected.length > 1

    const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null)
    const buttonRef = useRef<HTMLButtonElement | null>(null)
    const [isOpenModalEditFile, setIsOpenModalEditFile] = useState<boolean>(false)
    const [isOpenModalDeleteFile, setIsOpenModalDeleteFile] = useState<boolean>(false)
    const [isOpenModalMoveFile, setIsOpenModalMoveFile] = useState<boolean>(false)

    const [isPropertiesDialogOpen, setIsPropertiesDialogOpen] = useState(false)

    const [hiddenFolder, setHiddenFolder] = useState<string>('')

    const { handleAlert } = useAlert()

    const handleMenuClick = (event: React.MouseEvent<HTMLElement>) => {
        setAnchorEl(event.currentTarget)
    }

    const handleMenuClose = () => {
        setAnchorEl(null)
    }

    const openModalEditFile = () => {
        setIsOpenModalEditFile(true)
        setAnchorEl(null)
    }

    const openModalDeleteFile = () => {
        setIsOpenModalDeleteFile(true)
        setAnchorEl(null)
    }

    const handleDeleteAndCloseModal = () => {
        if (file) {
            handleDeleteFile(file.id_pasta_pai, file.id)
            setIsOpenModalDeleteFile(false)
        }
    }

    const openModalMoveFile = (folderId: string) => {
        setHiddenFolder(folderId)
        setIsOpenModalMoveFile(true)
        setAnchorEl(null)
    }

    const handleClickOutside = (event: MouseEvent) => {
        if (buttonRef.current && !buttonRef.current.contains(event.target as Node)) {
            // setIconColor('white')
        }
    }

    const onMoveFile = (
        data: { mensagem: string; itens: any[]; itens_com_erros: { erro: string }[] },
        oldFile: any
    ) => {
        const { mensagem, itens, itens_com_erros } = data
        if (itens_com_erros.length > 0) {
            handleAlert('error', `${itens_com_erros[0].erro}`, 6000)
            return
        }

        itens.forEach((item: any) => {
            handleMovedFile(item, file, mensagem)
        })
    }

    useEffect(() => {
        document.addEventListener('click', handleClickOutside)
        return () => {
            document.removeEventListener('click', handleClickOutside)
        }
    }, [])

    if (!file) {
        return null
    }

    return (
        <Box className='file-actions'>
            <IconButton
                className='file-actions__tres-pontos-upload'
                data-testid={`file-action-menu-3-dots-${file.id}`}
                size='small'
                aria-controls={`menu-${file.id}`}
                aria-haspopup='true'
                onClick={handleMenuClick}>
                <span className='icon-more-vertical' />
            </IconButton>
            <EditFileModal
                openModalEditFile={isOpenModalEditFile}
                file={file}
                handleOpenModal={setIsOpenModalEditFile}
                handleEditFile={handleEditFile}
            />
            <DeleteFileModal
                open={isOpenModalDeleteFile}
                onClose={() => setIsOpenModalDeleteFile(false)}
                onCancel={() => setIsOpenModalDeleteFile(false)}
                onConfirm={handleDeleteAndCloseModal}
            />
            <MoveFileModal
                openModalMoveFile={isOpenModalMoveFile}
                hiddenFolder={hiddenFolder}
                file={file}
                filteredFolder={filteredFolder}
                handleOpenModal={setIsOpenModalMoveFile}
                onMoveFile={onMoveFile}
            />
            <Menu
                className='file-actions__menu'
                id={`menu-${file.id}`}
                anchorEl={anchorEl}
                keepMounted
                open={Boolean(anchorEl)}
                onClose={handleMenuClose}>
                <Box>
                    <MenuItem
                        onClick={() => openModalEditFile()}
                        data-testid={'edit-button-1'}
                        className='file-actions__icone-editar'>
                        <Box className='file-actions__limpar-conversa'>
                            <span className='icon-edit' />
                            <Typography className='file-actions__texto'>{formatMessage('label.renomear')}</Typography>
                        </Box>
                    </MenuItem>
                    <Divider variant='middle' />
                </Box>
                <DownloadMenu
                    file={file}
                    handleCloseMenuMain={handleMenuClose}
                />
                <If test={MidiasAceitasEnum.LINK === getMidiaByExtensao(file.tipo_midia)}>
                    <DownloadMenu
                        file={file}
                        handleCloseMenuMain={handleMenuClose}
                    />
                    <Divider variant='middle' />
                </If>
                {filteredFolder.length > 1 && (
                    <Box>
                        <MenuItem
                            onClick={() => openModalMoveFile(file.id_pasta_pai)}
                            // disabled={hasFilesFromDifferentFolders}
                            data-testid={`move-button-${file.id}`}
                            className='file-actions__icone-share-chat'>
                            <Box className='file-actions__limpar-conversa'>
                                <span className='icon-drag' />
                                <Typography className='file-actions__texto'>{formatMessage('label.mover')}</Typography>
                            </Box>
                        </MenuItem>
                        <Divider variant='middle' />
                    </Box>
                )}
                <Box>
                    <MenuItem
                        onClick={() => openModalDeleteFile()}
                        // disabled={hasFilesFromDifferentFolders}
                        data-testid={`file-delete-button-${file.id}`}
                        className='file-actions__icone-deletar'>
                        <Box className='file-actions__limpar-conversa'>
                            <span
                                className='icon-trash'
                                aria-hidden='true'
                            />
                            <Typography className='file-actions__texto'>{formatMessage('label.excluir')}</Typography>
                        </Box>
                    </MenuItem>
                    <Divider variant='middle' />
                </Box>
                <MenuItem
                    onClick={() => {
                        handleMenuClose()
                        setIsPropertiesDialogOpen(true)
                    }}
                    data-testid={`properties-button-${file.id}`}
                    className='file-actions__icone-share-chat'>
                    <Box className='file-actions__limpar-conversa'>
                        <span className='icon-info' />
                        <Typography className='file-actions__texto'>{formatMessage('label.informacoes')}</Typography>
                    </Box>
                </MenuItem>
            </Menu>

            <InformationModal
                open={isPropertiesDialogOpen}
                file={file}
                onClose={() => setIsPropertiesDialogOpen(false)}
                onCancel={() => setIsPropertiesDialogOpen(false)}
                onConfirm={() => setIsPropertiesDialogOpen(false)}
            />
        </Box>
    )
}

export default FileActionsMenu
