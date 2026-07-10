import React, { createContext, useContext, useState, ReactNode, useMemo } from 'react'
import { IUploadedFile } from 'src/infrastructure/utils/types'

interface UploadModalContextType {
    isUploadModalExternalCalled: boolean
    setIsUploadModalExternalCalled: (value: boolean) => void
    filesInUpload: IUploadedFile[]
    setFilesInUpload: React.Dispatch<React.SetStateAction<IUploadedFile[]>>
    filesInPreparing: IUploadedFile[]
    setFilesInPreparing: React.Dispatch<React.SetStateAction<IUploadedFile[]>>
    filesInError: any[]
    setFilesInError: React.Dispatch<React.SetStateAction<any[]>>
    filesInSuccess: IUploadedFile[]
    setFilesInSuccess: React.Dispatch<React.SetStateAction<IUploadedFile[]>>
}

const UploadModalContext = createContext<UploadModalContextType | undefined>(undefined)

interface UploadModalProviderProps {
    children: ReactNode
}

export const UploadModalProvider: React.FC<UploadModalProviderProps> = ({ children }) => {
    const [isUploadModalExternalCalled, setIsUploadModalExternalCalled] = useState<boolean>(false)

    const [filesInUpload, setFilesInUpload] = useState<IUploadedFile[]>([])
    const [filesInPreparing, setFilesInPreparing] = useState<IUploadedFile[]>([])
    const [filesInError, setFilesInError] = useState<any[]>([])
    const [filesInSuccess, setFilesInSuccess] = useState<IUploadedFile[]>([])

    const value = useMemo(
        () => ({
            isUploadModalExternalCalled,
            setIsUploadModalExternalCalled,
            filesInUpload,
            setFilesInUpload,
            filesInPreparing,
            setFilesInPreparing,
            filesInError,
            setFilesInError,
            filesInSuccess,
            setFilesInSuccess
        }),
        [isUploadModalExternalCalled, filesInUpload, filesInPreparing, filesInError, filesInSuccess]
    )

    return <UploadModalContext.Provider value={value}>{children}</UploadModalContext.Provider>
}

export const useUploadModal = (): UploadModalContextType => {
    const context = useContext(UploadModalContext)
    if (context === undefined) {
        throw new Error('useUploadModal must be used within a UploadModalProvider')
    }
    return context
}
