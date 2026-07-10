import { IFolder } from '../shared/interfaces/Folder'
import { ISelectedFiles } from '../shared/interfaces/SelectedFiles'

interface UseFolderSelectionProps {
    uploadedFiles: IFolder[]
    onSelectFile: (selectedFiles: ISelectedFiles[]) => void
    onUploadedFilesChange: (updatedFiles: IFolder[]) => void
    setUploadedFiles: React.Dispatch<React.SetStateAction<IFolder[]>>
    getSelectedFiles: (folders: IFolder[]) => ISelectedFiles[]
}

export const useFolderSelection = ({
    uploadedFiles,
    onSelectFile,
    onUploadedFilesChange,
    setUploadedFiles,
    getSelectedFiles
}: UseFolderSelectionProps) => {
    const handleFolderSelected = (folderSelect: any) => {
        const folderSelected = uploadedFiles.find(folder => folder.id === folderSelect.id)
        if (!folderSelected) return

        const newSelectedState = !folderSelected.selected

        if (folderSelected.arquivos && folderSelected.arquivos.length > 0) {
            folderSelected.arquivos = folderSelected.arquivos.map(file => {
                file.selected = newSelectedState
                return file
            })
        }

        const folders = uploadedFiles.map(folder => {
            if (folder.id === folderSelect.id) return { ...folderSelected, selected: newSelectedState, open: true }
            return folder
        })

        /* Retorna os arquivos e pastas selecionados para mostrar no chip */
        const selectedFiles: ISelectedFiles[] = getSelectedFiles(folders)
        onSelectFile(selectedFiles)

        setUploadedFiles(folders)
        onUploadedFilesChange(folders)
    }

    return { handleFolderSelected }
}
