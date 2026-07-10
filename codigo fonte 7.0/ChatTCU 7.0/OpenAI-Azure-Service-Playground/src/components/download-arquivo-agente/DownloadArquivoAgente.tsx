import React, { useState } from 'react'
import { Typography } from '@mui/material'
import { useFileDownload } from 'src/hooks/useFileDownload'
import MessageToastError from '../message-toast/MessageToastError'
import { ButtonUnio } from 'src/design-system'

interface PropriedadesDownloadBlob {
    hash: string
    nomeArquivo?: string
}

const DownloadArquivoAgente: React.FC<PropriedadesDownloadBlob> = ({ hash, nomeArquivo }) => {
    const { isDownloading, downloadAgente } = useFileDownload()
    const [erro, setErro] = useState<string | null>(null)
    const [mostrarErro, setMostrarErro] = useState(false)

    const handleDownload = async () => {
        try {
            await downloadAgente(hash, nomeArquivo)
        } catch (error) {
            console.error('Erro ao baixar o arquivo:', error)
            setErro('Erro ao baixar o arquivo.')
            setMostrarErro(true)
        }
    }

    return (
        <>
            <ButtonUnio
                data-testid='cit-inner-btn-download-file'
                variant='outlined'
                disableElevation
                size='medium'
                disabled={isDownloading}
                onClick={handleDownload}>
                <Typography>Download</Typography>
            </ButtonUnio>
            {mostrarErro && erro && (
                <MessageToastError
                    show={mostrarErro}
                    initialMsg={[{ erro }]}
                    onClose={() => setMostrarErro(false)}
                />
            )}
        </>
    )
}

export default DownloadArquivoAgente
