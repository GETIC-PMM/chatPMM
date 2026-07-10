/* eslint-disable @typescript-eslint/no-extra-semi */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'

import { useFileDownload } from 'src/hooks/useFileDownload'
import DownloadArquivoAgente from 'src/components/download-arquivo-agente/DownloadArquivoAgente'

jest.mock('src/hooks/useFileDownload', () => ({
    useFileDownload: jest.fn()
}))

describe('DownloadArquivoAgente', () => {
    it('deve renderizar o botão de download', () => {
        ;(useFileDownload as jest.Mock).mockReturnValue({
            isDownloading: false,
            downloadAgente: jest.fn()
        })

        render(
            <DownloadArquivoAgente
                hash='hash123'
                nomeArquivo='arquivo.txt'
            />
        )

        expect(screen.getByTestId('cit-inner-btn-download-file')).toBeInTheDocument()
        expect(screen.getByText('Download')).toBeInTheDocument()
    })

    it('deve desabilitar o botão enquanto o download está em andamento', () => {
        ;(useFileDownload as jest.Mock).mockReturnValue({
            isDownloading: true,
            downloadAgente: jest.fn()
        })

        render(
            <DownloadArquivoAgente
                hash='hash123'
                nomeArquivo='arquivo.txt'
            />
        )

        expect(screen.getByTestId('cit-inner-btn-download-file')).toBeDisabled()
    })

    it('deve chamar a função de download ao clicar no botão', async () => {
        const mockDownloadAgente = jest.fn()
        ;(useFileDownload as jest.Mock).mockReturnValue({
            isDownloading: false,
            downloadAgente: mockDownloadAgente
        })

        render(
            <DownloadArquivoAgente
                hash='hash123'
                nomeArquivo='arquivo.txt'
            />
        )

        fireEvent.click(screen.getByTestId('cit-inner-btn-download-file'))

        await waitFor(() => {
            expect(mockDownloadAgente).toHaveBeenCalledWith('hash123', 'arquivo.txt')
        })
    })

    function renderizarComErroDownload() {
        const funcaoDownloadAgente = jest.fn().mockRejectedValue(new Error('Erro'))
        ;(useFileDownload as jest.Mock).mockReturnValue({
            isDownloading: false,
            downloadAgente: funcaoDownloadAgente
        })

        render(
            <DownloadArquivoAgente
                hash='hash123'
                nomeArquivo='arquivo.txt'
            />
        )

        return { funcaoDownloadAgente }
    }

    it('exibe mensagem de erro ao falhar no download', async () => {
        renderizarComErroDownload()

        fireEvent.click(screen.getByTestId('cit-inner-btn-download-file'))

        await waitFor(() => {
            expect(screen.getByText('Erro ao baixar o arquivo.')).toBeInTheDocument()
        })
    })

    it('fecha a mensagem de erro ao clicar no botão de fechar', async () => {
        renderizarComErroDownload()

        fireEvent.click(screen.getByTestId('cit-inner-btn-download-file'))

        await waitFor(() => {
            expect(screen.getByText('Erro ao baixar o arquivo.')).toBeInTheDocument()
        })

        fireEvent.click(screen.getByRole('button', { name: /close/i }))

        await waitFor(() => {
            expect(screen.queryByText('Erro ao baixar o arquivo.')).not.toBeInTheDocument()
        })
    })
})
