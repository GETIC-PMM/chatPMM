import { useState } from 'react'
import { SelectChangeEvent } from '@mui/material'
import { IFolder } from '../shared/interfaces/Folder'
import { moveFile } from '../infrastructure/api'
import { MoveCopyFilesApiResponse } from '../components/folder-actions-menu/FolderActionsMenu'

interface UseFileModalProps {
    handleOpenModal: (isOpen: boolean) => void
    file: any | null
    filteredFolder: any[]
    onMoveFile: (data: any | false, oldFile: any, oldFolderUpdated: any) => void
}

export const useFileModal = ({ handleOpenModal, file, filteredFolder, onMoveFile }: UseFileModalProps) => {
    const [selectedFolder, setSelectedFolder] = useState<string>('')
    const [openModalFileExists, setOpenModalFileExists] = useState<boolean>(false)
    const [titleMessageExists, setTitleMessageExists] = useState<string>('')
    const [messageExistsFile, setMessageExistsFile] = useState<string>('')
    const [showCancelButton, setShowCancelButton] = useState<boolean>(false)
    const [showProgress, setShowProgress] = useState<boolean>(false)
    const [isLoading, setIsLoading] = useState<boolean>(false)

    const isFolder = !file.st_arquivo

    const handleClose = () => {
        setSelectedFolder('')
        handleOpenModal(false)
    }

    const handleFolderChange = (event: SelectChangeEvent<string>) => {
        setSelectedFolder(event.target.value)
    }

    const onMoveFileIsFolderChange = async (folderFiles: any) => {
        const movedResults: MoveCopyFilesApiResponse = await moveFile(folderFiles, selectedFolder)

        const filesMoved = movedResults.itens.map(item => item.id)

        const oldFolderUpdated: IFolder = {
            ...file,
            arquivos: file.arquivos.filter(arquivo => !filesMoved.includes(arquivo.id))
        }

        setSelectedFolder('')
        setShowProgress(false)
        handleOpenModal(false)
        onMoveFile(movedResults, selectedFolder, oldFolderUpdated)
    }

    const onMoveFileChange = async () => {
        const movedFile = await moveFile([file.id], selectedFolder)
        setSelectedFolder('')
        setShowProgress(false)
        setIsLoading(false)
        handleOpenModal(false)
        onMoveFile(movedFile, file, null)
    }

    const processFiles = async () => {
        setOpenModalFileExists(false)
        setShowProgress(true)
        if (isFolder) {
            const folderFiles = file.arquivos.filter(arquivo => arquivo.selected).map(arquivo => arquivo.id)
            await onMoveFileIsFolderChange(folderFiles)
        } else {
            await onMoveFileChange()
        }
    }

    const handleConfirm = async () => {
        try {
            if (!selectedFolder || !file) {
                console.error('Pasta ou arquivo não selecionado.')
                return
            }

            if (isFolder) {
                const selectedFiles = file.arquivos.filter(arquivo => arquivo.selected)
                if (selectedFiles.length < 1) {
                    setTitleMessageExists('Erro')
                    setMessageExistsFile('Para mover, selecione pelo menos um arquivo.')
                    setOpenModalFileExists(true)
                    setShowCancelButton(false)
                    return
                }
            }
            setIsLoading(true)
            await processFiles()
            // setOpenModalFileExists(false)
            // setShowProgress(true)
        } catch (error) {
            console.error('Erro ao mover o arquivo:', error)
            setShowProgress(false)
            setIsLoading(false)
        }
    }

    return {
        selectedFolder,
        openModalFileExists,
        titleMessageExists,
        messageExistsFile,
        showCancelButton,
        showProgress,
        isFolder,
        isLoading,
        handleClose,
        handleConfirm,
        handleFolderChange,
        setOpenModalFileExists
    }
}
