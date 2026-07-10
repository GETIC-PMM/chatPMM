// Testes para o componente AgenteVotoAcoesCompartilhamento
import React from 'react'
import { fireEvent, render } from '@testing-library/react'
import AgenteVotoAcoesCompartilhamento from '../../../../../../src/pages/agent-page/agente-voto/componentes/AgenteVotoAcoesCompartilhamento'

jest.mock('../../../../../../src/locales/intlHelper', () => ({
    formatMessage: (id: string) => id,
    setIntl: jest.fn()
}))

describe('AgenteVotoAcoesCompartilhamento', () => {
    const chatExemplo = {
        id: '1',
        titulo: 'Chat Exemplo',
        mensagens: [],
        isLoading: false
    }
    const onCloseModal = jest.fn()
    const onConfirmContinuar = jest.fn()
    const onGoToOriginalChat = jest.fn()
    const onRequestAdicionarAosMeusChats = jest.fn()

    it('deve exibir o modal de compartilhamento quando openShareModal for verdadeiro', () => {
        const { getByText } = render(
            <AgenteVotoAcoesCompartilhamento
                activeChat={chatExemplo}
                isChatOwner={false}
                isSharedChat={true}
                openShareModal={true}
                onCloseModal={onCloseModal}
                onConfirmContinuar={onConfirmContinuar}
                onGoToOriginalChat={onGoToOriginalChat}
                onRequestAdicionarAosMeusChats={onRequestAdicionarAosMeusChats}
            />
        )
        // Busca pelo texto ignorando acentuação e espaços extras
        expect(
            getByText(content => content.replace(/\s+/g, ' ').toLowerCase().includes('deseja adicionar este chat'))
        ).toBeInTheDocument()
    })

    it('deve chamar onCloseModal ao cancelar', () => {
        const { getByText } = render(
            <AgenteVotoAcoesCompartilhamento
                activeChat={chatExemplo}
                isChatOwner={false}
                isSharedChat={true}
                openShareModal={true}
                onCloseModal={onCloseModal}
                onConfirmContinuar={onConfirmContinuar}
                onGoToOriginalChat={onGoToOriginalChat}
                onRequestAdicionarAosMeusChats={onRequestAdicionarAosMeusChats}
            />
        )
        fireEvent.click(getByText('label.cancelar'))
        expect(onCloseModal).toHaveBeenCalled()
    })
})
