import React, { useState, useMemo } from 'react'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, Menu, MenuItem, Typography, Tooltip, Divider } from '@mui/material'
import IconButton from '@mui/material/IconButton'

import { ISelectedFiles } from 'src/shared/interfaces/SelectedFiles'

import './GlobalFilesActionsMenu.scss'
import DeleteSelectedFileModal from '../folder-actions-menu/components/delete-selected-file-modal/DeleteSelectedFileModal'
import MoveFileModal from '../move-file-modal/MoveFileModal'

interface GlobalFilesActionsMenuProps {
    filesSelected: ISelectedFiles[]
    handleDeleteFiles: () => void
    handleMoveFiles: (data: any, selectedFolder: string) => void
    filteredFolder: any[]
}

const GlobalFilesActionsMenu: React.FC<GlobalFilesActionsMenuProps> = ({
    filesSelected,
    handleDeleteFiles,
    handleMoveFiles, // NOVO
    filteredFolder // NOVO
}) => {
    const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null)
    const [isOpenModalDeleteFile, setIsOpenModalDeleteFile] = useState<boolean>(false)
    const [isOpenModalMoveFile, setIsOpenModalMoveFile] = useState<boolean>(false)

    // Verifica se há arquivos selecionados de pastas diferentes
    const hasFilesFromDifferentFolders = useMemo(() => {
        return filesSelected.length > 1
    }, [filesSelected])

    const hasFoldersSelected = useMemo(() => {
        return filesSelected.some(f => f.selected_files.length === 0 || f.is_folder_selected === true)
    }, [filesSelected])

    const handleMenuClick = (event: React.MouseEvent<HTMLElement>) => {
        setAnchorEl(event.currentTarget)
    }

    const handleMenuClose = () => {
        setAnchorEl(null)
    }

    const openModalDeleteFile = () => {
        setIsOpenModalDeleteFile(true)
        setAnchorEl(null)
    }

    const openModalMoveFile = () => {
        if (!hasFoldersSelected) {
            setIsOpenModalMoveFile(true)
            setAnchorEl(null)
        }
    }

    const handleDeleteAndCloseModal = () => {
        handleDeleteFiles()
        setIsOpenModalDeleteFile(false)
    }

    const virtualFolder = useMemo(() => {
        if (!filesSelected.length) return null

        const emptyFolderIds = filesSelected.filter(f => f.selected_files.length === 0).map(f => f.folder_id)

        return {
            id: 'global-selection',
            st_arquivo: false,
            arquivos: filesSelected.flatMap(f => f.selected_files.map(file => ({ ...file, selected: true }))),
            empty_folders: emptyFolderIds
        }
    }, [filesSelected])

    const onMoveFile = (data: any, selectedFolder: string, oldFolderUpdated: any) => {
        handleMoveFiles(data, selectedFolder)
    }

    // Não renderiza nada se não houver arquivos de pastas diferentes
    if (!hasFilesFromDifferentFolders) {
        return <></>
    }

    return (
        <>
            <Tooltip
                title={formatMessage('label.excluirAllSelecionados')}
                placement='left'
                arrow>
                <IconButton
                    className='global-files-actions__button'
                    size='small'
                    aria-controls='global-files-menu'
                    aria-haspopup='true'
                    onClick={handleMenuClick}
                    data-testid='global-files-action-menu-3-dots'>
                    <span className='icon-more-vertical' />
                </IconButton>
            </Tooltip>

            <DeleteSelectedFileModal
                open={isOpenModalDeleteFile}
                onClose={() => setIsOpenModalDeleteFile(false)}
                onCancel={() => setIsOpenModalDeleteFile(false)}
                onConfirm={handleDeleteAndCloseModal}
            />

            {}
            <MoveFileModal
                openModalMoveFile={isOpenModalMoveFile}
                hiddenFolder=''
                file={virtualFolder}
                filteredFolder={filteredFolder}
                handleOpenModal={setIsOpenModalMoveFile}
                onMoveFile={onMoveFile}
            />

            <Menu
                className='global-files-actions__menu'
                id='global-files-menu'
                anchorEl={anchorEl}
                keepMounted
                open={Boolean(anchorEl)}
                onClose={handleMenuClose}>
                {}
                <MenuItem
                    onClick={openModalMoveFile}
                    disabled={hasFoldersSelected}
                    data-testid='move-selected-files-button'
                    className='global-files-actions__move-item'>
                    <Box className='global-files-actions__menu-content'>
                        <span
                            className='icon-drag'
                            aria-hidden='true'
                        />
                        <Typography className='global-files-actions__text'>
                            {formatMessage('label.moverAllSelecionados')}
                        </Typography>
                    </Box>
                </MenuItem>
                <Divider variant='middle' />

                <MenuItem
                    onClick={openModalDeleteFile}
                    data-testid='delete-selected-files-button'
                    className='global-files-actions__delete-item'>
                    <Box className='global-files-actions__menu-content'>
                        <span
                            className='icon-trash'
                            aria-hidden='true'
                        />
                        <Typography className='global-files-actions__text'>
                            {formatMessage('label.excluirAllSelecionados')}
                        </Typography>
                    </Box>
                </MenuItem>
            </Menu>
        </>
    )
}

export default GlobalFilesActionsMenu
