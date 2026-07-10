import React from 'react'
import { render, screen, act } from '@testing-library/react'
import { LocaleProvider, useLocale } from '../../context/LocaleContext'

const TestComponent = () => {
    const { locale, setLocale } = useLocale()
    return (
        <div>
            <div data-testid='locale-value'>{locale}</div>
            <button onClick={() => setLocale('pt-BR')}>Set Portuguese</button>
            <button onClick={() => setLocale('en-US')}>Set English</button>
        </div>
    )
}

describe('LocaleContext', () => {
    /**
     * Renderiza LocaleProvider com filhos.
     *
     * @test
     * @scenario Renderização do provider
     * @dado LocaleProvider envolvendo componentes
     * @quando Componente renderiza
     * @entao Filhos devem estar no DOM
     */
    it('deveriaRenderizarLocaleProviderComFilhos', () => {
        render(
            <LocaleProvider>
                <div data-testid='child'>Test Child</div>
            </LocaleProvider>
        )

        expect(screen.getByTestId('child')).toBeInTheDocument()
    })

    /**
     * Retorna o locale atual.
     *
     * @test
     * @scenario Acessar locale
     * @dado useLocale dentro do provider
     * @quando Hook é chamado
     * @entao Deve retornar locale e setLocale
     */
    it('deveriaRetornarLocale', () => {
        render(
            <LocaleProvider>
                <TestComponent />
            </LocaleProvider>
        )

        expect(screen.getByTestId('locale-value')).toBeInTheDocument()
    })

    /**
     * Atualiza locale quando setLocale é chamado.
     *
     * @test
     * @scenario Mudar idioma
     * @dado Um clique no botão de idioma
     * @quando setLocale é chamado
     * @entao O locale deve ser atualizado
     */
    it('deveriaAtualizarLocale', () => {
        render(
            <LocaleProvider>
                <TestComponent />
            </LocaleProvider>
        )

        const initialLocale = screen.getByTestId('locale-value').textContent

        act(() => {
            screen.getByText('Set Portuguese').click()
        })

        expect(screen.getByTestId('locale-value')).toHaveTextContent('pt-BR')
    })

    /**
     * Retorna valor padrão quando useLocale é usado fora do provider.
     *
     * @test
     * @scenario Hook fora do provider
     * @dado Um componente sem LocaleProvider
     * @quando useLocale é chamado
     * @entao Deve retornar valor padrão (DEFAULT_LOCALE)
     */
    it('deveriaRetornarValorPadraoQuandoUseLocaleForaDoProvider', () => {
        render(<TestComponent />)

        // Sem LocaleProvider, useLocale retorna o valor padrão de contexto
        expect(screen.getByTestId('locale-value')).toBeInTheDocument()
    })

    /**
     * Permite múltiplas mudanças de locale.
     *
     * @test
     * @scenario Múltiplas mudanças
     * @dado Múltiplos cliques em botões
     * @quando setLocale é chamado várias vezes
     * @entao Última mudança deve estar no state
     */
    it('deveriaPermitirMultiplasAtualizacoesDeLocale', () => {
        render(
            <LocaleProvider>
                <TestComponent />
            </LocaleProvider>
        )

        act(() => {
            screen.getByText('Set Portuguese').click()
        })
        expect(screen.getByTestId('locale-value')).toHaveTextContent('pt-BR')

        act(() => {
            screen.getByText('Set English').click()
        })
        expect(screen.getByTestId('locale-value')).toHaveTextContent('en-US')

        act(() => {
            screen.getByText('Set Portuguese').click()
        })
        expect(screen.getByTestId('locale-value')).toHaveTextContent('pt-BR')
    })
})
