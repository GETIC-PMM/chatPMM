import './Upload.scss'

import { useRef, useState } from 'react'
import FileUpload from './fileupload/FileUpload'
import { ISelectedFiles } from '../../../shared/interfaces/SelectedFiles'
import { IFolder } from '../../../shared/interfaces/Folder'

import { IUserInfo } from '../../../hooks/useUserInfo'
import { useUpload } from '../../../hooks/useUpload'
import { AgentModel } from '../../../shared/interfaces/AgentModel'
import {
    atualizaBasesConhecimentosSelecionadoNoCache,
    getBasesConhecimentosByValue
} from '../history/BasesConhecimentosAccordion'
import { useQueryClient } from '@tanstack/react-query'
import { useAlert } from '../../../context/AlertContext'

interface IUploadProps {
    profile: IUserInfo
    updatedFoldersFromChipsActions: IFolder[]
    filesSelected: ISelectedFiles[]
    setFilesSelected: React.Dispatch<React.SetStateAction<ISelectedFiles[]>>
    setSelectedAgent: any
    selectedAgent: AgentModel | null | undefined
}

const Upload: React.FC<IUploadProps> = ({
    updatedFoldersFromChipsActions,
    filesSelected,
    setFilesSelected,
    profile,
    setSelectedAgent,
    selectedAgent
}) => {
    const [foldersSelected, setFoldersSelected] = useState<IFolder[]>([])
    const [folderUnselected] = useState<any>()

    const queryClient = useQueryClient()

    const foldersRef = useRef<IFolder[]>(foldersSelected)

    const { uploadedFiles, setUploadedFiles } = useUpload()

    const { handleAlert } = useAlert()

    const handleFileSelection = (selectedFiles: ISelectedFiles[]) => {
        setFilesSelected(selectedFiles)
        if (selectedAgent?.valueAgente) {
            setSelectedAgent(getBasesConhecimentosByValue(queryClient, null))
            atualizaBasesConhecimentosSelecionadoNoCache(queryClient, getBasesConhecimentosByValue(queryClient, null))
        }
    }

    const handleMessageSucess = (message: string) => {
        if (message?.length > 0) {
            handleAlert('success', message, 6000)
        }
    }

    const handleMessageErro = (message: string) => {
        handleAlert('error', message, 6000)
    }

    const handleMoveFolder = (selectedFiles: ISelectedFiles[]) => {
        setFilesSelected(selectedFiles)
    }

    const handleFolderSelection = folders => {
        setFoldersSelected(folders)
    }

    const updateFolders = (folders: IFolder[]) => {
        foldersRef.current = folders

        // Atualiza o cache do React Query
        queryClient.setQueryData(['listFolders'], folders)
    }
    return (
        <FileUpload
            filesSelected={filesSelected}
            onSelectFolder={handleFolderSelection}
            onMoveFolder={handleMoveFolder}
            onSelectFile={handleFileSelection}
            folderUnselectedId={folderUnselected}
            handleMessageSuccess={handleMessageSucess}
            handleMessageErro={handleMessageErro}
            onUploadedFilesChange={updateFolders}
            updatedFoldersFromChipsActions={updatedFoldersFromChipsActions}
            uploadedFiles={uploadedFiles}
            setUploadedFiles={setUploadedFiles}
            profile={profile}
        />
    )
}

export default Upload
