import React from 'react'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import AgenteTicSSE from 'src/pages/agent-page/agente-tic/AgenteTicSSE'
import { EChunkResponseType } from 'src/shared/enums/AgentPageEnums'

import getAccesToken from 'src/infrastructure/api/access_token'
import { useQuery } from '@tanstack/react-query'

const mockHandleAlert = jest.fn()
const mockListAllModels = jest.fn()

let mockProfile = { perfilDev: true }

jest.mock('src/context/AlertContext', () => ({
    useAlert: () => ({
        handleAlert: mockHandleAlert
    })
}))

jest.mock('src/hooks/useUserInfo', () => ({
    useUserInfo: () => mockProfile
}))

jest.mock('src/infrastructure/api', () => ({
    listAllModels: () => mockListAllModels()
}))

jest.mock('src/infrastructure/api/access_token', () => jest.fn())

jest.mock('@tanstack/react-query', () => ({
    useQuery: jest.fn()
}))

jest.mock('src/components/simple-loading/SimpleLoading', () => () => <div data-testid='simple-loading'>loading</div>)

jest.mock('src/components/operator/if', () => ({
    __esModule: true,
    default: ({ test, children }: any) => (test ? <>{children}</> : null)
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

jest.mock('src/pages/agent-page/agente-tic/AgenteTicPdf', () => ({
    AgenteTicPdf: () => <div data-testid='agente-tic-pdf'>pdf</div>
}))

jest.mock('@react-pdf/renderer', () => ({
    PDFDownloadLink: ({ children }: any) => <div>{children({ loading: false })}</div>
}))

const mockedGetAccessToken = getAccesToken as jest.Mock
const mockedUseQuery = useQuery as jest.Mock

const buildStreamResponse = (chunks: string[]) => {
    let index = 0
    const reader = {
        read: jest.fn(async () => {
            if (index < chunks.length) {
                return { done: false, value: chunks[index++] }
            }
            return { done: true, value: '' }
        })
    }

    return {
        status: 200,
        body: {
            pipeThrough: () => ({
                getReader: () => reader
            })
        }
    }
}

describe('AgenteTicSSE', () => {
    const originalFetch = globalThis.fetch
    const originalTextDecoderStream = (globalThis as any).TextDecoderStream
    const globalAny = globalThis as any

    beforeEach(() => {
        jest.clearAllMocks()
        mockProfile = { perfilDev: true }

        mockedUseQuery.mockImplementation(() => {
            return { isLoading: false }
        })

        mockedGetAccessToken.mockResolvedValue('token-test')
        globalAny.fetch = jest.fn()
        globalAny.TextDecoderStream = class MockTextDecoderStream {
            readonly mocked = true
        }
    })

    afterAll(() => {
        globalAny.fetch = originalFetch
        globalAny.TextDecoderStream = originalTextDecoderStream
    })

    it('renderiza estrutura principal e campos do formulário', () => {
        render(<AgenteTicSSE />)

        expect(screen.getByText('Agente TIC - SSE (Área de Testes)')).toBeInTheDocument()
        expect(screen.getByLabelText('Número do Processo')).toBeInTheDocument()
        expect(screen.getByText('Enviar')).toBeInTheDocument()
        expect(screen.getByRole('combobox')).toBeInTheDocument()
    })

    it('valida processo obrigatório antes de enviar', () => {
        render(<AgenteTicSSE />)

        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        expect(mockHandleAlert).toHaveBeenCalledWith('warning', 'Por favor, informe o número do processo.')
        expect(globalThis.fetch).not.toHaveBeenCalled()
    })

    it('processa stream SSE com sucesso, atualiza peças e exibe resultado final', async () => {
        const eventChat = {
            type_msg: EChunkResponseType.CHAT_CONTENT,
            node_name: 'NodePeca',
            status_node: 'PROCESSING',
            content: 'Processando peça 12345678'
        }

        const eventMetadata = {
            type_msg: EChunkResponseType.METADATA,
            node_name: 'AnalisePrestacaoContasTIC',
            status_node: 'DONE',
            content: JSON.stringify({
                num_processo: '123456/2026-1',
                modelo: 'GPT-4o',
                analise: [{ regra: 'Regra 1', explicacao: 'Explicação 1', atendida: true }]
            })
        }

        const chunk = `data: ${JSON.stringify(eventChat)}\n\ndata: ${JSON.stringify(eventMetadata)}\n\n`
        ;(globalThis.fetch as jest.Mock).mockResolvedValue(buildStreamResponse([chunk]))

        render(<AgenteTicSSE />)

        fireEvent.change(screen.getByLabelText('Número do Processo'), {
            target: { value: '123456/2026-1' }
        })

        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        await waitFor(() => {
            expect(mockedGetAccessToken).toHaveBeenCalledTimes(1)
            expect(globalThis.fetch).toHaveBeenCalledWith(
                expect.stringContaining('max_concurrent_pecas=2&max_concurrent_pdfs=2'),
                expect.objectContaining({
                    method: 'POST',
                    headers: expect.objectContaining({ Authorization: 'Bearer token-test', Accept: '*' })
                })
            )
        })

        await waitFor(() => {
            expect(screen.getByText('Resultado da Análise :')).toBeInTheDocument()
            expect(screen.getByText('Regra 1')).toBeInTheDocument()
            expect(screen.getByText('Atendida')).toBeInTheDocument()
            expect(screen.getByRole('button', { name: 'Imprimir' })).toBeInTheDocument()
        })

        expect(mockHandleAlert).toHaveBeenCalledWith('info', 'Processando peça 12345678')
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Análise concluída com sucesso!')
    })

    it('exibe alerta de erro quando resposta HTTP não é 200', async () => {
        const fetchMock = globalThis.fetch as jest.Mock
        fetchMock.mockResolvedValue({ status: 500, body: null })

        render(<AgenteTicSSE />)

        fireEvent.change(screen.getByLabelText('Número do Processo'), {
            target: { value: '555555/2026-0' }
        })
        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith(
                'error',
                'Erro ao processar a solicitação. Por favor, tente novamente.'
            )
        })
    })

    it('exibe alerta de erro quando metadata DONE vem com JSON inválido', async () => {
        const invalidMetadata = {
            type_msg: EChunkResponseType.METADATA,
            node_name: 'AnalisePrestacaoContasTIC',
            status_node: 'DONE',
            content: '{invalido'
        }

        const chunk = `data: ${JSON.stringify(invalidMetadata)}\n\n`
        ;(globalThis.fetch as jest.Mock).mockResolvedValue(buildStreamResponse([chunk]))

        render(<AgenteTicSSE />)

        fireEvent.change(screen.getByLabelText('Número do Processo'), {
            target: { value: '987654/2026-9' }
        })
        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        await waitFor(() => {
            expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao processar a resposta da análise.')
        })
    })

    it('abre modal de configurações para perfil dev, salva e usa novos limites na URL', async () => {
        const metadataDone = {
            type_msg: EChunkResponseType.METADATA,
            node_name: 'AnalisePrestacaoContasTIC',
            status_node: 'DONE',
            content: JSON.stringify({
                num_processo: '111111/2026-1',
                modelo: 'GPT-4o',
                analise: [{ regra: 'R', explicacao: 'E', atendida: false }]
            })
        }

        ;(globalThis.fetch as jest.Mock).mockResolvedValue(
            buildStreamResponse([`data: ${JSON.stringify(metadataDone)}\n\n`])
        )

        render(<AgenteTicSSE />)

        fireEvent.click(screen.getByTitle('Configurações'))

        fireEvent.change(screen.getByLabelText('Máximo de Peças Simultâneas'), {
            target: { value: '5' }
        })
        fireEvent.change(screen.getByLabelText('Máximo de PDFs Simultâneos'), {
            target: { value: '3' }
        })

        fireEvent.click(screen.getByRole('button', { name: 'Salvar' }))
        expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Configurações salvas com sucesso!')

        await waitFor(() => {
            expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
        })

        fireEvent.change(screen.getByLabelText('Número do Processo'), {
            target: { value: '111111/2026-1' }
        })
        fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

        await waitFor(() => {
            expect(globalThis.fetch).toHaveBeenCalledWith(
                expect.stringContaining('max_concurrent_pecas=5&max_concurrent_pdfs=3'),
                expect.any(Object)
            )
        })
    })

    it('não renderiza botão de configurações para perfil não dev', () => {
        mockProfile = { perfilDev: false }

        render(<AgenteTicSSE />)

        expect(screen.queryByTitle('Configurações')).not.toBeInTheDocument()
    })
})
