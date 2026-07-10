import React from 'react'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import HelpCenterDetailsModal from 'src/components/sidebar/tickets/help-center/help-center-details-modal/HelpCenterDetailsModal'
import { ISolicitacao } from 'src/infrastructure/utils/types'

import {
    buscarImagensSolicitacao,
    getUrlCentralAjudaDownloadAnexos,
    getUrlCentralAjudaDownloadImagem
} from 'src/infrastructure/api'
import { useAlert } from 'src/context/AlertContext'

jest.mock('src/infrastructure/api', () => ({
    buscarImagensSolicitacao: jest.fn(),
    getUrlCentralAjudaDownloadAnexos: jest.fn(),
    getUrlCentralAjudaDownloadImagem: jest.fn()
}))

jest.mock('src/context/AlertContext', () => ({
    useAlert: jest.fn()
}))

jest.mock('src/design-system', () => ({
    ButtonUnio: ({ children, onClick, ...props }: any) => (
        <button
            onClick={onClick}
            {...props}>
            {children}
        </button>
    )
}))

const mockedBuscarImagensSolicitacao = buscarImagensSolicitacao as jest.MockedFunction<typeof buscarImagensSolicitacao>
const mockedGetUrlCentralAjudaDownloadImagem = getUrlCentralAjudaDownloadImagem as jest.MockedFunction<
    typeof getUrlCentralAjudaDownloadImagem
>
const mockedGetUrlCentralAjudaDownloadAnexos = getUrlCentralAjudaDownloadAnexos as jest.MockedFunction<
    typeof getUrlCentralAjudaDownloadAnexos
>
const mockedUseAlert = useAlert as jest.MockedFunction<typeof useAlert>

describe('HelpCenterDetailsModal', () => {
    let queryClient: QueryClient

    const mockHandleAlert = jest.fn()
    const mockOnClose = jest.fn()

    const profileMock = {
        login: 'user@tcu.gov.br',
        name: 'Usuário Teste',
        initialLetters: 'UT',
        perfilDev: false,
        perfilDevOrPreview: false,
        perfilPreview: false,
        perfilDashboard: false
    }

    const solicitacaoComArquivos: ISolicitacao = {
        id: 'sol-1',
        tipo: 'problema',
        descricao: 'Descrição detalhada da solicitação',
        arquivos: ['arquivo-1.jpg', 'arquivo-2.jpg', 'arquivo-3.jpg', 'arquivo-4.jpg'],
        usuario_id: 'u1',
        usuario_nome: 'Maria Silva',
        data_criacao: '2026-03-10T12:00:00.000Z'
    }

    const renderComponent = ({
        open = true,
        solicitacao = solicitacaoComArquivos
    }: {
        open?: boolean
        solicitacao?: ISolicitacao
    } = {}) => {
        return render(
            <QueryClientProvider client={queryClient}>
                <HelpCenterDetailsModal
                    open={open}
                    solicitacao={solicitacao}
                    profile={profileMock as any}
                    onClose={mockOnClose}
                    onSolicitacaoUpdated={jest.fn()}
                />
            </QueryClientProvider>
        )
    }

    beforeEach(() => {
        queryClient = new QueryClient({
            defaultOptions: {
                queries: {
                    retry: false,
                    cacheTime: 0
                }
            }
        })

        jest.clearAllMocks()
        mockedUseAlert.mockReturnValue({ handleAlert: mockHandleAlert } as any)

        mockedBuscarImagensSolicitacao.mockResolvedValue(['base64_a', 'base64_b', 'base64_c', 'base64_d'] as any)
        mockedGetUrlCentralAjudaDownloadImagem.mockResolvedValue({
            imagem_base64: 'base64,/9j/4AAQSkZJRgABAQAAAQABAAD='
        } as any)
        mockedGetUrlCentralAjudaDownloadAnexos.mockResolvedValue(new Blob(['zip'], { type: 'application/zip' }))

        Object.defineProperty(window, 'URL', {
            value: {
                createObjectURL: jest.fn(() => 'blob:mock-url'),
                revokeObjectURL: jest.fn()
            },
            configurable: true
        })

        if (!global.atob) {
            const globalWithAtob = global as any
            globalWithAtob.atob = (b64: string) => Buffer.from(b64, 'base64').toString('binary')
        }
    })

    afterEach(() => {
        queryClient.clear()
        jest.restoreAllMocks()
    })

    it('renderiza detalhes e carrega anexos quando aberto', async () => {
        renderComponent()

        expect(screen.getAllByText('Relatar problema').length).toBeGreaterThan(0)
        expect(screen.getByText('Detalhes da solicitação')).toBeInTheDocument()
        expect(screen.getByText('Maria Silva')).toBeInTheDocument()
        expect(screen.getByText('10/03/2026')).toBeInTheDocument()
        expect(screen.getByText('Descrição detalhada da solicitação')).toBeInTheDocument()

        await waitFor(() => {
            expect(mockedBuscarImagensSolicitacao).toHaveBeenCalledWith('sol-1')
        })

        expect(screen.getByText('Anexos 4')).toBeInTheDocument()
        expect(screen.getByText('arquivo-1.jpg')).toBeInTheDocument()
    })

    it('não busca imagens quando modal está fechado', async () => {
        renderComponent({ open: false })

        await waitFor(() => {
            expect(mockedBuscarImagensSolicitacao).not.toHaveBeenCalled()
        })
    })

    it('renderiza estado sem anexos', () => {
        renderComponent({
            solicitacao: {
                ...solicitacaoComArquivos,
                arquivos: []
            }
        })

        expect(screen.getByText('Nenhum anexo disponível')).toBeInTheDocument()
        expect(screen.getByText('Esta solicitação não possui arquivos anexados.')).toBeInTheDocument()
    })

    it('usa tipo original quando não existe label mapeado', () => {
        renderComponent({
            solicitacao: {
                ...solicitacaoComArquivos,
                tipo: 'tipo_custom'
            }
        })

        expect(screen.getAllByText('tipo_custom').length).toBeGreaterThan(0)
    })

    it('fecha modal principal ao clicar em Fechar', async () => {
        renderComponent()

        fireEvent.click(screen.getByRole('button', { name: 'Fechar' }))
        expect(mockOnClose).toHaveBeenCalledTimes(1)
    })

    it('abre preview ao clicar na miniatura e fecha com Escape', async () => {
        renderComponent()

        const selecionarArquivoBtn = await screen.findByRole('button', { name: /Selecionar arquivo arquivo-1.jpg/i })
        fireEvent.click(selecionarArquivoBtn)

        expect(screen.getByText(/Visualizar Anexo \(1 de 4\)/i)).toBeInTheDocument()

        fireEvent.keyDown(window, { key: 'Escape' })

        await waitFor(() => {
            expect(screen.queryByText(/Visualizar Anexo \(1 de 4\)/i)).not.toBeInTheDocument()
        })
    })

    it('navega no preview com teclado (ArrowRight/ArrowLeft)', async () => {
        renderComponent()

        const selecionarArquivoBtn = await screen.findByRole('button', { name: /Selecionar arquivo arquivo-1.jpg/i })
        fireEvent.click(selecionarArquivoBtn)

        fireEvent.keyDown(window, { key: 'ArrowRight' })
        await waitFor(() => {
            expect(screen.getByText(/Visualizar Anexo \(2 de 4\)/i)).toBeInTheDocument()
        })

        fireEvent.keyDown(window, { key: 'ArrowLeft' })
        await waitFor(() => {
            expect(screen.getByText(/Visualizar Anexo \(1 de 4\)/i)).toBeInTheDocument()
        })
    })

    it('faz download de um anexo com sucesso', async () => {
        const clickSpy = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined)

        renderComponent()

        const botoesDownloadItem = await screen.findAllByRole('button', { name: 'Baixar arquivo' })
        fireEvent.click(botoesDownloadItem[0])

        await waitFor(() => {
            expect(mockedGetUrlCentralAjudaDownloadImagem).toHaveBeenCalledWith('arquivo-1.jpg')
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Iniciando download do anexo...', 0, true)
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Download concluído com sucesso!', 6000)
        expect(window.URL.createObjectURL).toHaveBeenCalled()
        expect(window.URL.revokeObjectURL).toHaveBeenCalled()
        expect(clickSpy).toHaveBeenCalled()
    })

    it('mostra erro ao baixar anexo inválido', async () => {
        mockedGetUrlCentralAjudaDownloadImagem.mockResolvedValue({ imagem_base64: '' } as any)

        renderComponent()

        const botoesDownloadItem = await screen.findAllByRole('button', { name: 'Baixar arquivo' })
        fireEvent.click(botoesDownloadItem[0])

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Arquivo inválido', 3000)
        })
    }, 15000)

    it('faz download de todos os anexos com sucesso', async () => {
        const clickSpy = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined)

        renderComponent()

        fireEvent.click(screen.getByRole('button', { name: 'Baixar arquivos' }))

        await waitFor(() => {
            expect(mockedGetUrlCentralAjudaDownloadAnexos).toHaveBeenCalledWith('sol-1')
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Iniciando download dos anexos...', 0, true)
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Download de todos os anexos concluído!', 6000)
        expect(clickSpy).toHaveBeenCalled()
    })

    it('mostra erro quando download de todos falha', async () => {
        mockedGetUrlCentralAjudaDownloadAnexos.mockRejectedValue(new Error('erro-download'))

        renderComponent()

        fireEvent.click(screen.getByRole('button', { name: 'Baixar arquivos' }))

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao baixar anexos', 4000)
        })
    })

    it('exibe alerta quando falha ao buscar anexos', async () => {
        const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => undefined)
        mockedBuscarImagensSolicitacao.mockRejectedValue(new Error('falha-api'))

        renderComponent()

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao carregar anexos')
        })

        consoleErrorSpy.mockRestore()
    })

    // novo: suporta arquivos como objeto (nome_original + blob_name) e renderiza miniatura com imagem retornada pela API
    it('suporta arquivo objeto com nome_original/blob_name e usa blob_name para download', async () => {
        // configurar mocks específicos para este cenário
        const solicitacaoObj: ISolicitacao = {
            ...solicitacaoComArquivos,
            id: 'sol-object',
            arquivos: [{ nome_original: 'sair.png', blob_name: 'blob-1.jpg' } as any],
            data_criacao: '2026-03-20T12:00:00.000Z'
        }

        mockedBuscarImagensSolicitacao.mockResolvedValue([{ imagem_base64: 'base64,AAA' }] as any)
        mockedGetUrlCentralAjudaDownloadImagem.mockResolvedValue({ imagem_base64: 'base64,BBB' } as any)

        renderComponent({ solicitacao: solicitacaoObj })

        await waitFor(() => {
            expect(mockedBuscarImagensSolicitacao).toHaveBeenCalledWith('sol-object')
        })

        // nome_original exibido
        expect(screen.getByText('sair.png')).toBeInTheDocument()

        // imagem da miniatura renderizada com base64 AAA
        const img = await screen.findByAltText('Anexo 1')
        expect(img).toBeInTheDocument()
        expect((img as HTMLImageElement).src).toContain('data:image/jpeg;base64,AAA')

        // clicar em baixar item deve usar blob_name
        const botoesDownloadItem = await screen.findAllByRole('button', { name: 'Baixar arquivo' })
        fireEvent.click(botoesDownloadItem[0])

        await waitFor(() => {
            expect(mockedGetUrlCentralAjudaDownloadImagem).toHaveBeenCalledWith('blob-1.jpg')
        })
    })
    // novo: suporta arquivos como objeto (nome_original + blob_name) e renderiza miniatura com imagem retornada pela API
    it('suporta arquivo objeto com nome_original/blob_name e usa blob_name para download', async () => {
        // configurar mocks específicos para este cenário
        const solicitacaoObj: ISolicitacao = {
            ...solicitacaoComArquivos,
            id: 'sol-object',
            arquivos: [{ nome_original: 'sair.png', blob_name: 'blob-1.jpg' } as any],
            data_criacao: '2026-03-20T12:00:00.000Z'
        }

        mockedBuscarImagensSolicitacao.mockResolvedValue([{ imagem_base64: 'base64,AAA' }] as any)
        mockedGetUrlCentralAjudaDownloadImagem.mockResolvedValue({ imagem_base64: 'base64,BBB' } as any)

        renderComponent({ solicitacao: solicitacaoObj })

        await waitFor(() => {
            expect(mockedBuscarImagensSolicitacao).toHaveBeenCalledWith('sol-object')
        })

        // nome_original exibido
        expect(screen.getByText('sair.png')).toBeInTheDocument()

        // imagem da miniatura renderizada com base64 AAA
        const img = await screen.findByAltText('Anexo 1')
        expect(img).toBeInTheDocument()
        expect((img as HTMLImageElement).src).toContain('data:image/jpeg;base64,AAA')

        // clicar em baixar item deve usar blob_name
        const botoesDownloadItem = await screen.findAllByRole('button', { name: 'Baixar arquivo' })
        fireEvent.click(botoesDownloadItem[0])

        await waitFor(() => {
            expect(mockedGetUrlCentralAjudaDownloadImagem).toHaveBeenCalledWith('blob-1.jpg')
        })
    })

    // atualizado: quando endpoint de download não retorna base64, o componente atual lança 'Arquivo inválido'
    it('trata corretamente quando endpoint de download não retorna base64 (espera erro)', async () => {
        const solicitacaoFallback: ISolicitacao = {
            ...solicitacaoComArquivos,
            arquivos: ['arquivo-1.jpg']
        }

        // buscarImagens retorna base64 que é usado apenas para exibição
        mockedBuscarImagensSolicitacao.mockResolvedValue(['base64,CCC'] as any)
        // endpoint de download retorna vazio => componente exibirá erro "Arquivo inválido"
        mockedGetUrlCentralAjudaDownloadImagem.mockResolvedValue({} as any)

        const clickSpy = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined)

        renderComponent({ solicitacao: solicitacaoFallback })

        await waitFor(() => {
            expect(mockedBuscarImagensSolicitacao).toHaveBeenCalledWith('sol-1')
        })

        const botoesDownloadItem = await screen.findAllByRole('button', { name: 'Baixar arquivo' })
        fireEvent.click(botoesDownloadItem[0])

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Arquivo inválido', 3000)
        })

        // não deve acionar download pois endpoint não retornou base64
        expect(clickSpy).not.toHaveBeenCalled()
        clickSpy.mockRestore()
    })
})
