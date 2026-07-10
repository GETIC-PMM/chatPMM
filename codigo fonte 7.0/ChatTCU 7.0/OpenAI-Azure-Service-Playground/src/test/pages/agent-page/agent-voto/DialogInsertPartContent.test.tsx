import { render, screen, fireEvent } from '@testing-library/react'
import React from 'react'
import { DialogInsertPartContent } from '../../../../pages/agent-page/agente-voto/DialogInsertPartContent'
import { IDocumentoVotePartProcess } from '../../../../shared/interfaces/AgentPageInterfaces'

describe('DialogInsertPartContent Component', () => {
    const mockProps = {
        numberNewPart: '',
        setNumberNewPart: jest.fn(),
        inputRefNumberNewPart: React.createRef<HTMLInputElement>(),
        sendCommandToGetPartProcess: jest.fn(),
        newPartSearched: {} as IDocumentoVotePartProcess,
        setNewPartSearched: jest.fn(),
        mensagemExibicao: 'Mensagem de exibição'
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    it('should call sendCommandToGetPartProcess when search icon is clicked', () => {
        render(<DialogInsertPartContent {...mockProps} />)
        const button = screen.getByRole('button')
        fireEvent.click(button)
        expect(mockProps.sendCommandToGetPartProcess).toHaveBeenCalledWith('')
    })

    it('should display searched part details when newPartSearched has data', () => {
        const newPartSearched = {
            numero_ordem_peca: 1,
            assunto: 'Test assunto',
            data_hora_juntada: '2023-01-01T10:00:00Z',
            tipo_documento: 'Instrução normativa'
        } as IDocumentoVotePartProcess

        render(
            <DialogInsertPartContent
                {...mockProps}
                newPartSearched={newPartSearched}
            />
        )

        expect(screen.getByText('Esta é a peça que você deseja adicionar?')).toBeInTheDocument()
        expect(screen.getByText('1 - Test assunto')).toBeInTheDocument()
        expect(screen.getByText('01/01/23 - Instrução normativa')).toBeInTheDocument()
    })

    it('should truncate long subject text in searched part details', () => {
        const newPartSearched = {
            numero_ordem_peca: 1,
            assunto: 'A'.repeat(100),
            data_hora_juntada: '2023-01-01T10:00:00Z',
            tipo_documento: 'Instrução normativa'
        } as IDocumentoVotePartProcess

        render(
            <DialogInsertPartContent
                {...mockProps}
                newPartSearched={newPartSearched}
            />
        )

        expect(screen.getByText(/A{80}\.\.\.$/)).toBeInTheDocument()
    })

    it('should clear searched part and input when close icon is clicked', () => {
        const newPartSearched = {
            numero_ordem_peca: 1,
            assunto: 'Test assunto',
            data_hora_juntada: '2023-01-01T10:00:00Z',
            tipo_documento: 'Instrução normativa'
        } as IDocumentoVotePartProcess

        render(
            <DialogInsertPartContent
                {...mockProps}
                newPartSearched={newPartSearched}
            />
        )

        const closeButton = screen.getByRole('button', { name: 'close-button' })
        fireEvent.click(closeButton)

        expect(mockProps.setNewPartSearched).toHaveBeenCalledWith({} as IDocumentoVotePartProcess)
        expect(mockProps.setNumberNewPart).toHaveBeenCalledWith('')
    })

    it('should display mensagemExibicao text', () => {
        render(<DialogInsertPartContent {...mockProps} />)
        expect(screen.getByText('Mensagem de exibição')).toBeInTheDocument()
    })

    it('should format date correctly in searched part details', () => {
        const newPartSearched = {
            numero_ordem_peca: 1,
            assunto: 'Test assunto',
            data_hora_juntada: '2023-01-01T10:00:00Z',
            tipo_documento: 'Instrução normativa'
        } as IDocumentoVotePartProcess

        render(
            <DialogInsertPartContent
                {...mockProps}
                newPartSearched={newPartSearched}
            />
        )

        expect(screen.getByText('01/01/23 - Instrução normativa')).toBeInTheDocument()
    })
})
