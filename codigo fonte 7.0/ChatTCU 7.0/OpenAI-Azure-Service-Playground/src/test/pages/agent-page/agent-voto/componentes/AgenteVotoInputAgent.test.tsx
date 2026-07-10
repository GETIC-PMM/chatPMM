// Testes para o componente AgenteVotoInputAgent
import React from 'react'
import { fireEvent, render } from '@testing-library/react'
import { IntlProvider, useIntl } from 'react-intl'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import AgenteVotoInputAgent from '../../../../../../src/pages/agent-page/agente-voto/componentes/AgenteVotoInputAgent'
import { IChat } from 'src/infrastructure/utils/types'
import labels from '../../../../../../src/locales/pt-BR/labels'
import messages from '../../../../../../src/locales/pt-BR/messages'
import { setIntl } from 'src/locales/intlHelper'
import { AlertProvider } from 'src/context/AlertContext'

jest.mock('../../../../../../src/locales/intlHelper', () => ({
    formatMessage: (id: string) => id,
    setIntl: jest.fn()
}))

describe('AgenteVotoInputAgent', () => {
    const chatExemplo: IChat = {
        id: '1',
        mensagens: [],
        arquivado: false,
        isLoading: false
    }
    const onUnArchiveChat = jest.fn()
    const acaoAoEnviarMensagem = jest.fn()
    const handleStopChatProcess = jest.fn().mockResolvedValue(undefined)
    const profile = { nome: 'Usuário' }
    const allMessages = { ...labels, ...messages }

    function renderWithIntl(children: React.ReactNode) {
        function IntlInitializer({ children }: { children: React.ReactNode }) {
            const intl = useIntl()
            React.useEffect(() => {
                setIntl(intl)
            }, [intl])
            return <>{children}</>
        }
        const queryClient = new QueryClient()
        return render(
            <QueryClientProvider client={queryClient}>
                <AlertProvider>
                    <IntlProvider
                        locale='pt-BR'
                        messages={allMessages}>
                        <IntlInitializer>{children}</IntlInitializer>
                    </IntlProvider>
                </AlertProvider>
            </QueryClientProvider>
        )
    }

    it('deve exibir o InputAgent quando o chat não está arquivado e não é compartilhado', () => {
        const { container } = renderWithIntl(
            <AgenteVotoInputAgent
                activeChat={chatExemplo}
                isSharedChat={false}
                disableInput={false}
                disableSelectModel={false}
                hasThreadId={false}
                onUnArchiveChat={onUnArchiveChat}
                acaoAoEnviarMensagem={acaoAoEnviarMensagem}
                profile={profile}
                streamRunning={false}
                handleStopChatProcess={handleStopChatProcess}
            />
        )
        expect(container.querySelector('.chat-box__botao-desarquivar')).toBeNull()
    })

    it('deve exibir mensagem de arquivado e botão desarquivar quando chat está arquivado', () => {
        const chatArquivado: IChat = {
            ...chatExemplo,
            arquivado: true
        }
        const { container, getByText } = renderWithIntl(
            <AgenteVotoInputAgent
                activeChat={chatArquivado}
                isSharedChat={false}
                disableInput={false}
                disableSelectModel={false}
                hasThreadId={false}
                onUnArchiveChat={onUnArchiveChat}
                acaoAoEnviarMensagem={acaoAoEnviarMensagem}
                profile={profile}
                streamRunning={false}
                handleStopChatProcess={handleStopChatProcess}
            />
        )

        expect(container.querySelector('.chat-box__botao-desarquivar')).not.toBeNull()
        fireEvent.click(getByText('label.desarquivar'))
        expect(onUnArchiveChat).toHaveBeenCalled()
    })
})
