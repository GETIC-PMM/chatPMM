import { Box, Divider, Typography } from '@mui/material'

import { MidiasAceitasEnum } from '../../../../utils/enum/MidiasAceitasEnum'
import { IUploadedFile } from 'src/infrastructure/utils/types'
import UploadError from './upload-error/UploadError'
import UploadPreparing from './upload-preparing/UploadPreparing'
import { UploadProgress } from './upload-progress/UploadProgress'
import UploadSuccess from './upload-success/UploadSuccess'

import './UploadStatus.scss'

interface UploadStatusProps {
    filesInUpload: IUploadedFile[]
    filesInPreparing: IUploadedFile[]
    filesInError: IUploadedFile[]
    filesInSuccess: IUploadedFile[]
    removeErrorMessage: (fileName: string) => void
    removeSuccessMessage: (fileName: string) => void
}

const UploadStatus: React.FC<UploadStatusProps> = ({
    filesInUpload,
    filesInPreparing,
    filesInError,
    filesInSuccess,
    removeErrorMessage,
    removeSuccessMessage
}) => {
    const totalFiles = filesInUpload.length

    const fileSizeInMB = (fileSizeInBytes: number) => {
        return (fileSizeInBytes / (1024 * 1024)).toFixed(2)
    }

    function getIcon(filename: string) {
        const extensao = filename.split('.').pop()?.toUpperCase()
        if (extensao && MidiasAceitasEnum[extensao as keyof typeof MidiasAceitasEnum]) {
            return MidiasAceitasEnum[extensao as keyof typeof MidiasAceitasEnum].icon
        }
        return MidiasAceitasEnum.LINK.icon
    }

    return (
        <Box className='upload-status'>
            {totalFiles ? (
                // <Typography className='upload-status__titulo'>Carregando - {totalFiles} Arquivo(s)</Typography>
                <Typography className='upload-status__titulo'>
                    Carregando - {totalFiles} {totalFiles > 1 ? 'Arquivos' : 'Arquivo'}
                </Typography>
            ) : null}

            {filesInUpload.map(file => (
                <UploadProgress
                    key={`uploading-${file.temp_id}`}
                    name={file.nome}
                    size={fileSizeInMB(file.size)}
                    readableSize={'0'}
                    progress={file.progress!}
                    onCancel={() => {}}
                    error={false}
                    errorMsg=''
                    icon={getIcon(file.nome)}
                />
            ))}

            {filesInPreparing.map(file => (
                <UploadPreparing
                    key={`preparing-${file.temp_id}`}
                    name={file.nome}
                    size={fileSizeInMB(file.size)}
                    icon={getIcon(file.nome)}
                />
            ))}

            {filesInSuccess.map(file => (
                <UploadSuccess
                    key={`success-${file.nome}`}
                    name={file.nome}
                    removeSuccessMessage={removeSuccessMessage}
                    icon={getIcon(file.nome)}
                />
            ))}

            {filesInError.map(file => (
                <UploadError
                    key={`error-${file.nome}`} // Não tem id ou temp_id aqui
                    name={file.nome}
                    msgError={file.msgError!}
                    removeErrorMessage={removeErrorMessage}
                    icon={getIcon(file.nome)}
                />
            ))}
            <Divider />
        </Box>
    )
}

export default UploadStatus
