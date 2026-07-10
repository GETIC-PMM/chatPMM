import React from 'react'
import { render, fireEvent, screen, waitFor } from '@testing-library/react'

import DownloadMenu from '../../../components/file-actions-menu/DownloadMenu'
import { LocaleProvider } from 'src/context/LocaleContext'

// Aumentar o timeout para este arquivo de teste
jest.setTimeout(15000)

const mockHandleAlert = jest.fn()
const mockHandleCloseMenuMain = jest.fn()

// 🔑 Mocka o hook useAlert para usar o nosso mock
jest.mock('src/context/AlertContext', () => ({
    useAlert: () => ({
        handleAlert: mockHandleAlert
    })
}))

// Também pode mockar o hook de download se quiser simular erro/sucesso
jest.mock('src/hooks/useFileDownload', () => ({
    useFileDownload: () => ({
        downloadSingleFile: jest.fn().mockRejectedValue(new Error('fail')) // simula falha
    })
}))

const mockFile = {
    id: 1,
    nome: 'test.mp3'
}

describe('DownloadMenu', () => {
    beforeEach(() => {
        mockHandleAlert.mockClear()
    })

    it('deve renderizar o menu e chamar handleDownloadFile quando a opção "Baixar" for clicada', async () => {
        render(
            <LocaleProvider>
                <DownloadMenu
                    file={mockFile}
                    handleCloseMenuMain={mockHandleCloseMenuMain}
                />
            </LocaleProvider>
        )

        fireEvent.click(screen.getByRole('menuitem')) // abre submenu
        fireEvent.click(screen.getByText('Arquivo')) // clica em baixar arquivo

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('info', 'O arquivo começou a ser baixado.', 0, true)
        })
    })

    it('deve chamar handleAlert com erro quando o download falhar', async () => {
        render(
            <LocaleProvider>
                <DownloadMenu
                    file={mockFile}
                    handleCloseMenuMain={mockHandleCloseMenuMain}
                />
            </LocaleProvider>
        )

        fireEvent.click(screen.getByRole('menuitem'))
        fireEvent.click(screen.getByText('Arquivo'))

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('info', 'O arquivo começou a ser baixado.', 0, true)
            expect(mockHandleAlert).toHaveBeenCalledWith(
                'error',
                'Não foi possível baixar o arquivo, Tente novamente.',
                6000
            )
        })
    })

    it('deve mostrar a opção "Baixar Transcrição" para arquivos mp3 e mp4', () => {
        render(
            <LocaleProvider>
                <DownloadMenu
                    file={{ id: 2, nome: 'audio.mp3' }}
                    handleCloseMenuMain={mockHandleCloseMenuMain}
                />
            </LocaleProvider>
        )

        fireEvent.click(screen.getByRole('menuitem'))

        expect(screen.getByText('Transcrição')).toBeInTheDocument()
    })

    it('não deve mostrar a opção "Baixar Transcrição" para arquivos que não sejam mp3 ou mp4', () => {
        render(
            <LocaleProvider>
                <DownloadMenu
                    file={{ id: 3, nome: 'documento.txt' }}
                    handleCloseMenuMain={mockHandleCloseMenuMain}
                />
            </LocaleProvider>
        )

        fireEvent.click(screen.getByRole('menuitem'))

        expect(screen.queryByText('Transcrição')).not.toBeInTheDocument()
    })
})
