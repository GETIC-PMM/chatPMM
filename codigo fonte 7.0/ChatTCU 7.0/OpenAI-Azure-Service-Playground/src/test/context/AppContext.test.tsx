import React from 'react'
import { render, screen } from '@testing-library/react'
import { EnvironmentContext, Environment } from '../../context/AppContext'

const TestComponent = () => {
    const environment = React.useContext(EnvironmentContext)
    return <div data-testid='environment'>{environment}</div>
}

describe('AppContext', () => {
    /**
     * Cria EnvironmentContext corretamente.
     *
     * @test
     * @scenario Verificar existência do contexto
     * @dado EnvironmentContext importado
     * @quando Contexto é renderizado
     * @entao Deve ser um objeto React.Context
     */
    it('deveriaExistirEnvironmentContext', () => {
        expect(EnvironmentContext).toBeDefined()
        expect(EnvironmentContext.Provider).toBeDefined()
        expect(EnvironmentContext.Consumer).toBeDefined()
    })

    /**
     * Renderiza componente com contexto indefinido.
     *
     * @test
     * @scenario Contexto sem provider
     * @dado Um componente consumidor sem provider
     * @quando Componente renderiza
     * @entao Deve renderizar sem erro (value será undefined)
     */
    it('deveriaRenderizarComContextoUndefined', () => {
        render(<TestComponent />)

        expect(screen.getByTestId('environment')).toBeInTheDocument()
    })

    /**
     * Define valor de contexto através de provider.
     *
     * @test
     * @scenario Provider com valor
     * @dado EnvironmentContext.Provider com valor
     * @quando Componente é renderizado dentro do provider
     * @entao Deve receber o valor definido
     */
    it('deveriaDefinirValorDoContexto', () => {
        render(
            <EnvironmentContext.Provider value={Environment.Teams}>
                <TestComponent />
            </EnvironmentContext.Provider>
        )

        expect(screen.getByTestId('environment')).toHaveTextContent('2')
    })

    /**
     * Permite definir valor Browser.
     *
     * @test
     * @scenario Environment.Browser
     * @dado Provider com Environment.Browser
     * @quando Componente é renderizado
     * @entao Deve exibir 'Browser'
     */
    it('deveriaDefinirEnvironmentComoBrowser', () => {
        render(
            <EnvironmentContext.Provider value={Environment.Browser}>
                <TestComponent />
            </EnvironmentContext.Provider>
        )

        expect(screen.getByTestId('environment')).toHaveTextContent('1')
    })

    /**
     * Permite definir valor Undefined.
     *
     * @test
     * @scenario Environment.Undefined
     * @dado Provider com Environment.Undefined
     * @quando Componente é renderizado
     * @entao Deve exibir 'Undefined'
     */
    it('deveriaDefinirEnvironmentComoUndefined', () => {
        render(
            <EnvironmentContext.Provider value={Environment.Undefined}>
                <TestComponent />
            </EnvironmentContext.Provider>
        )

        expect(screen.getByTestId('environment')).toHaveTextContent('0')
    })

    /**
     * Enum Environment possui valores corretos.
     *
     * @test
     * @scenario Valores do enum
     * @dado Environment enum
     * @quando Valores são acessados
     * @entao Deve conter Undefined, Browser e Teams
     */
    it('deveriaConterValoresCorretosDOEnum', () => {
        expect(Environment.Undefined).toBeDefined()
        expect(Environment.Browser).toBeDefined()
        expect(Environment.Teams).toBeDefined()
    })
})
