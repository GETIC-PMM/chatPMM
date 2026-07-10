import { useRef, useState, useEffect } from 'react'
import FileUpload from '../sidebar/upload/fileupload/FileUpload'
import { ISelectedFiles } from '../../shared/interfaces/SelectedFiles'
import { IFolder } from '../../shared/interfaces/Folder'
import { IUserInfo } from '../../hooks/useUserInfo'
import { useUpload } from '../../hooks/useUpload'
import { AgentModel } from '../../shared/interfaces/AgentModel'
import {
    atualizaBasesConhecimentosSelecionadoNoCache,
    getBasesConhecimentosByValue
} from '../sidebar/history/BasesConhecimentosAccordion'
import { useQueryClient } from '@tanstack/react-query'
import { useAlert } from '../../context/AlertContext'

interface IUploadWrapperProps {
    profile: IUserInfo
    updatedFoldersFromChipsActions: IFolder[]
    filesSelected: ISelectedFiles[]
    setFilesSelected: React.Dispatch<React.SetStateAction<ISelectedFiles[]>>
    setSelectedAgent: any
    selectedAgent: AgentModel | null | undefined
    autoOpenUpload?: boolean
    onModalStateChange?: (isOpen: boolean) => void
}

const UploadWrapper: React.FC<IUploadWrapperProps> = ({
    updatedFoldersFromChipsActions,
    filesSelected,
    setFilesSelected,
    profile,
    setSelectedAgent,
    selectedAgent,
    autoOpenUpload = false,
    onModalStateChange
}) => {
    const [foldersSelected, setFoldersSelected] = useState<IFolder[]>([])
    const [folderUnselected] = useState<any>()

    const queryClient = useQueryClient()
    const foldersRef = useRef<IFolder[]>(foldersSelected)
    const { uploadedFiles, setUploadedFiles } = useUpload()
    const { handleAlert } = useAlert()

    useEffect(() => {
        if (uploadedFiles && uploadedFiles.length > 0) {
            const closedFolders = uploadedFiles.map(folder => ({
                ...folder,
                open: false
            }))
            setUploadedFiles(closedFolders)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [])

    const handleFileSelection = (selectedFiles: ISelectedFiles[]) => {
        setFilesSelected(selectedFiles)
        if (selectedAgent?.valueAgente) {
            setSelectedAgent(getBasesConhecimentosByValue(queryClient, null))
            atualizaBasesConhecimentosSelecionadoNoCache(queryClient, getBasesConhecimentosByValue(queryClient, null))
        }
    }

    const handleMessageSuccess = (message: string) => {
        if (message?.length > 0) {
            handleAlert('success', message, 6000)
        }
    }

    const handleMessageError = (message: string) => {
        handleAlert('error', message, 6000)
    }

    const handleMoveFolder = (selectedFiles: ISelectedFiles[]) => {
        setFilesSelected(selectedFiles)
    }

    const handleFolderSelection = (folders: any) => {
        setFoldersSelected(folders)
    }

    const updateFolders = (folders: IFolder[]) => {
        foldersRef.current = folders
    }

    return (
        <FileUpload
            filesSelected={filesSelected}
            onSelectFolder={handleFolderSelection}
            onMoveFolder={handleMoveFolder}
            onSelectFile={handleFileSelection}
            folderUnselectedId={folderUnselected}
            handleMessageSuccess={handleMessageSuccess}
            handleMessageErro={handleMessageError}
            onUploadedFilesChange={updateFolders}
            updatedFoldersFromChipsActions={updatedFoldersFromChipsActions}
            uploadedFiles={uploadedFiles}
            setUploadedFiles={setUploadedFiles}
            profile={profile}
            autoOpenUpload={autoOpenUpload}
            onModalStateChange={onModalStateChange}
        />
    )
}

export default UploadWrapper
