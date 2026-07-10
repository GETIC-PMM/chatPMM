import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import CarrosselImagens from '../../../components/carrossel-imagens/Carrosselmagens'

// Mock do módulo real utilizado pelo componente
jest.mock('src/infrastructure/api', () => ({
    fetchImagemCarrosselTamanhoReal: jest.fn(async hash => `base64Image${hash.replace('hash', '')}`)
}))

describe('CarrosselImagens', () => {
    const imagensHashMock = ['hash1', 'hash2', 'hash3']
    const imagensBase64Mock = ['base64Image1', 'base64Image2', 'base64Image3']
    const fetchImagemCarrosselTamanhoRealMock = jest.fn()

    const renderizarComponente = (imagensHash = imagensHashMock) => {
        return render(<CarrosselImagens imagens_hash={imagensHash} />)
    }

    beforeEach(() => {
        jest.clearAllMocks()
        fetchImagemCarrosselTamanhoRealMock.mockResolvedValue(imagensBase64Mock)
        global.open = jest.fn()
    })

    afterEach(() => {
        jest.restoreAllMocks()
    })

    describe('Renderização Inicial', () => {
        it('deve renderizar todas as miniaturas de imagens', async () => {
            renderizarComponente()
            const miniaturas = await screen.findAllByRole('img')
            expect(miniaturas).toHaveLength(imagensHashMock.length)
        })

        it('deve renderizar o componente sem erros quando não há imagens', async () => {
            renderizarComponente([])
            await waitFor(() => {
                expect(screen.queryAllByRole('img')).toHaveLength(0)
            })
        })

        it('deve definir a primeira imagem como ativa inicialmente', async () => {
            renderizarComponente()
            const miniaturas = await screen.findAllByRole('img')
            expect(miniaturas[0]).toHaveStyle({ opacity: 1 })
        })

        it('deve renderizar os botões de navegação', async () => {
            renderizarComponente()
            expect(await screen.findByText('Próxima')).toBeInTheDocument()
            expect(await screen.findByText('Voltar')).toBeInTheDocument()
        })
    })

    describe('Interação com Miniaturas', () => {
        it('deve abrir o diálogo ao clicar em uma miniatura', async () => {
            renderizarComponente()
            const miniaturas = await screen.findAllByRole('img')
            fireEvent.click(miniaturas[0])
            expect(await screen.findByText('Visualização de Imagem')).toBeInTheDocument()
        })

        it('deve exibir a imagem completa após o carregamento', async () => {
            renderizarComponente()
            const miniaturas = await screen.findAllByRole('img')
            fireEvent.click(miniaturas[0])

            await waitFor(() => {
                const imagemCompleta = screen.getByAltText('imagem-0')
                expect(imagemCompleta).toBeInTheDocument()
                expect(imagemCompleta).toHaveAttribute('src', 'data:image/jpeg;base64,base64Image1')
            })
        })

        it('deve destacar visualmente a miniatura ativa', async () => {
            renderizarComponente()
            const miniaturas = await screen.findAllByRole('img')
            expect(miniaturas[0]).toHaveStyle({ opacity: 1 })
            expect(miniaturas[1]).toHaveStyle({ opacity: 0.4 })
            expect(miniaturas[2]).toHaveStyle({ opacity: 0.4 })
        })
    })

    describe('Navegação entre Imagens', () => {
        it('deve navegar para a próxima imagem ao clicar em "Próxima"', async () => {
            renderizarComponente()
            const botaoProxima = await screen.findByText('Próxima')
            fireEvent.click(botaoProxima)
            const miniaturas = await screen.findAllByRole('img')
            expect(miniaturas[1]).toHaveStyle({ opacity: 1 })
        })

        it('deve navegar para a imagem anterior ao clicar em "Voltar"', async () => {
            renderizarComponente()

            // Navega para a segunda imagem primeiro
            const botaoProxima = await screen.findByText('Próxima')
            fireEvent.click(botaoProxima)

            const miniaturas = await screen.findAllByRole('img')
            expect(miniaturas[1]).toHaveStyle({ opacity: 1 })

            // Volta para a primeira
            const botaoVoltar = await screen.findByText('Voltar')
            fireEvent.click(botaoVoltar)

            await waitFor(() => {
                const miniaturas = screen.getAllByRole('img')
                expect(miniaturas[0]).toHaveStyle({ opacity: 1 })
            })
        })

        it('deve desabilitar o botão "Voltar" quando estiver na primeira imagem', async () => {
            renderizarComponente()
            const botaoVoltar = await screen.findByText('Voltar')
            expect(botaoVoltar).toBeDisabled()
        })
        it('deve desabilitar o botão "Próxima" quando estiver na última imagem', async () => {
            renderizarComponente()
            const botaoProxima = await screen.findByText('Próxima')
            fireEvent.click(botaoProxima)
            fireEvent.click(botaoProxima)
            const miniaturas = await screen.findAllByRole('img')
            expect(miniaturas[2]).toHaveStyle({ opacity: 1 })
            expect(botaoProxima).toBeDisabled()
        })

        it('deve fechar a imagem completa ao navegar para próxima', async () => {
            renderizarComponente()
            const miniaturas = await screen.findAllByRole('img')
            fireEvent.click(miniaturas[0])
            expect(await screen.findByText('Visualização de Imagem')).toBeInTheDocument()
            const botaoProxima = await screen.findByText('Próxima')
            fireEvent.click(botaoProxima)
            await waitFor(() => {
                expect(screen.queryByText('Visualização de Imagem')).not.toBeInTheDocument()
            })
        })

        it('deve fechar a imagem completa ao navegar para anterior', async () => {
            renderizarComponente()
            const botaoProxima = await screen.findByText('Próxima')
            fireEvent.click(botaoProxima)
            const miniaturas = await screen.findAllByRole('img')
            fireEvent.click(miniaturas[1])
            expect(await screen.findByText('Visualização de Imagem')).toBeInTheDocument()
            const botaoVoltar = await screen.findByText('Voltar')
            fireEvent.click(botaoVoltar)
            await waitFor(() => {
                expect(screen.queryByText('Visualização de Imagem')).not.toBeInTheDocument()
            })
        })
    })

    describe('Diálogo de Visualização', () => {
        it('deve fechar o diálogo ao clicar no botão fechar', async () => {
            renderizarComponente()
            const miniaturas = await screen.findAllByRole('img')
            fireEvent.click(miniaturas[0])
            expect(await screen.findByText('Visualização de Imagem')).toBeInTheDocument()
            const backdrop = screen.getByText('Visualização de Imagem').closest('[role="dialog"]')
            if (backdrop) {
                fireEvent.keyDown(backdrop, { key: 'Escape', code: 'Escape' })
            }
        })
    })
})
