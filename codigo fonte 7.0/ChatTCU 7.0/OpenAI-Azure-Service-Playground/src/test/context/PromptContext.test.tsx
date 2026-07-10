import React from 'react'
import { render, screen, act } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { PromptProvider, usePromptContext } from '../../context/PromptContext'

const TestComponent = () => {
    const { promptContent, setPromptContent } = usePromptContext()
    return (
        <div>
            <div data-testid='prompt-content'>{promptContent || 'empty'}</div>
            <button onClick={() => setPromptContent('Hello World')}>Set Prompt</button>
            <button onClick={() => setPromptContent('')}>Clear Prompt</button>
            <button onClick={() => setPromptContent(undefined)}>Set Undefined</button>
        </div>
    )
}

const renderWithRouter = (component: React.ReactElement, route = '/') => {
    return render(<MemoryRouter initialEntries={[route]}>{component}</MemoryRouter>)
}

describe('PromptContext', () => {
    /**
     * Renderiza PromptProvider com filhos.
     *
     * @test
     * @scenario Renderização do provider
     * @dado PromptProvider envolvendo componentes
     * @quando Componente renderiza
     * @entao Filhos devem estar no DOM
     */
    it('deveriaRenderizarPromptProviderComFilhos', () => {
        renderWithRouter(
            <PromptProvider>
                <div data-testid='child'>Test Child</div>
            </PromptProvider>
        )

        expect(screen.getByTestId('child')).toBeInTheDocument()
    })

    /**
     * Inicializa promptContent como undefined.
     *
     * @test
     * @scenario Estado inicial
     * @dado PromptProvider recém-renderizado
     * @quando usePromptContext é chamado
     * @entao promptContent deve ser undefined inicialmente
     */
    it('deveriaInicializarPromptContentComoUndefined', () => {
        renderWithRouter(
            <PromptProvider>
                <TestComponent />
            </PromptProvider>
        )

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('empty')
    })

    /**
     * Atualiza promptContent com novo valor.
     *
     * @test
     * @scenario Atualizar prompt
     * @dado Um clique no botão de set
     * @quando setPromptContent é chamado
     * @entao promptContent deve ser atualizado
     */
    it('deveriaAtualizarPromptContent', () => {
        renderWithRouter(
            <PromptProvider>
                <TestComponent />
            </PromptProvider>
        )

        act(() => {
            screen.getByText('Set Prompt').click()
        })

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('Hello World')
    })

    /**
     * Limpa promptContent com string vazia.
     *
     * @test
     * @scenario Limpar prompt
     * @dado Um prompt definido
     * @quando setPromptContent é chamado com ''
     * @entao promptContent deve ser vazio
     */
    it('deveriaLimparPromptContent', () => {
        renderWithRouter(
            <PromptProvider>
                <TestComponent />
            </PromptProvider>
        )

        act(() => {
            screen.getByText('Set Prompt').click()
        })

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('Hello World')

        act(() => {
            screen.getByText('Clear Prompt').click()
        })

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('empty')
    })

    /**
     * Define promptContent como undefined.
     *
     * @test
     * @scenario Definir como undefined
     * @dado Um prompt com valor
     * @quando setPromptContent(undefined) é chamado
     * @entao promptContent deve voltar a undefined
     */
    it('deveriaDefinirPromptContentComoUndefined', () => {
        renderWithRouter(
            <PromptProvider>
                <TestComponent />
            </PromptProvider>
        )

        act(() => {
            screen.getByText('Set Prompt').click()
        })

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('Hello World')

        act(() => {
            screen.getByText('Set Undefined').click()
        })

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('empty')
    })

    /**
     * Permite múltiplas atualizações sequenciais.
     *
     * @test
     * @scenario Múltiplas atualizações
     * @dado Múltiplos cliques em botões
     * @quando setPromptContent é chamado várias vezes
     * @entao Última atualização deve estar no state
     */
    it('deveriaPermitirMultiplasAtualizacoes', () => {
        renderWithRouter(
            <PromptProvider>
                <TestComponent />
            </PromptProvider>
        )

        act(() => {
            screen.getByText('Set Prompt').click()
        })

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('Hello World')

        act(() => {
            screen.getByText('Clear Prompt').click()
        })

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('empty')

        act(() => {
            screen.getByText('Set Prompt').click()
        })

        expect(screen.getByTestId('prompt-content')).toHaveTextContent('Hello World')
    })

    /**
     * Retorna erro quando usePromptContext é usado fora do provider.
     *
     * @test
     * @scenario Hook fora do provider e fora da rota /gabi
     * @dado Um componente sem PromptProvider
     * @quando usePromptContext é chamado
     * @entao Deve lançar um erro
     */
    it('deveriaLancarErroQuandoUsePromptContextForaDoProvider', () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation()

        expect(() => {
            render(
                <MemoryRouter>
                    <TestComponent />
                </MemoryRouter>
            )
        }).toThrow()

        consoleSpy.mockRestore()
    })

    /**
     * Retorna no-op para rota /gabi.
     *
     * @test
     * @scenario Hook em rota /gabi
     * @dado usePromptContext em rota /gabi sem provider
     * @quando Hook é chamado nesta rota
     * @entao Deve retornar no-op sem erro
     */
    it('deveriaRetornarNoOpParaRotaGabi', () => {
        const TestComponentGabi = () => {
            const { promptContent } = usePromptContext()
            return <div data-testid='gabi-content'>{promptContent || 'empty'}</div>
        }

        render(
            <MemoryRouter initialEntries={['/gabi']}>
                <TestComponentGabi />
            </MemoryRouter>
        )

        expect(screen.getByTestId('gabi-content')).toHaveTextContent('empty')
    })
})
