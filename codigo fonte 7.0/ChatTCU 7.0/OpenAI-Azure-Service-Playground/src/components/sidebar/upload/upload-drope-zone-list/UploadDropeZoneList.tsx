import React, { useCallback, useState } from 'react'
import { FileRejection, useDropzone } from 'react-dropzone'
import { Box } from '@mui/material'
import './UploadDropZoneList.scss'
import { IUserInfo } from 'src/hooks/useUserInfo'
import { DragMessage } from 'src/components/sidebar/upload/upload-drop-zone/DragMessage'

interface IUploadDropZoneListProps {
    handleMessageErro: (errorMessage: { error: string; filesName: string[] }) => void
    onFilesSelected?: (acceptedFiles: File[]) => void
    profile?: IUserInfo
    desabledUpload?: boolean
    isGabiAgent?: boolean
    currentFilesCount?: number
}

export const UploadDropZoneList: React.FC<IUploadDropZoneListProps> = ({
    handleMessageErro,
    onFilesSelected,
    profile,
    desabledUpload,
    isGabiAgent,
    currentFilesCount = 0
}) => {
    const [files, setFiles] = useState<File[]>([])

    const onDrop = useCallback(
        (accepted: File[], rejected: FileRejection[]) => {
            if (isGabiAgent) {
                if (currentFilesCount > 0) {
                    handleMessageErro({
                        error: 'No Gabi, você pode carregar apenas 1 arquivo por vez',
                        filesName: accepted.map(f => f.name)
                    })
                    return
                }

                if (accepted.length > 1) {
                    const rejectedFiles = accepted.slice(1)
                    handleMessageErro({
                        error: 'No Gabi, você pode carregar apenas 1 arquivo por vez',
                        filesName: rejectedFiles.map(f => f.name)
                    })

                    accepted = [accepted[0]]
                }
            }

            if (isGabiAgent) {
                const allowedTypes = ['video/mp4', 'audio/mpeg', 'audio/wav']
                const allowedExtensions = ['.mp4', '.MP4', '.mp3', '.MP3', '.wav', '.WAV']

                const invalidAcceptedFiles = accepted.filter(file => {
                    const hasValidType = allowedTypes.includes(file.type)
                    const hasValidExtension = allowedExtensions.some(ext =>
                        file.name.toLowerCase().endsWith(ext.toLowerCase())
                    )
                    return !hasValidType && !hasValidExtension
                })

                if (invalidAcceptedFiles.length > 0) {
                    handleMessageErro({
                        error: 'Tipo de arquivo não permitido (MP4, MP3, WAV)',
                        filesName: invalidAcceptedFiles.map(f => f.name)
                    })
                    return
                }
            }

            // valida arquivos inválidos padrão
            const invalidFiles = rejected.filter(
                rejection => rejection.errors.length > 0 && rejection.errors[0].code === 'file-invalid-type'
            )

            if (invalidFiles.length > 0) {
                const errorMessage = isGabiAgent
                    ? 'Tipo de arquivo não permitido (MP4, MP3, WAV)'
                    : 'Tipo de arquivo não permitido (PDF, XLSX, DOCX, CSV)'
                handleMessageErro({
                    error: errorMessage,
                    filesName: invalidFiles.map(r => r.file.name)
                })
                return
            }

            setFiles(prev => [...accepted, ...prev])

            onFilesSelected?.([...accepted, ...files])
        },
        [handleMessageErro, onFilesSelected, files, isGabiAgent, currentFilesCount]
    )

    const gabiFileTypes = {
        'video/mp4': ['.mp4', '.MP4'],
        'audio/mpeg': ['.mp3', '.MP3'],
        'audio/wav': ['.wav', '.WAV']
    }

    const defaultFileTypes = {
        'application/pdf': ['.pdf', '.PDF'],
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx', '.DOCX'],
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx', '.XLSX'],
        'text/csv': ['.csv', '.CSV'],
        'audio/mpeg': ['.mp3', '.MP3'],
        'video/mp4': ['.mp4', '.MP4']
    }

    const acceptedFileTypes = isGabiAgent ? gabiFileTypes : defaultFileTypes

    const { getRootProps, getInputProps, isDragActive, isDragReject, isDragAccept } = useDropzone({
        onDrop,
        accept: acceptedFileTypes,
        disabled: desabledUpload
    })

    const whatClassName = () => {
        if (isDragAccept) return 'dragActive'
        if (isDragReject) return 'dragReject'
        return ''
    }

    return (
        <Box
            data-testid='dropzone-box'
            className={`dropzone ${whatClassName()}`}
            {...getRootProps()}>
            <input
                data-testid='dropzone'
                {...getInputProps()}
            />
            <DragMessage
                isDragAccept={isDragAccept}
                isDragActive={isDragActive}
                isDragReject={isDragReject}
                profile={profile}
                desabledUpload={desabledUpload}
                isGabiAgent={isGabiAgent}
            />
        </Box>
    )
}
