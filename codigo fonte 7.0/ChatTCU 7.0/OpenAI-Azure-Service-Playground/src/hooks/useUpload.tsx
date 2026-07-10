import { useQuery } from '@tanstack/react-query'
import { listFolders } from '../infrastructure/api'
import { useFolder } from './useFolder'
import { IFolder } from '../shared/interfaces/Folder'
import { useEffect, useState } from 'react'

interface IUseUpload {
    uploadedFiles: IFolder[]
    setUploadedFiles: (files: IFolder[]) => void
}

export const useUpload = (): IUseUpload => {
    const [uploadedFiles, setUploadedFiles] = useState<IFolder[]>([])
    const { organizeFolders } = useFolder()

    const { data } = useQuery({
        queryKey: ['listFolders'],
        queryFn: listFolders,
        cacheTime: Infinity,
        staleTime: Infinity
    })

    useEffect(() => {
        if (data && data.length > 0) {
            setUploadedFiles(organizeFolders(data))
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [data])

    return {
        uploadedFiles,
        setUploadedFiles
    }
}
