// Testes para o componente AgenteVotoAcoesTopo
import React from 'react'
import { fireEvent, render } from '@testing-library/react'
import AgenteVotoAcoesTopo from '../../../../../../src/pages/agent-page/agente-voto/componentes/AgenteVotoAcoesTopo'

describe('AgenteVotoAcoesTopo', () => {
    const chatExemplo = {
        id: '1',
        titulo: 'Chat Exemplo',
        mensagens: [1] as any[],
        arquivado: false,
        isLoading: false
    }
    const onCompartilhar = jest.fn()

    it('deve exibir o botão Compartilhar quando podeCompartilhar for verdadeiro', () => {
        const { getByText } = render(
            <AgenteVotoAcoesTopo
                activeChat={chatExemplo}
                isSharedChat={false}
                onCompartilhar={onCompartilhar}
            />
        )
        expect(getByText('Compartilhar')).toBeInTheDocument()
    })

    it('deve chamar onCompartilhar ao clicar no botão Compartilhar', () => {
        const { getByText } = render(
            <AgenteVotoAcoesTopo
                activeChat={chatExemplo}
                isSharedChat={false}
                onCompartilhar={onCompartilhar}
            />
        )
        fireEvent.click(getByText('Compartilhar'))
        expect(onCompartilhar).toHaveBeenCalled()
    })
})
