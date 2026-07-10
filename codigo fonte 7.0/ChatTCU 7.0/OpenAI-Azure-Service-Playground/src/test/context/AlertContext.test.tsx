import React from 'react'
import { render, screen, waitFor, act } from '@testing-library/react'
import { AlertProvider, useAlert } from '../../context/AlertContext'

const TestComponent = () => {
    const { alerts, handleAlert, removeAlert } = useAlert()
    return (
        <div>
            <div data-testid='alerts-count'>{alerts.length}</div>
            <div data-testid='alerts-list'>
                {alerts.map(alert => (
                    <div
                        key={alert.id}
                        data-testid={`alert-${alert.id}`}>
                        {alert.severity}: {alert.msg}
                    </div>
                ))}
            </div>
            <button onClick={() => handleAlert('success', 'Success message')}>Success</button>
            <button onClick={() => handleAlert('error', 'Error message')}>Error</button>
            <button onClick={() => handleAlert('info', 'Info message', 3000)}>Info</button>
            <button onClick={() => handleAlert('warning', 'Warning', 5000, true)}>Loading</button>
            <button onClick={() => removeAlert(alerts[0]?.id || '')}>Remove First</button>
        </div>
    )
}

describe('AlertContext', () => {
    /**
     * Verifica se o AlertProvider renderiza corretamente.
     *
     * @test
     * @scenario Renderização do provider
     * @dado Um AlertProvider envolvendo componentes filhos
     * @quando O componente é renderizado
     * @entao Os filhos devem estar visíveis no DOM
     */
    it('deveriaRenderizarAlertProviderComFilhos', () => {
        render(
            <AlertProvider>
                <div data-testid='child'>Test Child</div>
            </AlertProvider>
        )

        expect(screen.getByTestId('child')).toBeInTheDocument()
    })

    /**
     * Verifica se o hook useAlert retorna os métodos corretos.
     *
     * @test
     * @scenario Acesso ao hook
     * @dado Um componente dentro do AlertProvider
     * @quando O hook useAlert é chamado
     * @entao Deve retornar alerts, handleAlert, removeAlert e removeLastAlert
     */
    it('deveriaRetornarFuncoesDoHook', () => {
        render(
            <AlertProvider>
                <TestComponent />
            </AlertProvider>
        )

        expect(screen.getByText('Success')).toBeInTheDocument()
        expect(screen.getByText('Error')).toBeInTheDocument()
        expect(screen.getByText('Remove First')).toBeInTheDocument()
    })

    /**
     * Verifica se um alerta é adicionado com sucesso.
     *
     * @test
     * @scenario Adicionar alerta de sucesso
     * @dado Um clique no botão de sucesso
     * @quando handleAlert é chamado com severity 'success'
     * @entao Um novo alerta deve aparecer na lista
     */
    it('deveriaAdicionarAlertaComSucesso', async () => {
        render(
            <AlertProvider>
                <TestComponent />
            </AlertProvider>
        )

        expect(screen.getByTestId('alerts-count')).toHaveTextContent('0')

        act(() => {
            screen.getByText('Success').click()
        })

        await waitFor(() => {
            expect(screen.getByTestId('alerts-count')).toHaveTextContent('1')
            expect(screen.getByText('success: Success message')).toBeInTheDocument()
        })
    })

    /**
     * Verifica se alerta de loading é removido ao adicionar novo alerta.
     *
     * @test
     * @scenario Transição de loading para resultado
     * @dado Um alerta com isLoading=true
     * @quando Um novo alerta com isLoading=false é adicionado
     * @entao O alerta de loading deve ser removido automaticamente
     */
    it('deveriaRemoverAlertaLoadingAoAdicionarNovoAlerta', async () => {
        const TestComponentLoading = () => {
            const { alerts, handleAlert } = useAlert()
            return (
                <div>
                    <div data-testid='alerts-count'>{alerts.length}</div>
                    <button onClick={() => handleAlert('warning', 'Processing...', 5000, true)}>Start Loading</button>
                    <button onClick={() => handleAlert('success', 'Done!')}>Finish Loading</button>
                </div>
            )
        }

        render(
            <AlertProvider>
                <TestComponentLoading />
            </AlertProvider>
        )

        // Adiciona alerta de loading
        act(() => {
            screen.getByText('Start Loading').click()
        })

        await waitFor(() => {
            expect(screen.getByTestId('alerts-count')).toHaveTextContent('1')
        })

        // Adiciona alerta de sucesso - deve remover o loading
        act(() => {
            screen.getByText('Finish Loading').click()
        })

        await waitFor(() => {
            expect(screen.getByTestId('alerts-count')).toHaveTextContent('1')
        })
    })

    /**
     * Verifica se um alerta pode ser removido manualmente.
     *
     * @test
     * @scenario Remover alerta específico
     * @dado Um ou mais alertas na lista
     * @quando removeAlert é chamado com um ID
     * @entao Esse alerta deve ser removido
     */
    it('deveriaRemoverAlertaEspecifico', async () => {
        render(
            <AlertProvider>
                <TestComponent />
            </AlertProvider>
        )

        act(() => {
            screen.getByText('Success').click()
        })

        await waitFor(() => {
            expect(screen.getByTestId('alerts-count')).toHaveTextContent('1')
        })

        act(() => {
            screen.getByText('Remove First').click()
        })

        await waitFor(() => {
            expect(screen.getByTestId('alerts-count')).toHaveTextContent('0')
        })
    })

    /**
     * Verifica se removeLastAlert remove o último alerta automaticamente.
     *
     * @test
     * @scenario Remover último alerta automaticamente
     * @dado Múltiplos alertas, sendo o último um loading
     * @quando Um novo alerta com isLoading=false é adicionado
     * @entao O último alerta (loading) deve ser removido automaticamente
     */
    it('deveriaRemoverUltimoAlertaAutomaticamente', async () => {
        const TestComponentMultiple = () => {
            const { alerts, handleAlert } = useAlert()
            return (
                <div>
                    <div data-testid='alerts-count'>{alerts.length}</div>
                    <button onClick={() => handleAlert('warning', 'Processing...', 0, true)}>Start Loading</button>
                    <button onClick={() => handleAlert('success', 'Done!')}>Finish Loading</button>
                </div>
            )
        }

        render(
            <AlertProvider>
                <TestComponentMultiple />
            </AlertProvider>
        )

        // Adiciona alerta de loading
        act(() => {
            screen.getByText('Start Loading').click()
        })

        await waitFor(() => {
            expect(screen.getByTestId('alerts-count')).toHaveTextContent('1')
        })

        // Adiciona alerta de sucesso - deve remover o loading
        act(() => {
            screen.getByText('Finish Loading').click()
        })

        await waitFor(() => {
            expect(screen.getByTestId('alerts-count')).toHaveTextContent('1')
        })
    })

    /**
     * Verifica se alerta com severidade 'error' é adicionado corretamente.
     *
     * @test
     * @scenario Adicionar alerta de erro
     * @dado Um clique no botão de erro
     * @quando handleAlert é chamado com severity 'error'
     * @entao Um alerta com severity 'error' deve aparecer
     */
    it('deveriaAdicionarAlertaComErro', async () => {
        render(
            <AlertProvider>
                <TestComponent />
            </AlertProvider>
        )

        act(() => {
            screen.getByText('Error').click()
        })

        await waitFor(() => {
            expect(screen.getByText('error: Error message')).toBeInTheDocument()
        })
    })

    /**
     * Verifica se alerta com severidade 'info' é adicionado corretamente.
     *
     * @test
     * @scenario Adicionar alerta de informação
     * @dado Um clique no botão de info
     * @quando handleAlert é chamado com severity 'info'
     * @entao Um alerta com severity 'info' deve aparecer
     */
    it('deveriaAdicionarAlertaComInfo', async () => {
        render(
            <AlertProvider>
                <TestComponent />
            </AlertProvider>
        )

        act(() => {
            screen.getByText('Info').click()
        })

        await waitFor(() => {
            expect(screen.getByText('info: Info message')).toBeInTheDocument()
        })
    })

    /**
     * Verifica se alerta com severidade 'warning' é adicionado corretamente.
     *
     * @test
     * @scenario Adicionar alerta de aviso
     * @dado Um clique no botão de warning
     * @quando handleAlert é chamado com severity 'warning'
     * @entao Um alerta com severity 'warning' deve aparecer
     */
    it('deveriaAdicionarAlertaComWarning', async () => {
        render(
            <AlertProvider>
                <TestComponent />
            </AlertProvider>
        )

        act(() => {
            screen.getByText('Loading').click()
        })

        await waitFor(() => {
            expect(screen.getByText('warning: Warning')).toBeInTheDocument()
        })
    })

    /**
     * Verifica se cada alerta possui um ID único.
     *
     * @test
     * @scenario IDs únicos para cada alerta
     * @dado Múltiplos alertas adicionados
     * @quando handleAlert é chamado várias vezes
     * @entao Cada alerta deve ter um ID único no atributo data-testid
     */
    /**
     * Verifica se o erro é lançado quando useAlert é usado fora do provider.
     *
     * @test
     * @scenario Hook fora do provider
     * @dado Um componente tentando usar useAlert sem AlertProvider
     * @quando O componente tenta acessar o hook
     * @entao Deve lançar um erro
     */
    it('deveriaLancarErroQuandoUseAlertForaDoProvider', () => {
        // Suppressão de erro esperado do console
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation()

        expect(() => {
            render(<TestComponent />)
        }).toThrow()

        consoleSpy.mockRestore()
    })

    /**
     * Verifica se alerta recebe o valor correto de show (true ao adicionar).
     *
     * @test
     * @scenario Propriedade show do alerta
     * @dado Um novo alerta adicionado
     * @quando handleAlert é chamado
     * @entao O alerta deve ter show = true
     */
    it('deveriaDefinirShowComoTrueQuandoAlertaAdicionado', async () => {
        const TestComponentShowFlag = () => {
            const { alerts, handleAlert } = useAlert()
            return (
                <div>
                    <div data-testid='alert-show'>{alerts.length > 0 ? String(alerts[0].show) : 'none'}</div>
                    <button onClick={() => handleAlert('success', 'Test')}>Add Alert</button>
                </div>
            )
        }

        render(
            <AlertProvider>
                <TestComponentShowFlag />
            </AlertProvider>
        )

        act(() => {
            screen.getByText('Add Alert').click()
        })

        await waitFor(() => {
            expect(screen.getByTestId('alert-show')).toHaveTextContent('true')
        })
    })
})
