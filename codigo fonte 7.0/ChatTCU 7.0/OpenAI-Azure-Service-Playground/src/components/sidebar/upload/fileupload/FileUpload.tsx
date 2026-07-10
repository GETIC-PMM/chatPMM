import React, { useContext, useEffect, useState } from 'react'
import { formatMessage } from 'src/locales/intlHelper'
import { Box } from '@mui/material'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { IFile, IFolder } from '../../../../shared/interfaces/Folder'
import { ISelectedFiles } from '../../../../shared/interfaces/SelectedFiles'
import { Environment, EnvironmentContext } from '../../../../context/AppContext'
import { useFile } from '../../../../hooks/useFile'
import { useFileDeletion } from '../../../../hooks/useFileDeletion'
import { useFileDownload } from '../../../../hooks/useFileDownload'
import { useFileMoveBulk } from '../../../../hooks/useFileMoveBulk'
import { useFileMoved } from '../../../../hooks/useFileMoved'
import { useFileSelection } from '../../../../hooks/useFileSelection'
import { useFileUploadMutations } from '../../../../hooks/useFileUploadMutations'
import { useFolder } from '../../../../hooks/useFolder'
import { useFolderSelection } from '../../../../hooks/useFolderSelection'
import { useUpdateChips } from '../../../../hooks/useUpdateChips'
import { IUserInfo } from '../../../../hooks/useUserInfo'
import { listFilesByIds } from '../../../../infrastructure/api'
import FilterField from '../../../filter-field/FilterField'
import ListFoldersCustom from '../../list-folders-custom/ListFoldersCustom'
import UploadDropDown from './UploadDropDown'

import './FileUpload.scss'

interface FileUploadProps {
    folderUnselectedId: string
    onSelectFolder: (folders: any[]) => void
    onMoveFolder: (selectedFiles: ISelectedFiles[]) => void
    onSelectFile: (selectedFiles: ISelectedFiles[]) => void
    handleMessageSuccess: (message: string, show?: boolean) => void
    handleMessageErro: (message: string, show?: boolean) => void
    filesSelected: ISelectedFiles[]
    updatedFoldersFromChipsActions: any[]
    onUploadedFilesChange: (folders: IFolder[]) => void
    uploadedFiles: any[]
    setUploadedFiles: any
    profile?: IUserInfo
    autoOpenUpload?: boolean
    onModalStateChange?: (isOpen: boolean) => void
}

export interface IFolderUpload {
    id?: string
    nome: string
    usuario?: string
    st_removido?: boolean
    id_pasta_pai?: number
    data_criacao?: string
    st_arquivo?: boolean
    tamanho?: string
    tipo_midia?: string
    nome_blob?: string
    status?: boolean
    selected?: boolean
}

const arquivos_gerais = '-1'

//atualiza arquivos individuais
function updateArquivo(iarq: any, arquivosProntos: any[]) {
    const pronto = arquivosProntos.find(arq => arq.id === iarq.id && arq.status === 'PRONTO')
    if (pronto) {
        return { ...iarq, status: pronto.status }
    }
    return iarq
}

//atualiza status dos arquivos
function updateFilesStatus(uploadedFiles: any[], arquivosProntos: any[]) {
    return uploadedFiles.map(item => {
        const updatedArquivos = item.arquivos.map((iarq: any) => updateArquivo(iarq, arquivosProntos))
        return { ...item, arquivos: updatedArquivos }
    })
}

const FileUpload: React.FC<FileUploadProps> = ({
    onSelectFolder,
    onMoveFolder,
    onSelectFile,
    folderUnselectedId,
    handleMessageErro,
    handleMessageSuccess,
    filesSelected,
    updatedFoldersFromChipsActions,
    onUploadedFilesChange,
    uploadedFiles,
    setUploadedFiles,
    profile,
    autoOpenUpload = false,
    onModalStateChange
}) => {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams ? true : false
    const queryClient = useQueryClient()
    const [idsFilesNotOK, setIdsFilesNotOK] = useState<string[]>([])
    const [opcaoSelecionada, setOpcaoSelecionada] = useState(arquivos_gerais)
    const [query, setQuery] = useState<string>('')
    const { downloadSingleFile, downloadFolderAsZip } = useFileDownload()
    const [trasitionFolderField, setTrasitionFolderField] = useState<boolean>(false)

    const [isSelectingFile, setIsSelectingFile] = useState<boolean>(false)

    const [listKey, setListKey] = useState(0)
    const { updateFolderFiles, isAllFilesSelected } = useFile()
    const {
        getFolder,
        getSelectedFiles,
        unSelectFolder,
        filterFoldersAndFiles,
        addFolder,
        updateFolders,
        selectFiles,
        organizeFolders,
        closeAllFolders
    } = useFolder()

    const {
        mutateCreateFolder,
        mutateDeleteFolder,
        mutateEditFolder,
        mutateDeleteFile,
        mutateDeleteFiles,
        mutateEditFile
    } = useFileUploadMutations({ onSuccess: handleMessageSuccess, onError: handleMessageErro })

    const { handleSelectFile } = useFileSelection({
        uploadedFiles,
        setUploadedFiles,
        onUploadedFilesChange,
        onSelectFile,
        isAllFilesSelected,
        getSelectedFiles,
        setIsSelectingFile
    })

    const { handleFolderSelected } = useFolderSelection({
        uploadedFiles,
        setUploadedFiles,
        onUploadedFilesChange,
        onSelectFile,
        getSelectedFiles
    })

    const { handleMovedFile } = useFileMoved({
        uploadedFiles,
        setUploadedFiles,
        onUploadedFilesChange,
        handleMessageSuccess
    })

    const { handleMovedFileBulk } = useFileMoveBulk({
        uploadedFiles,
        setUploadedFiles,
        onUploadedFilesChange,
        handleMessageSuccess
    })

    const { updateChips } = useUpdateChips({
        getSelectedFiles,
        onMoveFolder
    })

    const { handleDeleteFiles, handleDeleteFile } = useFileDeletion({
        uploadedFiles,
        setUploadedFiles,
        onUploadedFilesChange,
        mutateDeleteFiles,
        updateChips,
        mutateDeleteFile,
        queryClient
    })

    useEffect(() => {
        if (uploadedFiles) {
            const newIdsNotOK: string[] = []
            uploadedFiles.forEach(folder => {
                folder.arquivos.forEach(arquivo => {
                    if (arquivo.id && arquivo.status !== 'PRONTO') {
                        newIdsNotOK.push(arquivo.id)
                    }
                })
            })

            setIdsFilesNotOK(Array.from(new Set(newIdsNotOK)))
            onUploadedFilesChange(uploadedFiles)
        } // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [onUploadedFilesChange, uploadedFiles])

    useEffect(() => {
        if (isSelectingFile) {
            return
        }

        const updatedFolders = selectFiles(uploadedFiles, filesSelected)
        setUploadedFiles(updatedFolders)
        onUploadedFilesChange(updatedFolders)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [filesSelected, isSelectingFile])

    useEffect(() => {
        const updatedFolders = unSelectFolder(folderUnselectedId, uploadedFiles)
        setUploadedFiles(updatedFolders)
        onUploadedFilesChange(updatedFolders)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [folderUnselectedId])

    useEffect(() => {
        if (isSelectingFile) {
            return
        }

        if (updatedFoldersFromChipsActions && updatedFoldersFromChipsActions.length > 0) {
            return
        }

        const updatedFolders = selectFiles(uploadedFiles, filesSelected)
        setUploadedFiles(updatedFolders)
        onUploadedFilesChange(updatedFolders)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [filesSelected, isSelectingFile])

    useEffect(() => {
        if (filesSelected && filesSelected.length > 0 && uploadedFiles && uploadedFiles.length > 0) {
            const updatedFolders = selectFiles(uploadedFiles, filesSelected)
            setUploadedFiles(updatedFolders)
        }
    }, [uploadedFiles.length])

    //processar dados do polling
    const processPollingData = (data: any) => {
        if (!data?.arquivos) return

        const arquivosProntos = data.arquivos.filter((arq: any) => arq.status === 'PRONTO')

        if (arquivosProntos.length === 0) return

        setUploadedFiles(updateFilesStatus(uploadedFiles, arquivosProntos))

        const prontosIdSet = new Set(arquivosProntos.map((arq: any) => arq.id))

        setIdsFilesNotOK(prev => prev.filter(p => !prontosIdSet.has(p)))
    }

    const pollingQuery = useQuery({
        queryKey: ['polling-check-file-status'],
        queryFn: () => listFilesByIds(idsFilesNotOK),
        enabled: idsFilesNotOK && idsFilesNotOK.length > 0,
        refetchInterval: 1000 * 60 // 1 min
    })

    useEffect(() => {
        if (pollingQuery.data) {
            processPollingData(pollingQuery.data)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [pollingQuery.dataUpdatedAt])

    const onFilterChange = (text: string) => {
        setQuery(text)
    }

    const saveNewFolder = async (folderName: string) => {
        const response = await mutateCreateFolder.mutateAsync(folderName)

        const updatedFolders = addFolder(uploadedFiles, response.data.pasta)

        if (response.data.status) {
            const organized = organizeFolders(updatedFolders)
            queryClient.setQueryData(['listFolders'], organized)
            setUploadedFiles(organized)
            onUploadedFilesChange(updatedFolders)
            setOpcaoSelecionada(response.data.pasta.id)
        }
    }

    const handleDeleteFolder = async (folderId: string) => {
        setIsSelectingFile(true) // bloqueia os useEffects de filesSelected durante o a await

        const response = await mutateDeleteFolder.mutateAsync(folderId)

        if (response?.status) {
            const folderToDelete = uploadedFiles.find(folder => String(folder.id) === String(folderId))
            const fileIdsToRemove = folderToDelete?.arquivos?.map((file: any) => file.id) ?? []

            const updatedFolders = uploadedFiles.filter(folder => String(folder.id) !== String(folderId))

            const updatedFilesSelected = filesSelected
                .map(f => ({
                    ...f,
                    selected_files: f.selected_files.filter(
                        file => String(file.id_pasta_pai) !== String(folderId) && !fileIdsToRemove.includes(file.id)
                    )
                }))
                .filter(f => f.selected_files.length > 0)

            queryClient.setQueryData(['listFolders'], updatedFolders)
            setUploadedFiles(updatedFolders)
            onUploadedFilesChange(updatedFolders)
            onSelectFile(updatedFilesSelected)

            if (String(opcaoSelecionada) === String(folderId)) {
                setOpcaoSelecionada(arquivos_gerais)
            }
        }

        setIsSelectingFile(false)
    }

    const handleEditFolder = async (folder: IFolder) => {
        try {
            await mutateEditFolder.mutateAsync(folder)
            const updatedFolders = updateFolders(uploadedFiles, folder)
            setUploadedFiles(organizeFolders(updatedFolders))
            onUploadedFilesChange(updatedFolders)
            return true
        } catch (error: any) {
            console.error('Erro completo:', error.response?.data)
            return false
        }
    }

    const handleEditFile = async (file: IFile) => {
        try {
            await mutateEditFile.mutateAsync(file)
            const folder = getFolder(uploadedFiles, file.id_pasta_pai)
            const updatedFolder = updateFolderFiles(folder, file)
            const updatedFolders = updateFolders(uploadedFiles, updatedFolder)

            setUploadedFiles(organizeFolders(updatedFolders))
            onUploadedFilesChange(updatedFolders)
            return true
        } catch (error: any) {
            console.error('Erro completo:', error.response?.data)
            return false
        }
    }

    const handleDownloadFile = async (file: any, transcricao?: boolean, ata?: boolean) => {
        try {
            await downloadSingleFile(
                {
                    id: file.id,
                    nome: file.nome
                },
                transcricao,
                ata
            )
        } catch (error) {
            console.error('Erro ao baixar o arquivo:', error)
            handleMessageErro('Erro ao baixar o arquivo')
        }
    }

    const handleDownloadFolder = async (folder: any) => {
        try {
            await downloadFolderAsZip({
                id: folder.id,
                nome: folder.nome
            })
        } catch (error) {
            console.error('Erro ao baixar a pasta:', error)
            handleMessageErro('Erro ao baixar a pasta')
        }
    }

    const handleDeleteFilesFromDifferentFolders = async () => {
        const fileIds = filesSelected.flatMap(folder => folder.selected_files.map(file => file.id))

        const emptyFolderIds = filesSelected
            .filter(f => f.selected_files.length === 0)
            .map(f => f.folder_id)
            .filter((id): id is string => id !== undefined)

        if (fileIds.length === 0 && emptyFolderIds.length === 0) {
            return
        }

        try {
            if (fileIds.length > 0) {
                await mutateDeleteFiles.mutateAsync(fileIds)
            }
            if (emptyFolderIds.length > 0) {
                for (const folderId of emptyFolderIds) {
                    await mutateDeleteFolder.mutateAsync(folderId)
                }
            }
            let updatedFolders = uploadedFiles
                .filter(folder => !emptyFolderIds.includes(folder.id))
                .map(folder => ({
                    ...folder,
                    selected: false,
                    open: false,
                    arquivos: folder.arquivos
                        .filter(file => !fileIds.includes(file.id))
                        .map(file => ({
                            ...file,
                            selected: false
                        }))
                }))
            updatedFolders = closeAllFolders(updatedFolders)

            setUploadedFiles(updatedFolders)
            onUploadedFilesChange(updatedFolders)
            updateChips(updatedFolders)
            setListKey(prevKey => prevKey + 1)

            await queryClient.invalidateQueries({ queryKey: ['listFolders'] })

            const message =
                fileIds.length > 0 && emptyFolderIds.length > 0
                    ? `${fileIds.length} arquivo(s) e ${emptyFolderIds.length} pasta(s) excluídos`
                    : fileIds.length > 0
                    ? 'Arquivos excluídos'
                    : 'Pastas excluídas'

            handleMessageSuccess(message)
        } catch (error) {
            console.error('Erro ao excluir:', error)
            handleMessageErro('Erro ao excluir itens selecionados')
        }
    }

    const filteredUploadedFiles = query !== '' ? filterFoldersAndFiles(uploadedFiles, query) : uploadedFiles

    const handleMoveFilesFromDifferentFolders = async (data: any, destinationFolderId: string) => {
        const { mensagem, itens, itens_com_erros } = data

        if (itens_com_erros?.length > 0) {
            handleMessageErro(itens_com_erros[0].erro)
            return
        }

        try {
            await queryClient.invalidateQueries({ queryKey: ['listFolders'] })
            await queryClient.refetchQueries({ queryKey: ['listFolders'] })

            const freshFolders = queryClient.getQueryData<IFolder[]>(['listFolders'])

            if (freshFolders) {
                const organized = organizeFolders(freshFolders).map(folder => ({
                    ...folder,
                    selected: false,
                    open: folder.id.toString() === destinationFolderId.toString(),
                    arquivos: folder.arquivos.map(file => ({ ...file, selected: false }))
                }))

                setUploadedFiles(organized)
                onUploadedFilesChange(organized)
                updateChips(organized)
                setListKey(prevKey => prevKey + 1)
            }

            onSelectFile([])
            handleMessageSuccess(mensagem ?? 'Arquivos movidos com sucesso')
        } catch (error) {
            console.error('Erro ao mover arquivos:', error)
            handleMessageErro('Erro ao mover arquivos')
        }
    }

    return (
        <Box className='file-upload'>
            <Box className={`file-upload__scroll ${inTeams ? 'file-upload__scroll__teams' : ''}`}>
                <UploadDropDown
                    uploadedFiles={uploadedFiles}
                    setUploadedFiles={setUploadedFiles}
                    opcaoSelecionada={opcaoSelecionada}
                    setOpcaoSelecionada={setOpcaoSelecionada}
                    updateChips={updateChips}
                    handleMessageSuccess={handleMessageSuccess}
                    handleMessageErro={handleMessageErro}
                    onSelectFolder={onSelectFolder}
                    saveNewFolder={saveNewFolder}
                    profile={profile}
                    setTrasitionFolderField={setTrasitionFolderField}
                    trasitionFolderField={trasitionFolderField}
                    autoOpenUpload={autoOpenUpload}
                    onModalStateChange={onModalStateChange}
                />

                <Box role='tabpanel'>
                    <FilterField
                        query=''
                        title={formatMessage('label.arquivosPastas')}
                        placeholder={formatMessage('label.buscararquivosPasta')}
                        icon_position='end'
                        onFilterChange={onFilterChange}
                        showTooltip={true}
                        tooltipText={formatMessage('label.buscararquivosPasta')}
                    />
                </Box>

                {query !== '' && filteredUploadedFiles.length === 0 ? (
                    <Box className='file-upload__nenhum-arquivo'>
                        <Box className='file-upload__nenhum-arquivo-icon'>
                            <span className='icon-search' />
                        </Box>
                        <p className='file-upload__nenhum-arquivo-title'>Nenhum resultado encontrado</p>
                        <Box className='file-upload__nenhum-arquivo-subtitle'>
                            Que tal tentar novamente com outras palavras?
                        </Box>
                    </Box>
                ) : (
                    <Box className='list-folder'>
                        <ListFoldersCustom
                            key={listKey}
                            filteredFolder={filteredUploadedFiles}
                            onSelectFolder={handleFolderSelected}
                            handleDeleteFolder={handleDeleteFolder}
                            handleEditFolder={handleEditFolder}
                            handleDownloadFolder={handleDownloadFolder}
                            handleDeleteFiles={handleDeleteFiles}
                            handleMovedFileBulk={handleMovedFileBulk}
                            onSelectFile={handleSelectFile}
                            handleEditFile={handleEditFile}
                            handleDeleteFile={handleDeleteFile}
                            handleDownloadFile={handleDownloadFile}
                            handleMovedFile={handleMovedFile}
                            profile={profile}
                            filesSelected={filesSelected}
                            handleDeleteFilesFromDifferentFolders={handleDeleteFilesFromDifferentFolders}
                            handleMoveFilesFromDifferentFolders={handleMoveFilesFromDifferentFolders}
                        />
                    </Box>
                )}
            </Box>
        </Box>
    )
}

export default FileUpload
