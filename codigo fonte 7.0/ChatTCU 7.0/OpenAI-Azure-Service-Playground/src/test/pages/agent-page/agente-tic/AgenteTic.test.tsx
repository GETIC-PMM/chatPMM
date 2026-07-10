import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import AgenteTic from 'src/pages/agent-page/agente-tic/AgenteTic'
import { EChunkResponseType } from 'src/shared/enums/AgentPageEnums'

import { createAxiosInstance } from 'src/infrastructure/api'
import { useQuery } from '@tanstack/react-query'

const mockHandleAlert = jest.fn()

jest.mock('src/context/AlertContext', () => ({
    useAlert: () => ({
        handleAlert: mockHandleAlert
    })
}))

jest.mock('src/infrastructure/api', () => ({
    createAxiosInstance: jest.fn(),
    listAllModels: jest.fn()
}))

jest.mock('@tanstack/react-query', () => ({
    useQuery: jest.fn()
}))

jest.mock('src/components/masked-input', () => ({
    MaskType: { PROCESSO: 'PROCESSO' },
    MaskedInput: ({ label, value, onChange, disabled }: any) => (
        <input
            aria-label={label}
            value={value}
            onChange={e => onChange(e.target.value)}
            disabled={disabled}
        />
    )
}))

jest.mock('src/components/operator/if', () => ({
    __esModule: true,
    default: ({ test, children }: any) => (test ? <>{children}</> : null)
}))

jest.mock('src/pages/agent-page/agente-tic/AgenteTicPdf', () => ({
    AgenteTicPdf: () => <div data-testid='agente-tic-pdf'>pdf</div>
}))

jest.mock('@react-pdf/renderer', () => ({
    PDFDownloadLink: ({ children }: any) => <div>{children({ loading: false })}</div>
}))

const mockedCreateAxiosInstance = createAxiosInstance as jest.Mock
const mockedUseQuery = useQuery as jest.Mock

describe('AgenteTic', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        mockedUseQuery.mockReturnValue({ isLoading: false })
    })

    it('renderiza estrutura principal e formulário inicial', () => {
        render(<AgenteTic />)

        expect(screen.getByText('Agente TIC (Área de Testes)')).toBeInTheDocument()
        expect(screen.getByLabelText('Número do Processo')).toBeInTheDocument()
        expect(screen.getByRole('button', { name: 'Enviar' })).toBeInTheDocument()
        expect(screen.getByRole('combobox')).toBeInTheDocument()
    })

    it('valida processo obrigatório antes de submeter', () => {
        render(<AgenteTic />)

        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        expect(mockHandleAlert).toHaveBeenCalledWith('warning', 'Por favor, informe o número do processo.')
        expect(mockedCreateAxiosInstance).not.toHaveBeenCalled()
    })

    it('mostra estado de loading de modelos quando query está carregando', () => {
        mockedUseQuery.mockReturnValue({ isLoading: true })

        render(<AgenteTic />)

        expect(screen.getByText('Carregando modelos...')).toBeInTheDocument()
    })

    it('processa retorno válido e exibe resultado da análise + botão imprimir', async () => {
        const axiosPost = jest.fn().mockResolvedValue({
            data: [
                {
                    type_msg: EChunkResponseType.MESSAGE,
                    status_node: 'SUCCESS',
                    content: 'Mensagem de sucesso'
                },
                {
                    type_msg: EChunkResponseType.CHAT_CONTENT,
                    status_node: 'foo',
                    content: 'Mensagem informativa'
                },
                {
                    type_msg: EChunkResponseType.METADATA,
                    node_name: 'AnalisePrestacaoContasTIC',
                    status_node: 'DONE',
                    content: JSON.stringify({
                        num_processo: '123456/2026-1',
                        modelo: 'GPT-4o',
                        analise: [{ regra: 'Regra A', explicacao: 'Explicação A', atendida: true }]
                    })
                }
            ]
        })

        mockedCreateAxiosInstance.mockResolvedValue({ post: axiosPost })

        render(<AgenteTic />)

        fireEvent.change(screen.getByLabelText('Número do Processo'), {
            target: { value: '123456/2026-1' }
        })
        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        await waitFor(() => {
            expect(mockedCreateAxiosInstance).toHaveBeenCalledTimes(1)
            expect(axiosPost).toHaveBeenCalledWith('/api/v2/agent/tic', {
                parametro_modelo_llm: 'GPT-4o',
                prompt_usuario: '123456/2026-1'
            })
        })

        await waitFor(() => {
            expect(screen.getByText('Resultado da Análise :')).toBeInTheDocument()
            expect(screen.getByText('Regra A')).toBeInTheDocument()
            expect(screen.getByText('Atendida')).toBeInTheDocument()
            expect(screen.getByRole('button', { name: 'Imprimir' })).toBeInTheDocument()
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Solicitação enviada com sucesso!')
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Mensagem de sucesso')
        expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Mensagem informativa')
    })

    it('exibe erro quando resposta não é array', async () => {
        const axiosPost = jest.fn().mockResolvedValue({ data: { invalid: true } })
        mockedCreateAxiosInstance.mockResolvedValue({ post: axiosPost })

        render(<AgenteTic />)

        fireEvent.change(screen.getByLabelText('Número do Processo'), {
            target: { value: '888888/2026-0' }
        })
        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Formato de resposta inesperado.')
        })
    })

    it('exibe erro quando metadata vem com JSON inválido', async () => {
        const axiosPost = jest.fn().mockResolvedValue({
            data: [
                {
                    type_msg: EChunkResponseType.METADATA,
                    node_name: 'AnalisePrestacaoContasTIC',
                    status_node: 'DONE',
                    content: '{invalido'
                }
            ]
        })
        mockedCreateAxiosInstance.mockResolvedValue({ post: axiosPost })

        render(<AgenteTic />)

        fireEvent.change(screen.getByLabelText('Número do Processo'), {
            target: { value: '777777/2026-0' }
        })
        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao processar a resposta da análise.')
        })
    })

    it('exibe erro quando request falha', async () => {
        mockedCreateAxiosInstance.mockRejectedValue(new Error('network fail'))

        render(<AgenteTic />)

        fireEvent.change(screen.getByLabelText('Número do Processo'), {
            target: { value: '999999/2026-0' }
        })
        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith(
                'error',
                'Erro ao processar a solicitação. Por favor, tente novamente.'
            )
        })
    })
})
