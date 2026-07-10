import React from 'react'
import { render, screen, act } from '@testing-library/react'
import { PromptUIProvider, usePromptUIContext } from '../../context/PromptUIContext'

const TestComponent = () => {
    const {
        openCreatePromptModal,
        setOpenCreatePromptModal,
        promptLibraryDrawerOpen,
        setPromptLibraryDrawerOpen,
        promptModalText,
        setPromptModalText
    } = usePromptUIContext()
    return (
        <div>
            <div data-testid='create-modal'>{openCreatePromptModal.toString()}</div>
            <div data-testid='drawer-open'>{promptLibraryDrawerOpen.toString()}</div>
            <div data-testid='modal-text'>{promptModalText || 'empty'}</div>
            <button onClick={() => setOpenCreatePromptModal(true)}>Open Create Modal</button>
            <button onClick={() => setOpenCreatePromptModal(false)}>Close Create Modal</button>
            <button onClick={() => setPromptLibraryDrawerOpen(true)}>Open Drawer</button>
            <button onClick={() => setPromptLibraryDrawerOpen(false)}>Close Drawer</button>
            <button onClick={() => setPromptModalText('New Prompt')}>Set Text</button>
            <button onClick={() => setPromptModalText('')}>Clear Text</button>
        </div>
    )
}

describe('PromptUIContext', () => {
    /**
     * Renderiza PromptUIProvider com filhos.
     *
     * @test
     * @scenario Renderização do provider
     * @dado PromptUIProvider envolvendo componentes
     * @quando Componente renderiza
     * @entao Filhos devem estar no DOM
     */
    it('deveriaRenderizarPromptUIProviderComFilhos', () => {
        render(
            <PromptUIProvider>
                <div data-testid='child'>Test Child</div>
            </PromptUIProvider>
        )

        expect(screen.getByTestId('child')).toBeInTheDocument()
    })

    /**
     * Inicializa estados como false/empty.
     *
     * @test
     * @scenario Estado inicial
     * @dado PromptUIProvider recém-renderizado
     * @quando usePromptUIContext é chamado
     * @entao Estados devem ser inicializados
     */
    it('deveriaInicializarEstados', () => {
        render(
            <PromptUIProvider>
                <TestComponent />
            </PromptUIProvider>
        )

        expect(screen.getByTestId('create-modal')).toHaveTextContent('false')
        expect(screen.getByTestId('drawer-open')).toHaveTextContent('false')
        expect(screen.getByTestId('modal-text')).toHaveTextContent('empty')
    })

    /**
     * Abre e fecha modal de criação.
     *
     * @test
     * @scenario Controlar modal de criação
     * @dado Cliques em botões de abrir/fechar
     * @quando setOpenCreatePromptModal é chamado
     * @entao openCreatePromptModal deve ser atualizado
     */
    it('deveriaControllarCreatePromptModal', () => {
        render(
            <PromptUIProvider>
                <TestComponent />
            </PromptUIProvider>
        )

        expect(screen.getByTestId('create-modal')).toHaveTextContent('false')

        act(() => {
            screen.getByText('Open Create Modal').click()
        })

        expect(screen.getByTestId('create-modal')).toHaveTextContent('true')

        act(() => {
            screen.getByText('Close Create Modal').click()
        })

        expect(screen.getByTestId('create-modal')).toHaveTextContent('false')
    })

    /**
     * Abre e fecha drawer de biblioteca.
     *
     * @test
     * @scenario Controlar drawer
     * @dado Cliques em botões de abrir/fechar
     * @quando setPromptLibraryDrawerOpen é chamado
     * @entao promptLibraryDrawerOpen deve ser atualizado
     */
    it('deveriaControllarPromptLibraryDrawer', () => {
        render(
            <PromptUIProvider>
                <TestComponent />
            </PromptUIProvider>
        )

        expect(screen.getByTestId('drawer-open')).toHaveTextContent('false')

        act(() => {
            screen.getByText('Open Drawer').click()
        })

        expect(screen.getByTestId('drawer-open')).toHaveTextContent('true')

        act(() => {
            screen.getByText('Close Drawer').click()
        })

        expect(screen.getByTestId('drawer-open')).toHaveTextContent('false')
    })

    /**
     * Atualiza texto do modal.
     *
     * @test
     * @scenario Editar texto
     * @dado Um clique no botão de set
     * @quando setPromptModalText é chamado
     * @entao promptModalText deve ser atualizado
     */
    it('deveriaAtualizarPromptModalText', () => {
        render(
            <PromptUIProvider>
                <TestComponent />
            </PromptUIProvider>
        )

        expect(screen.getByTestId('modal-text')).toHaveTextContent('empty')

        act(() => {
            screen.getByText('Set Text').click()
        })

        expect(screen.getByTestId('modal-text')).toHaveTextContent('New Prompt')

        act(() => {
            screen.getByText('Clear Text').click()
        })

        expect(screen.getByTestId('modal-text')).toHaveTextContent('empty')
    })

    /**
     * Retorna erro quando usePromptUIContext é usado fora do provider.
     *
     * @test
     * @scenario Hook fora do provider
     * @dado Um componente sem PromptUIProvider
     * @quando usePromptUIContext é chamado
     * @entao Deve lançar um erro
     */
    it('deveriaLancarErroQuandoUsePromptUIContextForaDoProvider', () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation()

        expect(() => {
            render(<TestComponent />)
        }).toThrow()

        consoleSpy.mockRestore()
    })

    /**
     * Permite múltiplas operações simultâneas.
     *
     * @test
     * @scenario Múltiplas operações
     * @dado Múltiplos cliques em diferentes botões
     * @quando Vários setters são chamados
     * @entao Todos os estados devem ser atualizados
     */
    it('deveriaPermitirMultiplasOperacoes', () => {
        render(
            <PromptUIProvider>
                <TestComponent />
            </PromptUIProvider>
        )

        act(() => {
            screen.getByText('Open Create Modal').click()
            screen.getByText('Open Drawer').click()
            screen.getByText('Set Text').click()
        })

        expect(screen.getByTestId('create-modal')).toHaveTextContent('true')
        expect(screen.getByTestId('drawer-open')).toHaveTextContent('true')
        expect(screen.getByTestId('modal-text')).toHaveTextContent('New Prompt')
    })
})
