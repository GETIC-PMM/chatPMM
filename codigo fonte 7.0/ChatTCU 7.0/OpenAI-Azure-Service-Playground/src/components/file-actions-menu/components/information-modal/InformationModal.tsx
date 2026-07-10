import moment from 'moment-timezone'
import { Box } from '@mui/material'
import DialogGeneric from 'src/components/dialog-generic/DialogGeneric'
import { formatMessage } from 'src/locales/intlHelper'

interface InformationModalProps {
    open: boolean
    file: any
    onClose: () => void
    onConfirm: () => void
    onCancel: () => void
}

const InformationModal: React.FC<InformationModalProps> = ({ open, file, onClose, onCancel, onConfirm }) => {
    const formatDate = (dateString: string): string => {
        const date = moment.utc(dateString, 'YYYY-MM-DD HH:mm:ss').tz('America/Sao_Paulo')
        return date.format('DD/MM/YYYY')
    }

    const formatBytes = (bytes: number): string => {
        const mb = (bytes / (1024 * 1024)).toFixed(2)
        return `${mb} MB`
    }

    const formatFileType = (mimeType: string): string => {
        // Para documentos do Office
        if (mimeType.includes('officedocument.wordprocessingml.document')) {
            return 'DOCX'
        }
        if (mimeType.includes('officedocument.spreadsheetml.sheet')) {
            return 'XLSX'
        }

        // Para PDFs
        if (mimeType.includes('pdf')) {
            return 'PDF'
        }

        // Para CSV
        if (mimeType.includes('csv')) {
            return 'CSV'
        }

        // Se não encontrar nenhum formato específico, retorna o MIME type original
        return mimeType
    }

    return (
        <DialogGeneric
            open={open}
            onClose={onClose}
            onCancel={onCancel}
            onConfirm={onConfirm}
            titulo={formatMessage('label.informacoes')}
            conteudoAsReactNode={
                file && (
                    <Box className='properties-dialog__container'>
                        <Box className='properties-dialog__item'>
                            <Box className='properties-dialog__label'>Nome do arquivo:</Box>
                            <Box className='properties-dialog__value'>{file.nome}</Box>
                        </Box>

                        <Box className='properties-dialog__item'>
                            <Box className='properties-dialog__label'>Data de carregamento:</Box>
                            <Box className='properties-dialog__value'>{formatDate(file.data_criacao)}</Box>
                        </Box>

                        <Box className='properties-dialog__item'>
                            <Box className='properties-dialog__label'>Tamanho:</Box>
                            <Box className='properties-dialog__value'>{formatBytes(file.tamanho)}</Box>
                        </Box>

                        <Box className='properties-dialog__item'>
                            <Box className='properties-dialog__label'>Formato:</Box>
                            <Box className='properties-dialog__value'>{formatFileType(file.tipo_midia)}</Box>
                        </Box>

                        <Box className='properties-dialog__item'>
                            <Box className='properties-dialog__label'>Status:</Box>
                            <Box className='properties-dialog__value'>{file.status}</Box>
                        </Box>

                        <Box className='properties-dialog__item'>
                            <Box className='properties-dialog__label'>Usuário:</Box>
                            <Box className='properties-dialog__value'>{file.usuario}</Box>
                        </Box>

                        {/* <Box className='properties-dialog__item'>
                                <Box className='properties-dialog__label'>Tamanho em palavras:</Box>
                                <Box className='properties-dialog__value'>Em breve</Box>
                            </Box>

                            <Box className='properties-dialog__item'>
                                <Box className='properties-dialog__label'>Tamanho em tokens:</Box>
                                <Box className='properties-dialog__value'>Em breve</Box>
                            </Box> */}
                    </Box>
                )
            }
            confirmText='Fechar'
            cancelText=''
            showCancelButton={false}
        />
    )
}

export default InformationModal
