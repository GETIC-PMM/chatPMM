import { IFile, IFolder } from '../shared/interfaces/Folder'
import { useFolder } from './useFolder'
import { useQueryClient } from '@tanstack/react-query'

interface UseFileMovedProps {
    uploadedFiles: IFolder[]
    setUploadedFiles: (folders: IFolder[]) => void
    onUploadedFilesChange: (folders: IFolder[]) => void
    handleMessageSuccess: (message: string, show?: boolean) => void
}

export const useFileMoved = ({
    uploadedFiles,
    setUploadedFiles,
    onUploadedFilesChange,
    handleMessageSuccess
}: UseFileMovedProps) => {
    const queryClient = useQueryClient()
    const { getFolder, organizeFolders } = useFolder()
    const handleMovedFile = async (movedFile: any, oldFile: any, mensagem: string) => {
        const folderFiltered = getFolder(uploadedFiles, oldFile.id_pasta_pai.toString())
        const folderSelected = getFolder(uploadedFiles, movedFile.id_pasta_pai.toString())

        if (folderSelected !== undefined && folderFiltered !== undefined) {
            const wasSelected = oldFile.selected === true

            const file: IFile = {
                ...movedFile,
                selected: wasSelected,
                uploaded: true,
                show: true
            }

            const updatedFolderSelected = {
                ...folderSelected,
                open: true,
                arquivos: [...folderSelected.arquivos, file]
            }

            const updatedFolderFiltered = {
                ...folderFiltered,
                arquivos: folderFiltered.arquivos.filter(arquivo => arquivo.id !== oldFile.id)
            }

            const updatedFolders: IFolder[] = uploadedFiles.map(folder => {
                if (folder.id.toString() === updatedFolderSelected.id.toString()) {
                    return updatedFolderSelected
                }
                if (folder.id.toString() === updatedFolderFiltered.id.toString()) {
                    return updatedFolderFiltered
                }
                return folder
            })

            const organizedFolders = organizeFolders(updatedFolders)
            setUploadedFiles(organizedFolders)
            onUploadedFilesChange(organizedFolders)
            queryClient.setQueryData(['listFolders'], organizedFolders)
            handleMessageSuccess(mensagem, true)
        }
    }

    return { handleMovedFile }
}
