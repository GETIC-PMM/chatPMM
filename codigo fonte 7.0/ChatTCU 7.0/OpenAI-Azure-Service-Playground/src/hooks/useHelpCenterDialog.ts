import { useState } from 'react'
import { v4 } from 'uuid'

interface FileWithId {
    id: string
    file: File
}

export interface HelpCenterFormData {
    description: string
    attachFiles: boolean
    shareContent: string
    allowContact: string
    files: File[]
}

export const useHelpCenterDialog = () => {
    const [description, setDescription] = useState('')
    const [attachFiles, setAttachFiles] = useState(false)
    const [shareContent, setShareContent] = useState('')
    const [allowContact, setAllowContact] = useState('')
    const [uploadedFiles, setUploadedFiles] = useState<FileWithId[]>([])
    const [dragActive, setDragActive] = useState(false)
    const [dragAccept, setDragAccept] = useState(false)
    const [dragReject, setDragReject] = useState(false)

    const allowedTypes = ['image/png', 'image/jpeg', 'image/jpg']

    const handleSubmit = (onSubmit: (data: HelpCenterFormData) => void) => {
        const formData: HelpCenterFormData = {
            description,
            attachFiles,
            shareContent,
            allowContact,
            files: uploadedFiles.map(fileItem => fileItem.file)
        }

        onSubmit(formData)
        resetForm()
    }

    const resetForm = () => {
        setDescription('')
        setAttachFiles(false)
        setShareContent('')
        setAllowContact('')
        setUploadedFiles([])
        setDragActive(false)
        setDragAccept(false)
        setDragReject(false)
    }

    const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
        const files = event.target.files
        if (files?.length) {
            const fileArray = Array.from(files).map(file => ({
                id: v4(),
                file
            }))
            setUploadedFiles(prev => [...prev, ...fileArray])
        }
    }

    const handleDrag = (e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        if (e.type === 'dragenter' || e.type === 'dragover') {
            setDragActive(true)
            const items = Array.from(e.dataTransfer?.items ?? [])
            const allValid = items.length > 0 && items.every(item => allowedTypes.includes(item.type))
            setDragAccept(allValid)
            setDragReject(items.length > 0 && !allValid)
        } else if (e.type === 'dragleave') {
            setDragActive(false)
            setDragAccept(false)
            setDragReject(false)
        }
    }

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        setDragActive(false)
        setDragAccept(false)
        setDragReject(false)

        if (e.dataTransfer.files?.[0]) {
            const files = Array.from(e.dataTransfer.files).map(file => ({
                id: v4(),
                file
            }))
            setUploadedFiles(prev => [...prev, ...files])
        }
    }

    const removeFile = (id: string) => {
        setUploadedFiles(prev => prev.filter(fileItem => fileItem.id !== id))
    }

    const formatFileSize = (bytes: number) => {
        if (bytes === 0) return '0 Bytes'
        const k = 1024
        const sizes = ['Bytes', 'KB', 'MB', 'GB']
        const i = Math.floor(Math.log(bytes) / Math.log(k))
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    }

    return {
        description,
        setDescription,
        attachFiles,
        setAttachFiles,
        shareContent,
        setShareContent,
        allowContact,
        setAllowContact,
        uploadedFiles,
        setUploadedFiles,
        dragActive,
        setDragActive,
        dragAccept,
        dragReject,
        handleSubmit,
        resetForm,
        handleFileSelect,
        handleDrag,
        handleDrop,
        removeFile,
        formatFileSize
    }
}
