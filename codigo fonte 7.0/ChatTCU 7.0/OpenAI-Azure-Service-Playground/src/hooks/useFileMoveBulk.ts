import { IFolder } from '../shared/interfaces/Folder'
import { useFolder } from './useFolder'
import { useQueryClient } from '@tanstack/react-query'

interface UseFileMoveBulkProps {
    uploadedFiles: IFolder[]
    setUploadedFiles: (folders: IFolder[]) => void
    onUploadedFilesChange: (folders: IFolder[]) => void
    handleMessageSuccess: (message: string, show?: boolean) => void
}

export function addMovedFilesToFolder(folder: IFolder, movedFiles: any[]): IFolder {
    if (movedFiles.length > 0 && folder.id.toString() === movedFiles[0].id_pasta_pai.toString()) {
        const novosArquivos = movedFiles
            .filter(movedFile => !folder.arquivos.some(file => file.id === movedFile.id))
            .map(movedFile => ({ ...movedFile, selected: false, show: true }))
        return { ...folder, arquivos: [...folder.arquivos, ...novosArquivos] }
    }
    return folder
}

export function updateOldFolder(folder: IFolder, oldFolderUpdated: IFolder): IFolder {
    if (folder.id.toString() === oldFolderUpdated.id.toString()) {
        return {
            ...oldFolderUpdated,
            selected: false,
            open: false,
            arquivos: oldFolderUpdated.arquivos.map(arquivo => ({ ...arquivo, selected: false }))
        }
    }
    return folder
}

export function openSelectedFolder(folder: IFolder, selectedFolder: any): IFolder {
    if (folder.id.toString() === selectedFolder.toString()) {
        return { ...folder, open: true }
    }
    return folder
}

export function markFilesUploaded(folder: IFolder): IFolder {
    return {
        ...folder,
        arquivos: folder.arquivos.map(file => ({ ...file, uploaded: true }))
    }
}

export const useFileMoveBulk = ({
    uploadedFiles,
    setUploadedFiles,
    onUploadedFilesChange,
    handleMessageSuccess
}: UseFileMoveBulkProps) => {
    const queryClient = useQueryClient()
    const { organizeFolders } = useFolder()

    const handleMovedFileBulk = async (
        movedFiles: any[],
        selectedFolder: any,
        oldFolderUpdated: IFolder,
        mensagem: string
    ) => {
        if (movedFiles.length <= 0) {
            return
        }

        const updatedFolders: IFolder[] = uploadedFiles.map(folder => {
            let updated = folder
            updated = addMovedFilesToFolder(updated, movedFiles)
            updated = updateOldFolder(updated, oldFolderUpdated)
            updated = openSelectedFolder(updated, selectedFolder)
            updated = markFilesUploaded(updated)
            if (!updated.arquivos.length) updated = { ...updated, open: false }
            return updated
        })

        const organizedFolders = organizeFolders(updatedFolders)
        setUploadedFiles(organizedFolders)
        onUploadedFilesChange(organizedFolders)
        queryClient.setQueryData(['listFolders'], organizedFolders)
        handleMessageSuccess(mensagem, true)
    }

    return { handleMovedFileBulk }
}
