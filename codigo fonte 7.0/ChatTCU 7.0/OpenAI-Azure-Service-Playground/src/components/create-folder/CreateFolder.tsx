import React, { useState, useEffect } from 'react'
import { ButtonUnio } from 'src/design-system'

import { TextField } from '@mui/material'

import './CreateFolder.scss'

interface CreateFolderProps {
    folderName?: string | null
    setFolderName?: (folderName: string) => void
    handleCreateFolder: (folderName: string) => void
    handleTrasitionField: () => void
}

const MAX_TITLE_LENGTH = 40

const CreateFolder: React.FC<CreateFolderProps> = ({
    folderName,
    setFolderName,
    handleCreateFolder,
    handleTrasitionField
}) => {
    const [initialTitle, setInitialTitle] = useState<string>('')
    const [errorMessage, setErrorMessage] = useState<string>('')

    const [localFolderName, setLocalFolderName] = useState(folderName ?? '')
    const currentName = folderName ?? localFolderName

    const handleCreateTitle = async (folderName: string) => {
        handleCreateFolder(folderName)
        if (setFolderName) {
            setFolderName(folderName)
            setFolderName(initialTitle)
        }
        setInitialTitle(folderName)
        handleTrasitionField()
    }

    const isTitleValid = (title: string) => {
        const trimmedTitle = title.trim()
        return trimmedTitle !== ''
    }

    const isTitleTrimmedValid = (title: string) => {
        const trimmedTitle = title.trim()
        return trimmedTitle === title
    }

    const isTitleLengthValid = (title: string) => {
        return title.length <= MAX_TITLE_LENGTH
    }

    const isButtonDisabled = () => {
        return !currentName || currentName.trim() === '' || currentName.length > MAX_TITLE_LENGTH
    }

    const handleTitleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const nome = e.target.value
        if (setFolderName) {
            setFolderName(nome) // usa do pai se vier
        } else {
            setLocalFolderName(nome) // senão usa local
        }
        if (nome.length === MAX_TITLE_LENGTH) {
            setErrorMessage(`Máximo permitido de ${MAX_TITLE_LENGTH} caracteres.`)
        } else {
            setErrorMessage('')
        }
    }

    useEffect(() => {
        if (folderName) {
            if (setFolderName) {
                setFolderName(folderName ?? '')
            }
            setInitialTitle(folderName ?? '')
        }
    }, [folderName, setFolderName])

    return (
        <div className='create-folder__botao'>
            <TextField
                fullWidth
                className='create-folder__textfield'
                value={folderName}
                onChange={handleTitleChange}
                helperText={errorMessage}
                error={!!errorMessage}
                size='small' // 🔹 deixa mais compacto
                inputProps={{
                    maxLength: MAX_TITLE_LENGTH,
                    style: { height: '36px', padding: '8px 12px' } // 🔹 altura menor
                }}
                sx={{
                    '& .MuiOutlinedInput-root': {
                        height: '40px', // 🔹 controla a altura do input
                        '& input': {
                            padding: '8px 12px',
                            fontSize: '14px' // 🔹 tamanho da fonte
                        },
                        '&.Mui-error .MuiOutlinedInput-notchedOutline': {
                            borderColor: '#E63737'
                        }
                    },
                    '& .MuiFormHelperText-root': {
                        color: errorMessage ? '#E63737 !important' : 'inherit',
                        margin: '4px 0'
                    }
                }}
            />
            <ButtonUnio
                variant='outlined'
                size='medium'
                disableElevation
                onClick={handleTrasitionField}
                className='create-folder__botao--cancelar'>
                Cancelar
            </ButtonUnio>
            <ButtonUnio
                variant='contained'
                size='medium'
                disableElevation
                disabled={isButtonDisabled()}
                onClick={async () => {
                    if (
                        isTitleValid(folderName ?? '') &&
                        isTitleTrimmedValid(folderName ?? '') &&
                        isTitleLengthValid(folderName ?? '')
                    ) {
                        await handleCreateTitle(folderName ?? '')
                    }
                }}
                className={`create-folder__botao--confirmar ${isButtonDisabled() ? 'disabled' : ''}`}>
                Confirmar
            </ButtonUnio>
        </div>
    )
}

export default CreateFolder
