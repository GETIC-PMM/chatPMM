import React, { useEffect, useRef, useState } from 'react'
import { useFileDownload } from 'src/hooks/useFileDownload'
import { LOCALES, messages } from 'src/locales'
import { formatMessage } from 'src/locales/intlHelper'
import { ISelectedFiles } from 'src/shared/interfaces/SelectedFiles'

import { Box, Divider, Menu, MenuItem, Typography } from '@mui/material'
import IconButton from '@mui/material/IconButton'

import { IFolder } from '../../shared/interfaces/Folder'
import { useAlert } from '../../context/AlertContext'
import DeleteFolderModal from './components/delete-folder-modal/DeleteFolderModal'
import DeleteSelectedFileModal from './components/delete-selected-file-modal/DeleteSelectedFileModal'
import EditFolderModal from '../edit-folder-modal/EditFolderModal'
import MoveFileModal from '../move-file-modal/MoveFileModal'

import './FolderActionsMenu.scss'
import '../../assets/icons/style.css'

export interface MoveCopyFilesApiResponse {
    itens: any[]
    itens_com_erros: any[]
    mensagem: string
    status: number
}

interface FolderActionsMenuProps {
    folder: IFolder | null
    filteredFolder: any[]
    handleMovedFileBulk: (files: any[], selectedFolder: string, oldFolderUpdated: IFolder, mensagem: string) => void
    handleEditFolder: (folder: any) => Promise<boolean>
    handleDeleteFiles: (folder: any) => void
    handleDeleteFolder: (folderId: string) => void
    filesSelected: ISelectedFiles[]
}

export const getMessage = (key: string, locale = LOCALES.PORTUGUESE) => messages[locale][key] ?? `[${key}]`

const FolderActionsMenu: React.FC<FolderActionsMenuProps> = ({
    folder,
    filteredFolder,
    handleEditFolder,
    handleDeleteFolder,
    handleDeleteFiles,
    handleMovedFileBulk,
    filesSelected
}) => {
    const hasSelectedFiles = folder?.arquivos?.some((f: any) => f.selected) ?? false

    // Verifica se há arquivos selecionados de pastas diferentes
    const hasFilesFromDifferentFolders = filesSelected.length > 1

    const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null)
    const [iconColor, setIconColor] = useState('black')
    const buttonRef = useRef<HTMLButtonElement | null>(null)
    const [isOpenModalEditFolder, setIsOpenModalEditFolder] = useState<boolean>(false)
    const [isOpenModalDeleteFolder, setIsOpenModalDeleteFolder] = useState<boolean>(false)
    const [isOpenModalDeleteFile, setIsOpenModalDeleteFile] = useState<boolean>(false)
    const [isOpenModalMoveFile, setIsOpenModalMoveFile] = useState<boolean>(false)

    const [hiddenFolder, setHiddenFolder] = useState<string>('')

    const isMenuOpen =
        Boolean(anchorEl) ||
        isOpenModalEditFolder ||
        isOpenModalDeleteFolder ||
        isOpenModalDeleteFile ||
        isOpenModalMoveFile

    const { downloadFolderAsZip } = useFileDownload()

    const { handleAlert } = useAlert()

    const isGeneralFolderEmpty =
        folder && folder.nome === 'Arquivos gerais' && (!folder.arquivos || folder.arquivos.length === 0)

    const handleMenuClick = (event: React.MouseEvent<HTMLElement>) => {
        setAnchorEl(event.currentTarget)
    }

    const handleMenuClose = () => {
        setAnchorEl(null)
    }

    const openModalEditFolder = () => {
        setIsOpenModalEditFolder(true)
        setAnchorEl(null)
    }

    const openModalDeleteFolder = () => {
        setIsOpenModalDeleteFolder(true)
        setAnchorEl(null)
    }

    const handleDeleteAndCloseModal = () => {
        if (folder) {
            handleDeleteFolder(folder.id)
            setIsOpenModalDeleteFolder(false)
        }
    }

    const handleDeleteAndCloseModalFiles = folderInput => {
        if (folder) {
            const selectedFiles = folder.arquivos.filter((f: any) => f.selected)

            if (selectedFiles.length === 0) {
                return
            }

            handleDeleteFiles(folderInput)
            setIsOpenModalDeleteFile(false)
        }
    }

    const handleDownload = async () => {
        handleMenuClose()
        if (folder) {
            handleAlert('info', `${getMessage('msg.arquivoInicioBaixado')}`, 0, true)

            try {
                await downloadFolderAsZip({
                    id: folder.id,
                    nome: folder.nome
                })
                handleAlert('success', `${getMessage('msg.arquivoBaixadoSucesso')}`, 6000)
            } catch (error) {
                console.error(`${getMessage('msg.downloadFailed')}`, error)
                handleAlert('error', `${getMessage('msg.arquivoErroBaixar')}`, 6000)
            }
            handleMenuClose()
        }
    }

    const handleClickOutside = (event: MouseEvent) => {
        if (buttonRef.current && !buttonRef.current.contains(event.target as Node)) {
            setIconColor('white')
        }
    }

    const openModalDeleteFile = () => {
        const selectedFiles = folder?.arquivos.filter((f: any) => f.selected)

        if (selectedFiles?.length === 0) {
            setAnchorEl(null)
            return
        }
        setIsOpenModalDeleteFile(true)
        setAnchorEl(null)
    }

    const openModalMoveFile = (folderId: string) => {
        const selectedFiles = folder?.arquivos.filter((f: any) => f.selected)

        setHiddenFolder(folderId)

        if (selectedFiles?.length === 0) {
            setAnchorEl(null)
        } else {
            setIsOpenModalMoveFile(true)
            setAnchorEl(null)
        }
    }

    const onMoveFile = (data: MoveCopyFilesApiResponse, selectedFolder: string, oldFolderUpdated: IFolder) => {
        const { mensagem, itens, itens_com_erros } = data

        if (itens_com_erros.length > 0) {
            handleAlert('error', `${itens_com_erros[0].erro}`, 6000)
            return
        }

        handleMovedFileBulk(itens, selectedFolder, oldFolderUpdated, mensagem)
    }

    useEffect(() => {
        document.addEventListener('click', handleClickOutside)
        return () => {
            document.removeEventListener('click', handleClickOutside)
        }
    }, [iconColor])

    if (!folder) {
        return null
    }

    return (
        <Box className={`folder-actions ${isMenuOpen ? 'folder-actions--menu-open' : ''}`}>
            <IconButton
                className='folder-actions__tres-pontos-upload'
                size='small'
                aria-controls={`menu-${folder.id}`}
                aria-haspopup='true'
                onClick={handleMenuClick}
                disabled={isGeneralFolderEmpty ?? undefined}
                data-testid={`folder-action-menu-3-dots-${folder.id}`}>
                <span className='icon-more-vertical' />
            </IconButton>
            <EditFolderModal
                openModalEditFolder={isOpenModalEditFolder}
                folder={folder}
                handleOpenModal={setIsOpenModalEditFolder}
                handleEditFolder={handleEditFolder}
            />
            <DeleteFolderModal
                open={isOpenModalDeleteFolder}
                folder={folder}
                onClose={() => setIsOpenModalDeleteFolder(false)}
                onCancel={() => setIsOpenModalDeleteFolder(false)}
                onConfirm={() => handleDeleteAndCloseModal()}
            />
            <DeleteSelectedFileModal
                open={isOpenModalDeleteFile}
                onClose={() => setIsOpenModalDeleteFile(false)}
                onCancel={() => setIsOpenModalDeleteFile(false)}
                onConfirm={() => handleDeleteAndCloseModalFiles(folder)}
            />
            <MoveFileModal
                openModalMoveFile={isOpenModalMoveFile}
                hiddenFolder={hiddenFolder}
                file={folder}
                filteredFolder={filteredFolder}
                handleOpenModal={setIsOpenModalMoveFile}
                onMoveFile={onMoveFile}
            />
            <Menu
                className='folder-actions__menu'
                id={`menu-${folder.id}`}
                anchorEl={anchorEl}
                keepMounted
                open={Boolean(anchorEl)}
                onClose={handleMenuClose}>
                {folder?.id !== '-1' && (
                    <Box>
                        <MenuItem
                            onClick={() => openModalEditFolder()}
                            data-testid={`edit-button-${folder.id}`}
                            className='folder-actions__icone-editar'>
                            <Box className='folder-actions__limpar-conversa'>
                                <span className='icon-edit' />
                                <Typography className='folder-actions__texto'>
                                    {formatMessage('label.renomear')}
                                </Typography>
                            </Box>
                        </MenuItem>
                        <Divider variant='middle' />
                    </Box>
                )}
                {folder.arquivos?.length ? (
                    <Box>
                        <MenuItem
                            onClick={handleDownload}
                            data-testid={`download-button-${folder.id}`}
                            className='folder-actions__icone-share-chat'>
                            <Box className='folder-actions__limpar-conversa'>
                                <span className='icon-download' />
                                <Typography className='folder-actions__texto'>
                                    {formatMessage('label.baixar')}
                                </Typography>
                            </Box>
                        </MenuItem>
                        <Divider variant='middle' />
                    </Box>
                ) : (
                    ''
                )}
                {filteredFolder.length > 1 && folder.arquivos && folder.arquivos.length > 0 ? (
                    <Box>
                        <MenuItem
                            onClick={() => openModalMoveFile(folder.id)}
                            disabled={!hasSelectedFiles || hasFilesFromDifferentFolders}
                            data-testid={`move-button-folder-${folder.id}`}
                            className='folder-actions__icone-share-chat'>
                            <Box className='folder-actions__limpar-conversa'>
                                <span className='icon-change-folder' />
                                <Typography className='folder-actions__texto'>
                                    {formatMessage('label.moverSelecionados')}
                                </Typography>
                            </Box>
                        </MenuItem>
                        <Divider variant='middle' />
                    </Box>
                ) : (
                    ''
                )}
                {folder.arquivos && folder.arquivos.length > 0 ? (
                    <Box>
                        <MenuItem
                            onClick={openModalDeleteFile}
                            disabled={!hasSelectedFiles || hasFilesFromDifferentFolders}
                            data-testid={`delete-files-button-${folder.id}`}
                            className='folder-actions__icone-deletar'>
                            <Box className='folder-actions__limpar-conversa'>
                                <span
                                    className='icon-trash'
                                    aria-hidden='true'
                                />
                                <Typography className='folder-actions__texto'>
                                    {folder?.id === '-1'
                                        ? formatMessage('label.excluirArquivos')
                                        : formatMessage('label.excluirSelecionados')}
                                </Typography>
                            </Box>
                        </MenuItem>
                        {folder?.id !== '-1' && <Divider variant='middle' />}
                    </Box>
                ) : (
                    ''
                )}
                {folder.id !== '-1' && (
                    <Box>
                        <MenuItem
                            onClick={() => openModalDeleteFolder()}
                            data-testid={`delete-button-${folder.id}`}
                            className='folder-actions__icone-deletar'>
                            <Box className='folder-actions__limpar-conversa'>
                                <span
                                    className='icon-del-folder'
                                    aria-hidden='true'
                                />
                                <Typography className='folder-actions__texto'>
                                    {formatMessage('label.excluirpasta')}
                                </Typography>
                            </Box>
                        </MenuItem>
                    </Box>
                )}
            </Menu>
        </Box>
    )
}

export default FolderActionsMenu
