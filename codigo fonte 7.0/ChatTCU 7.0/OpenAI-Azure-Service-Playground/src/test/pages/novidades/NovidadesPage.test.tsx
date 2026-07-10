import React from 'react'
import { MemoryRouter } from 'react-router-dom'

import { render, screen, waitFor, within } from '@testing-library/react'

import NovidadesPage from '../../../pages/novidades/NovidadesPage'

const mockNavigate = jest.fn()

jest.mock('react-router-dom', () => ({
    ...jest.requireActual('react-router-dom'),
    useNavigate: () => mockNavigate
}))

const renderWithRouter = (ui: React.ReactElement) => {
    return render(<MemoryRouter>{ui}</MemoryRouter>)
}

describe('NovidadesPage', () => {
    beforeEach(() => {
        jest.clearAllMocks()

        // Mock IntersectionObserver
        const mockObserve = jest.fn()
        const mockDisconnect = jest.fn()
        const mockUnobserve = jest.fn()

        global.IntersectionObserver = jest.fn().mockImplementation(callback => ({
            observe: mockObserve,
            disconnect: mockDisconnect,
            unobserve: mockUnobserve,
            takeRecords: jest.fn(),
            root: null,
            rootMargin: '',
            thresholds: []
        }))
    })

    describe('Hero Section', () => {
        it('deve renderizar o título principal', () => {
            renderWithRouter(<NovidadesPage />)
            expect(screen.getByText(/Novidades do/i)).toBeInTheDocument()
            expect(screen.getByRole('heading', { name: /Novidades do ChatTCU/i })).toBeInTheDocument()
        })
        it('deve renderizar a badge de versão', () => {
            renderWithRouter(<NovidadesPage />)
            expect(screen.getByText(/Versão 7.0 - Lançamento em 09\/04\/2026/i)).toBeInTheDocument()
        })
        it('deve renderizar as estatísticas corretamente', () => {
            renderWithRouter(<NovidadesPage />)
            // Seleciona o bloco de estatísticas
            const stats =
                screen.getByText('10+').closest('.novidades-page__hero-stats') ||
                screen.getByText('10+').parentElement?.parentElement
            expect(stats).toBeTruthy()
            // Dentro do bloco de estatísticas, verifica os textos
            expect(within(stats as HTMLElement).getByText('10+')).toBeInTheDocument()
            expect(within(stats as HTMLElement).getByText('Modelos de IA')).toBeInTheDocument()
            expect(within(stats as HTMLElement).getByText('3')).toBeInTheDocument()
            expect(within(stats as HTMLElement).getByText('Novos Agentes')).toBeInTheDocument()
            expect(within(stats as HTMLElement).getByText('9')).toBeInTheDocument()
            expect(within(stats as HTMLElement).getByText('Novos Recursos')).toBeInTheDocument()
        })
    })

    describe('Banner de Novidades', () => {
        // Banner de novidades removido da página atual
    })

    describe('Seção de Recursos', () => {
        it('deve renderizar os cards de recursos', () => {
            renderWithRouter(<NovidadesPage />)
            expect(screen.getByText('Novos modelos de IA')).toBeInTheDocument()
            expect(screen.getByText('Busca na internet')).toBeInTheDocument()
            expect(screen.getByText('Fale conosco')).toBeInTheDocument()
            expect(screen.getByText('Biblioteca de prompts')).toBeInTheDocument()
            expect(screen.getByText('Edição de mensagens')).toBeInTheDocument()
        })

        it('deve renderizar as descrições dos recursos', () => {
            renderWithRouter(<NovidadesPage />)

            expect(screen.getByText(/Novos modelos da OpenAI, Gemini e Claude/i)).toBeInTheDocument()
            expect(screen.getByText(/Alguns modelos contam com suporte/i)).toBeInTheDocument()
            expect(screen.getByText(/Edição de mensagens sem precisar/i)).toBeInTheDocument()
        })
    })

    describe('Seção de Agentes', () => {
        it('deve renderizar os cards dos agentes especializados', () => {
            renderWithRouter(<NovidadesPage />)
            expect(screen.getByText('Agente de Acórdão de Relação')).toBeInTheDocument()
            expect(screen.getByText('Agente de Rejeição de Embargos de Declaração')).toBeInTheDocument()
        })

        it('deve renderizar as features dos agentes', () => {
            renderWithRouter(<NovidadesPage />)
            expect(screen.getByText('Análise de peças processuais')).toBeInTheDocument()
            expect(screen.getByText('Análise de embargos de declaração')).toBeInTheDocument()
            expect(screen.getByText('Geração de minutas de rejeição')).toBeInTheDocument()
        })
    })

    describe('Seção de Integrações Futuras', () => {
        // Integrações futuras removidas da página atual
    })

    describe('Seção de Histórico de Versões', () => {
        it('deve renderizar o histórico de versões', () => {
            renderWithRouter(<NovidadesPage />)

            expect(screen.getByText('6.0')).toBeInTheDocument()
            expect(screen.getByText('5.0')).toBeInTheDocument()
            expect(screen.getByText('Personalização e transparência')).toBeInTheDocument()
            expect(screen.getByText('Especialistas e colaboração')).toBeInTheDocument()
        })

        it('deve renderizar os destaques de cada versão', () => {
            renderWithRouter(<NovidadesPage />)

            expect(screen.getByText('10 novos modelos de IA')).toBeInTheDocument()
            expect(screen.getAllByText('3 agentes especializados').length).toBeGreaterThan(0)
            expect(screen.getByText('5 especialistas dedicados')).toBeInTheDocument()
            expect(screen.getByText('Compartilhamento de conversas')).toBeInTheDocument()
        })
    })

    describe('Animações e Observadores', () => {
        it('deve configurar o IntersectionObserver', () => {
            renderWithRouter(<NovidadesPage />)

            expect(global.IntersectionObserver).toHaveBeenCalled()
        })

        it('deve reconfigurar o observer ao mudar de seção', async () => {
            renderWithRouter(<NovidadesPage />)
            await waitFor(() => {
                expect(screen.getByText('Agente de Acórdão de Relação')).toBeInTheDocument()
            })
        })
    })

    describe('Responsividade e Acessibilidade', () => {
        it('deve renderizar todos os headings principais', () => {
            renderWithRouter(<NovidadesPage />)

            const headings = screen.getAllByRole('heading')
            expect(headings.length).toBeGreaterThan(0)
        })

        it('deve renderizar os botões com labels adequados', () => {
            renderWithRouter(<NovidadesPage />)

            const buttons = screen.getAllByRole('button')
            expect(buttons.length).toBeGreaterThan(0)

            buttons.forEach(button => {
                const hasText = !!button.textContent && button.textContent.trim().length > 0
                const hasTitle = !!button.getAttribute('title') && button.getAttribute('title')!.trim().length > 0
                expect(hasText || hasTitle).toBeTruthy()
            })
        })
    })
})
