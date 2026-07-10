import React from 'react'
import { render, screen, act } from '@testing-library/react'
import { AgentProvider, useAgent } from '../../context/AgentContext'

const TestComponent = () => {
    const { agentId, setAgentId, clearAgentId, isAgentActive } = useAgent()
    return (
        <div>
            <div data-testid='agent-id'>{agentId || 'none'}</div>
            <div data-testid='agent-active'>{isAgentActive.toString()}</div>
            <button onClick={() => setAgentId('gabi')}>Set Gabi</button>
            <button onClick={() => setAgentId('tic')}>Set TIC</button>
            <button onClick={clearAgentId}>Clear Agent</button>
        </div>
    )
}

describe('AgentContext', () => {
    /**
     * Renderiza AgentProvider com filhos.
     *
     * @test
     * @scenario Renderização do provider
     * @dado AgentProvider envolvendo componentes
     * @quando Componente renderiza
     * @entao Filhos devem estar no DOM
     */
    it('deveriaRenderizarAgentProviderComFilhos', () => {
        render(
            <AgentProvider>
                <div data-testid='child'>Test Child</div>
            </AgentProvider>
        )

        expect(screen.getByTestId('child')).toBeInTheDocument()
    })

    /**
     * Inicializa agentId como null e isAgentActive como false.
     *
     * @test
     * @scenario Estado inicial
     * @dado AgentProvider recém-renderizado
     * @quando useAgent é chamado
     * @entao agentId deve ser null e isAgentActive deve ser false
     */
    it('deveriaInicializarAgentIdComoNull', () => {
        render(
            <AgentProvider>
                <TestComponent />
            </AgentProvider>
        )

        expect(screen.getByTestId('agent-id')).toHaveTextContent('none')
        expect(screen.getByTestId('agent-active')).toHaveTextContent('false')
    })

    /**
     * Define agentId com sucesso.
     *
     * @test
     * @scenario Definir agente
     * @dado Um clique no botão de agente
     * @quando setAgentId é chamado
     * @entao agentId deve ser atualizado e isAgentActive deve ser true
     */
    it('deveriaDefinirAgentId', () => {
        render(
            <AgentProvider>
                <TestComponent />
            </AgentProvider>
        )

        act(() => {
            screen.getByText('Set Gabi').click()
        })

        expect(screen.getByTestId('agent-id')).toHaveTextContent('gabi')
        expect(screen.getByTestId('agent-active')).toHaveTextContent('true')
    })

    /**
     * Limpa agentId quando clearAgentId é chamado.
     *
     * @test
     * @scenario Limpar agente
     * @dado Um agente definido
     * @quando clearAgentId é chamado
     * @entao agentId deve voltar a null e isAgentActive deve ser false
     */
    it('deveriaLimparAgentId', () => {
        render(
            <AgentProvider>
                <TestComponent />
            </AgentProvider>
        )

        act(() => {
            screen.getByText('Set Gabi').click()
        })

        expect(screen.getByTestId('agent-active')).toHaveTextContent('true')

        act(() => {
            screen.getByText('Clear Agent').click()
        })

        expect(screen.getByTestId('agent-id')).toHaveTextContent('none')
        expect(screen.getByTestId('agent-active')).toHaveTextContent('false')
    })

    /**
     * Permite mudar entre agentes.
     *
     * @test
     * @scenario Mudar de agente
     * @dado Múltiplos cliques em botões de agentes
     * @quando setAgentId é chamado com valores diferentes
     * @entao O agentId deve ser atualizado para o último valor
     */
    it('deveriaPermitirMudarEntreAgentes', () => {
        render(
            <AgentProvider>
                <TestComponent />
            </AgentProvider>
        )

        act(() => {
            screen.getByText('Set Gabi').click()
        })
        expect(screen.getByTestId('agent-id')).toHaveTextContent('gabi')

        act(() => {
            screen.getByText('Set TIC').click()
        })
        expect(screen.getByTestId('agent-id')).toHaveTextContent('tic')

        act(() => {
            screen.getByText('Set Gabi').click()
        })
        expect(screen.getByTestId('agent-id')).toHaveTextContent('gabi')
    })

    /**
     * Retorna erro quando useAgent é usado fora do provider.
     *
     * @test
     * @scenario Hook fora do provider
     * @dado Um componente sem AgentProvider
     * @quando useAgent é chamado
     * @entao Deve lançar um erro
     */
    it('deveriaLancarErroQuandoUseAgentForaDoProvider', () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation()

        expect(() => {
            render(<TestComponent />)
        }).toThrow()

        consoleSpy.mockRestore()
    })

    /**
     * Computa isAgentActive corretamente.
     *
     * @test
     * @scenario Propriedade computada isAgentActive
     * @dado agentId com valor
     * @quando useAgent é chamado
     * @entao isAgentActive deve ser true
     */
    it('deveriaComputarIsAgentActiveCorretamente', () => {
        render(
            <AgentProvider>
                <TestComponent />
            </AgentProvider>
        )

        act(() => {
            screen.getByText('Set Gabi').click()
        })

        expect(screen.getByTestId('agent-active')).toHaveTextContent('true')

        act(() => {
            screen.getByText('Clear Agent').click()
        })

        expect(screen.getByTestId('agent-active')).toHaveTextContent('false')
    })
})
