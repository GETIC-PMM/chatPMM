import React, { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import GlobalFilesActionsMenu from 'src/components/global-files-actions-menu/GlobalFilesActionsMenu'
import { CheckboxUnio } from 'src/design-system'
import { ISelectedFiles } from 'src/shared/interfaces/SelectedFiles'

import { Accordion, AccordionDetails, AccordionSummary, Box, Paper, Typography } from '@mui/material'
import Collapse from '@mui/material/Collapse'
import List from '@mui/material/List'
import ListItemText from '@mui/material/ListItemText'
import Tooltip from '@mui/material/Tooltip'

import { IFile, IFolder } from '../../../shared/interfaces/Folder'
import { getMidiaByExtensao } from '../../../utils/enum/MidiasAceitasEnum'
import { IUserInfo } from '../../../hooks/useUserInfo'
import { CircularProgressWithLabel } from '../../circularprogress-with-label/CircularProgressWithLabel'
import FileActionsMenu from '../../file-actions-menu/FileActionsMenu'
import FolderActionsMenu from '../../folder-actions-menu/FolderActionsMenu'
import If from '../../operator/if'

import './ListFoldersCustom.scss'

interface ListFoldersCustomProps {
    filteredFolder: IFolder[]
    onSelectFolder: (folder: any) => void
    handleDeleteFolder: (folderId: string) => void
    handleEditFolder: (folder: IFolder) => Promise<boolean>
    handleDeleteFiles: (folder: any) => void
    handleMovedFileBulk: (files: any[], selectedFolder: string, oldFolderUpdated: IFolder, mensagem: string) => void
    handleEditFile: (file: IFile) => Promise<boolean>
    handleDeleteFile: (folder: any, fileId: string) => void
    handleDownloadFile: (fileId: string, transcricao?: boolean, ata?: boolean) => Promise<void>
    handleMovedFile: (file: any, oldFile: any, mensagem: string) => void
    onSelectFile: (folder: IFolder, fileId: string, checked: boolean) => void
    profile?: IUserInfo
    filesSelected: ISelectedFiles[]
    handleDeleteFilesFromDifferentFolders: () => void
    handleMoveFilesFromDifferentFolders: (data: any, destinationFolderId: string) => void
}

const ListFoldersCustom: React.FC<ListFoldersCustomProps> = props => {
    const {
        filteredFolder,
        onSelectFile,
        onSelectFolder,
        handleDeleteFiles,
        handleDeleteFolder,
        handleEditFolder,
        handleMovedFileBulk,
        handleEditFile,
        handleDeleteFile,
        handleDownloadFile,
        handleMovedFile,
        profile,
        filesSelected,
        handleDeleteFilesFromDifferentFolders,
        handleMoveFilesFromDifferentFolders
    } = props

    const hasFilesFromDifferentFolders = filesSelected.length > 1

    const [manuallyOpenedFolders, setManuallyOpenedFolders] = useState<Set<string>>(new Set())
    const [manuallyClosedFolders, setManuallyClosedFolders] = useState<Set<string>>(new Set())

    const prevFolderOpenRef = useRef<Record<string, boolean>>({})

    // Detecta quando folder.open muda de false→true (ação programática, ex: upload concluído)
    // e remove overrides manuais para garantir que a pasta abra
    useEffect(() => {
        const prev = prevFolderOpenRef.current

        filteredFolder.forEach(folder => {
            const wasOpen = prev[folder.id]
            if (wasOpen === false && folder.open === true) {
                setManuallyClosedFolders(p => {
                    if (!p.has(folder.id)) return p
                    const next = new Set(p)
                    next.delete(folder.id)
                    return next
                })
            }
        })

        prevFolderOpenRef.current = Object.fromEntries(filteredFolder.map(f => [f.id, f.open]))
    }, [filteredFolder])

    const handleClick = (idx: string, e?: React.MouseEvent) => {
        if (e) {
            e.stopPropagation()
            e.preventDefault()
        }

        const isCurrentlyOpen = isOpen(idx)

        // Mantém folder.open sincronizado com o estado visual para que
        // futuras mudanças programáticas (ex: upload) sejam detectadas como transição
        const folder = filteredFolder.find(f => f.id === idx)
        if (folder) {
            folder.open = !isCurrentlyOpen
        }

        if (isCurrentlyOpen) {
            // Se está aberta, o usuário quer fechar
            setManuallyClosedFolders(prev => new Set(prev).add(idx))
            setManuallyOpenedFolders(prev => {
                const newSet = new Set(prev)
                newSet.delete(idx)
                return newSet
            })
        } else {
            // Se está fechada, o usuário quer abrir
            setManuallyOpenedFolders(prev => new Set(prev).add(idx))
            setManuallyClosedFolders(prev => {
                const newSet = new Set(prev)
                newSet.delete(idx)
                return newSet
            })
        }
    }

    const isOpen = (folderId: string): boolean => {
        // Se foi manualmente fechada, está fechada (maior prioridade)
        if (manuallyClosedFolders.has(folderId)) {
            return false
        }

        // Se foi manualmente aberta, está aberta
        if (manuallyOpenedFolders.has(folderId)) {
            return true
        }

        // Caso contrário, usa o estado folder.open
        const folder = filteredFolder.find(f => f.id === folderId)
        return folder?.open === true
    }

    const location = useLocation()
    const hasGabiInPath = location.pathname.includes('gabi')
    const searchParams = new URLSearchParams(location.search)
    const hasTabFiles = searchParams.get('tab') === 'files'

    const agentGabi: boolean = hasGabiInPath && hasTabFiles

    // Atualiza os chips após edição do arquivo
    const handleEditFileAndUpdateChips = async (file: IFile) => {
        const result = await handleEditFile(file)
        if (result) {
            // Após editar, atualiza os chips com o nome novo
            if (props.filteredFolder && props.onSelectFile) {
                // Encontra a pasta do arquivo editado
                const folder = props.filteredFolder.find(f => f.id === file.id_pasta_pai)
                if (folder) {
                    // Marca o arquivo como selecionado (mantém checked=true)
                    props.onSelectFile(folder, file.id, true)
                }
            }
        }
        return result
    }

    return (
        <Paper>
            <Accordion expanded={true}>
                <Box className='list-folder__title-accordion'>
                    <AccordionSummary
                        className='list-folder__accordion-summary'
                        expandIcon={null}
                        aria-controls='arquivos-content'
                        id='arquivos-header'>
                        <Box className='list-folder__header-content'>
                            <Typography className='list-folder__titulo-arquivos list-folder__titulo-arquivos--expanded'>
                                Pastas e arquivos
                            </Typography>

                            {hasFilesFromDifferentFolders && (
                                <GlobalFilesActionsMenu
                                    filesSelected={filesSelected}
                                    handleDeleteFiles={handleDeleteFilesFromDifferentFolders}
                                    handleMoveFiles={handleMoveFilesFromDifferentFolders}
                                    filteredFolder={filteredFolder}
                                />
                            )}
                        </Box>
                    </AccordionSummary>
                </Box>
                <AccordionDetails className='list-accordion'>
                    <Box
                        className='list-folder'
                        data-testid='list-folders-custom'>
                        {filteredFolder.map(folder => (
                            <If
                                key={`if-tree-view-folder-${folder.id}`}
                                test={folder.show}>
                                <List
                                    disablePadding
                                    key={`list-folders-custom-${folder.id}`}
                                    sx={{ width: '100%' }}
                                    component='nav'
                                    aria-labelledby='nested-list-subheader'>
                                    <Box
                                        className='list-folder__itens'
                                        display='flex'
                                        alignItems='center'>
                                        <CheckboxUnio
                                            size='small'
                                            onChange={() => {
                                                onSelectFolder(folder)
                                            }}
                                            checked={folder.selected}
                                            disabled={agentGabi}
                                        />
                                        <If test={folder.arquivos.length > 0}>
                                            {isOpen(folder.id) ? (
                                                <Box
                                                    data-testid='down'
                                                    onClick={e => handleClick(folder.id, e)}
                                                    className='icon-chevron-down'
                                                    sx={{ cursor: 'pointer' }}
                                                />
                                            ) : (
                                                <Box
                                                    data-testid={`icon-chevron-right-${folder.id}`}
                                                    onClick={e => handleClick(folder.id, e)}
                                                    className='icon-chevron-right'
                                                    sx={{ cursor: 'pointer' }}
                                                />
                                            )}
                                        </If>
                                        <Tooltip
                                            title={folder.nome}
                                            placement='right-start'
                                            arrow
                                            slotProps={{
                                                popper: {
                                                    modifiers: [
                                                        {
                                                            name: 'offset',
                                                            options: {
                                                                offset: [0, 60]
                                                            }
                                                        }
                                                    ]
                                                }
                                            }}>
                                            <ListItemText
                                                className='list-folder__name'
                                                primary={folder.nome}
                                                sx={{ textAlign: 'right' }}
                                            />
                                        </Tooltip>
                                        <Box aria-label='qtd-registros'>
                                            <span className='list-folder__contador'>{folder.arquivos?.length}</span>
                                        </Box>

                                        <If test={!agentGabi}>
                                            <FolderActionsMenu
                                                data-testid='folder-action-menu'
                                                folder={folder}
                                                filteredFolder={filteredFolder}
                                                handleEditFolder={handleEditFolder}
                                                handleDeleteFolder={handleDeleteFolder}
                                                handleMovedFileBulk={handleMovedFileBulk}
                                                handleDeleteFiles={handleDeleteFiles}
                                                filesSelected={filesSelected}
                                            />
                                        </If>
                                    </Box>

                                    {folder.arquivos?.map(file => (
                                        <If
                                            key={`if-show-file-${file.id}`}
                                            test={file.show}>
                                            <Collapse
                                                in={isOpen(folder.id)}
                                                timeout='auto'
                                                unmountOnExit>
                                                <List
                                                    component='div'
                                                    className='box-children'
                                                    disablePadding>
                                                    <Box
                                                        className='list-folder__subitens'
                                                        sx={{ pl: 0, display: 'flex', alignItems: 'center' }}
                                                        id={`treeview-files-${file.id}`}>
                                                        <Box className='list-folder__chevron-file' />
                                                        <If test={!file.uploaded}>
                                                            <Box className='box-circular-progress'>
                                                                <CircularProgressWithLabel
                                                                    data-testid={'progressbar'}
                                                                />
                                                            </Box>
                                                        </If>
                                                        <If test={file.uploaded && file.status !== 'PRONTO'}>
                                                            <SimpleLoading />
                                                        </If>
                                                        <If test={file.status === 'PRONTO'}>
                                                            <CheckboxUnio
                                                                size='small'
                                                                aria-label={`file-${file.id}`}
                                                                checked={file.selected}
                                                                disabled={agentGabi}
                                                                onChange={(
                                                                    event: React.ChangeEvent<HTMLInputElement>
                                                                ) =>
                                                                    onSelectFile(folder, file.id, event.target.checked)
                                                                }
                                                            />
                                                        </If>
                                                        <Tooltip
                                                            title={file.nome}
                                                            placement='right-start'
                                                            arrow
                                                            slotProps={{
                                                                popper: {
                                                                    modifiers: [
                                                                        {
                                                                            name: 'offset',
                                                                            options: {
                                                                                offset: [0, 50]
                                                                            }
                                                                        }
                                                                    ]
                                                                }
                                                            }}>
                                                            <ListItemText
                                                                data-testid={`file-name-${file.id}`}
                                                                className='list-folder__name-children'
                                                                primary={file.nome}
                                                            />
                                                        </Tooltip>
                                                        <If test={file.id !== null}>
                                                            <span
                                                                className={getMidiaByExtensao(file.tipo_midia)?.icon}
                                                            />
                                                            <If test={!agentGabi}>
                                                                <FileActionsMenu
                                                                    data-testid='file-action-menu'
                                                                    file={file}
                                                                    filteredFolder={filteredFolder}
                                                                    handleEditFile={handleEditFileAndUpdateChips}
                                                                    handleDeleteFile={handleDeleteFile}
                                                                    handleDownloadFile={handleDownloadFile}
                                                                    handleMovedFile={handleMovedFile}
                                                                    profile={profile}
                                                                    filesSelected={filesSelected}
                                                                />
                                                            </If>
                                                        </If>
                                                    </Box>
                                                </List>
                                            </Collapse>
                                        </If>
                                    ))}
                                </List>
                            </If>
                        ))}
                    </Box>
                </AccordionDetails>
            </Accordion>
        </Paper>
    )
}

export default ListFoldersCustom
