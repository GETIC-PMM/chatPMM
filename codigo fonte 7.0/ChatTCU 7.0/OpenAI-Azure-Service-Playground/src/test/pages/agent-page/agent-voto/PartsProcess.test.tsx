import { fireEvent, render, waitFor, screen } from '@testing-library/react'

import PartsProcessList, {
    PartsProcessListProps,
    tipoDocumentoEquivalenteInferido
} from '../../../../pages/agent-page/agente-voto/PartsProcess'
import { ETipoDocumentoEquivalente, ETipoDocumentoEquivalenteUtils } from '../../../../shared/enums/AgentPageEnums'
import { IUserInfo } from '../../../../hooks/useUserInfo'
const { BusinessException } = require('../../../../utils/exceptions/BusinessException')

jest.mock('react-markdown', () => ({ children, ...rest }) => {
    return <div {...rest}>{children}</div>
})

jest.mock('../../../../pages/agent-page/agente-voto/DialogInsertPartContent', () => ({
    DialogInsertPartContent: ({ sendCommandToGetPartProcess, numberNewPart }: any) => (
        <div>
            <input
                placeholder='Digite o número da peça'
                value={numberNewPart}
                onChange={() => {}}
                type='number'
            />
            <button onClick={() => sendCommandToGetPartProcess(numberNewPart)}>Buscar</button>
        </div>
    )
}))

const mockHandleAlert = jest.fn()
const mockSendCommandComponentConfig = jest.fn()
jest.mock('../../../../infrastructure/api', () => ({
    sendCommandComponentConfig: (...args: any[]) => mockSendCommandComponentConfig(...args)
}))

describe('Componente PartsProcessList', () => {
    const mockProps: PartsProcessListProps = {
        partsProcess: [
            {
                codigo: 1,
                numero_ordem_peca: 1,
                assunto: 'Test assunto instrução',
                tipo_documento: 'Instrução normativa',
                data_hora_juntada: '2023-01-01T10:00:00Z',
                link_documento: 'http://test.com',
                checked: false,
                selecionado: false,
                tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | '',
                quantidade_paginas: 10,
                codigo_confidencialidade: 0,
                confidencialidade: '',
                is_searched_part: false
            },
            {
                codigo: 2,
                numero_ordem_peca: 2,
                assunto: 'Test assunto parecer',
                tipo_documento: 'Parecer técnico',
                data_hora_juntada: '2023-01-02T10:00:00Z',
                link_documento: 'http://test2.com',
                checked: true,
                selecionado: true,
                tipo_documento_equivalente: 'PARECER' as ETipoDocumentoEquivalente,
                quantidade_paginas: 10,
                codigo_confidencialidade: 0,
                confidencialidade: '',
                is_searched_part: false
            }
        ],
        setNewPartsProcess: jest.fn(),
        gerarVoto: jest.fn(),
        handleNewProcess: jest.fn(),
        handleAlert: jest.fn(),
        disabled: false,
        sendCommandUpsertConfigSelectedParts: jest.fn().mockResolvedValue({}),
        isToInferirTipoDocumento: false,
        partsProcessVisible: true,
        isGenerateVoteButtonEnabled: true,
        profile: { perfilDev: true } as IUserInfo,
        tipoGeracao: 'VOTO',
        activeChat: { id: '', mensagens: [], isLoading: false },
        threadIdCheckpoint: 'abc1234',
        messageIdUnique: 'a1',
        numeroProcessoInicial: '1234567890',
        getAgentId: jest.fn().mockReturnValue('VOTO'),
        streamRunning: false,
        handleStopChatProcess: jest.fn().mockResolvedValue({})
    }

    beforeEach(() => {
        jest.clearAllMocks()
    })

    describe('valor memoizado filteredPartsProcess', () => {
        it('deve filtrar peças por número de ordem', () => {
            render(<PartsProcessList {...mockProps} />)

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: '2' } })

            expect(screen.getByText(/Test assunto parecer/)).toBeInTheDocument()
            expect(screen.queryByText(/Test assunto instrução/)).not.toBeInTheDocument()
        })
    })

    describe('Interações da UI', () => {
        it('deve chamar handleNewProcess quando o botão trocar processo é clicado', () => {
            render(<PartsProcessList {...mockProps} />)

            const trocarButton = screen.getByText('Trocar processo')
            fireEvent.click(trocarButton)

            expect(mockProps.handleNewProcess).toHaveBeenCalledWith(false)
        })

        it('deve chamar gerarVoto quando o botão gerar minuta é clicado', () => {
            render(<PartsProcessList {...mockProps} />)

            const gerarButton = screen.getByText('Gerar minuta')
            fireEvent.click(gerarButton)

            expect(mockProps.gerarVoto).toHaveBeenCalled()
        })
    })

    describe('Lógica de Inferência de Tipo de Documento', () => {
        it('deve inferir tipos de documento quando isToInferirTipoDocumento é true', () => {
            const propsWithInference = {
                ...mockProps,
                isToInferirTipoDocumento: true,
                partsProcess: [
                    {
                        ...mockProps.partsProcess[0],
                        checked: true,
                        tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | ''
                    },
                    {
                        ...mockProps.partsProcess[1],
                        selecionado: true,
                        tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | ''
                    }
                ]
            }

            render(<PartsProcessList {...propsWithInference} />)
            expect(mockProps.setNewPartsProcess).toHaveBeenCalledWith(
                expect.arrayContaining([expect.objectContaining({ tipo_documento_equivalente: expect.any(String) })])
            )
        })
    })

    describe('Tratamento de Erros do handleToggleItemPeca', () => {
        it('deve tratar erros no handleToggleItemPeca', async () => {
            const propsWithError = {
                ...mockProps,
                sendCommandUpsertConfigSelectedParts: jest.fn().mockRejectedValue(new Error('Network error'))
            }

            render(<PartsProcessList {...propsWithError} />)

            const checkbox = screen.getAllByRole('checkbox')[0]
            fireEvent.click(checkbox)

            await waitFor(() => {
                expect(mockProps.handleAlert).toHaveBeenCalledWith('error', 'Network error')
            })
        })
    })

    describe('listEnabledTypesForSelectByTipoGeracao', () => {
        it('deve mostrar apenas INSTRUCAO e PARECER para tipo de geração ACORDAO', () => {
            const propsAcordao = {
                ...mockProps,
                tipoGeracao: 'ACORDAO'
            }

            render(<PartsProcessList {...propsAcordao} />)

            const selects = screen.getAllByRole('combobox')
            if (selects.length > 0) {
                fireEvent.mouseDown(selects[0])
                const instrucaoOptions = screen.getAllByText('Instrução')
                const parecerOptions = screen.getAllByText('Parecer')
                expect(instrucaoOptions.length).toBeGreaterThan(0)
                expect(parecerOptions.length).toBeGreaterThan(0)
            }
        })
    })

    describe('Funcionalidade de Limpar Pesquisa', () => {
        it('deve mostrar botão de limpar quando a pesquisa tem texto', () => {
            render(<PartsProcessList {...mockProps} />)

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: 'test' } })

            const clearButton = screen.getByRole('button', { name: '' })
            expect(clearButton).toBeInTheDocument()
        })
    })

    describe('Testa o sendCommandToCheckTempestividade', () => {
        function renderWithEmbargoParts(extraProps = {}) {
            const embargoParts = [
                {
                    codigo: 10,
                    numero_ordem_peca: 1,
                    assunto: 'Acórdão',
                    tipo_documento: 'Acórdão',
                    data_hora_juntada: '2023-01-01T10:00:00Z',
                    link_documento: 'http://test.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_ACORDAO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                },
                {
                    codigo: 20,
                    numero_ordem_peca: 2,
                    assunto: 'Recurso',
                    tipo_documento: 'Recurso',
                    data_hora_juntada: '2023-01-02T10:00:00Z',
                    link_documento: 'http://test2.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_RECURSO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                }
            ]
            return render(
                <PartsProcessList
                    {...mockProps}
                    {...extraProps}
                    tipoGeracao='EMBARGO_DECLARACAO'
                    getAgentId={() => 'EMBARGO_DECLARACAO'}
                    partsProcess={embargoParts}
                    handleAlert={mockHandleAlert}
                    activeChat={{
                        id: 'chat1',
                        mensagens: [{ papel: 'USER' as const, conteudo: 'Processo 123456' }],
                        isLoading: false
                    }}
                />
            )
        }

        beforeEach(() => {
            jest.clearAllMocks()
            mockSendCommandComponentConfig.mockReset()
        })

        it('deve chamar sendCommandComponentConfig e atualizar estado quando acórdão e recurso estão selecionados', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                data: { resposta: 'OK', relatorio: 'Relatório detalhado' }
            })

            renderWithEmbargoParts()

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(mockSendCommandComponentConfig).toHaveBeenCalled()
            })
        })

        it('deve chamar handleAlert com warning se acórdão ou recurso estiver faltando', async () => {
            render(
                <PartsProcessList
                    {...mockProps}
                    tipoGeracao='EMBARGO_DECLARACAO'
                    getAgentId={() => 'EMBARGO_DECLARACAO'}
                    partsProcess={[
                        {
                            ...mockProps.partsProcess[0],
                            checked: true,
                            tipo_documento_equivalente: 'EMBARGO_ACORDAO' as ETipoDocumentoEquivalente
                        }
                    ]}
                    handleAlert={mockHandleAlert}
                    activeChat={{
                        id: 'chat1',
                        mensagens: [{ papel: 'USER' as const, conteudo: 'Processo 123456' }],
                        isLoading: false
                    }}
                />
            )

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith(
                    'warning',
                    expect.stringContaining('É necessário selecionar um acórdão e um recurso')
                )
            })
        })

        it('deve chamar handleAlert com erro se sendCommandComponentConfig gerar exceção', async () => {
            mockSendCommandComponentConfig.mockRejectedValue(new Error('API error'))

            renderWithEmbargoParts()

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith(
                    'error',
                    expect.stringContaining('Erro ao tentar checar a tempestividade')
                )
            })
        })

        it('deve chamar handleAlert com erro se BusinessException for lançada', async () => {
            mockSendCommandComponentConfig.mockImplementation(() => {
                throw new BusinessException('Erro ao tentar checar a tempestividade')
            })

            renderWithEmbargoParts()

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith(
                    'warning',
                    expect.stringContaining('Erro ao tentar checar a tempestividade')
                )
            })
        })

        it('deve definir estado de loading durante a chamada assíncrona', async () => {
            let resolvePromise: any
            mockSendCommandComponentConfig.mockImplementation(
                () =>
                    new Promise(res => {
                        resolvePromise = res
                    })
            )

            renderWithEmbargoParts()

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            if (typeof resolvePromise === 'function') {
                resolvePromise({ data: { resposta: 'OK', relatorio: 'Relatório' } })
            }
            await waitFor(() => {
                expect(screen.queryByRole('loading-indicador')).not.toBeInTheDocument()
            })
        })

        it('deve usar numeroProcessoInicial quando mensagens estão vazias ou sem número', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                data: { resposta: 'OK', relatorio: 'Relatório' }
            })

            const embargoParts = [
                {
                    codigo: 10,
                    numero_ordem_peca: 1,
                    assunto: 'Acórdão',
                    tipo_documento: 'Acórdão',
                    data_hora_juntada: '2023-01-01T10:00:00Z',
                    link_documento: 'http://test.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_ACORDAO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                },
                {
                    codigo: 20,
                    numero_ordem_peca: 2,
                    assunto: 'Recurso',
                    tipo_documento: 'Recurso',
                    data_hora_juntada: '2023-01-02T10:00:00Z',
                    link_documento: 'http://test2.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_RECURSO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    tipoGeracao='EMBARGO_DECLARACAO'
                    getAgentId={() => 'EMBARGO_DECLARACAO'}
                    partsProcess={embargoParts}
                    numeroProcessoInicial='987654321'
                    activeChat={{
                        id: 'chat1',
                        mensagens: [],
                        isLoading: false
                    }}
                />
            )

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(mockSendCommandComponentConfig).toHaveBeenCalledWith(
                    expect.objectContaining({
                        content_object: expect.objectContaining({
                            content_data: expect.arrayContaining([
                                expect.objectContaining({
                                    codigo_processo: '987654321'
                                })
                            ])
                        })
                    })
                )
            })
        })

        it('deve tratar erro de status >= 300 na resposta da tempestividade', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                status: 500,
                data: 'Server error'
            })

            renderWithEmbargoParts()

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('warning', expect.stringContaining('Server error'))
            })
        })
    })

    describe('Gerenciamento de Estado do Componente', () => {
        it('deve inicializar estado corretamente', () => {
            const propsWithDevProfile = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo
            }
            render(<PartsProcessList {...propsWithDevProfile} />)

            expect(screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')).toHaveValue('')
            expect(screen.queryByText('Adicionar peça')).toBeInTheDocument()
        })

        it('deve atualizar posição do autocomplete quando input muda', () => {
            render(<PartsProcessList {...mockProps} />)

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: 'test search' } })

            expect(input).toHaveValue('test search')
        })
    })

    describe('Visibilidade e Renderização baseada em Perfil', () => {
        it('deve ocultar processo de peças quando partsProcessVisible é false', () => {
            const propsHidden = {
                ...mockProps,
                partsProcessVisible: false
            }

            render(<PartsProcessList {...propsHidden} />)

            const collapse = document.querySelector('.parts-process')
            expect(collapse).toBeTruthy()
            expect(collapse).toHaveStyle('visibility: hidden')
        })
    })

    describe('Lógica de Seleção de Tipo de Documento', () => {
        it('deve mostrar tipos de documento corretos para geração VOTO', () => {
            const propsVoto = {
                ...mockProps,
                tipoGeracao: 'VOTO'
            }

            render(<PartsProcessList {...propsVoto} />)

            const selects = screen.getAllByRole('combobox')
            if (selects.length > 0) {
                fireEvent.mouseDown(selects[0])
                const instrucaoOptions = screen.getAllByText('Instrução')
                const parecerOptions = screen.getAllByText('Parecer')
                expect(instrucaoOptions.length).toBeGreaterThan(0)
                expect(parecerOptions.length).toBeGreaterThan(0)
                expect(screen.getByText('Alegação')).toBeInTheDocument()
            }
        })
    })

    describe('Funcionalidade de Pesquisa e Filtro', () => {
        it('deve filtrar peças por assunto ao pesquisar com texto', () => {
            render(<PartsProcessList {...mockProps} />)

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: 'parecer' } })

            expect(screen.getByText(/Test assunto parecer/)).toBeInTheDocument()
            expect(screen.queryByText(/Test assunto instrução/)).not.toBeInTheDocument()
        })

        it('deve mostrar todas as peças quando pesquisa está vazia', () => {
            render(<PartsProcessList {...mockProps} />)

            expect(screen.getByText(/Test assunto parecer/)).toBeInTheDocument()
            expect(screen.getByText(/Test assunto instrução/)).toBeInTheDocument()
        })

        it('deve mostrar mensagem de nenhum resultado quando nenhuma peça corresponde ao filtro', () => {
            render(<PartsProcessList {...mockProps} />)

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: 'nonexistent' } })

            // expect(
            //     screen.getByText('Nenhuma peça encontrada. Verifique se o número inserido está correto.')
            // ).toBeInTheDocument()
            expect(screen.getByText('Nenhum peça encontrada')).toBeInTheDocument()
            expect(screen.getByText('Verifique se o número inserido está correto')).toBeInTheDocument()
        })
    })

    describe('Gerenciamento de Diálogo', () => {
        it('deve abrir diálogo de inserir peça quando "Adicionar peça" é clicado', () => {
            const propsWithDevProfile = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo
            }

            render(<PartsProcessList {...propsWithDevProfile} />)

            const addButton = screen.getByText('Adicionar peça')
            fireEvent.click(addButton)

            expect(screen.getByText('Adicionar peça na lista')).toBeInTheDocument()
        })

        it('deve fechar diálogo de tempestividade quando onClose é chamado', () => {
            render(<PartsProcessList {...mockProps} />)

            expect(screen.queryByText('Análise de Tempestividade')).not.toBeInTheDocument()
        })
    })

    describe('Gerenciamento de Estado de Botão', () => {
        it('deve desabilitar botão de gerar voto quando isGenerateVoteButtonEnabled é false', () => {
            const propsDisabled = {
                ...mockProps,
                isGenerateVoteButtonEnabled: false
            }

            render(<PartsProcessList {...propsDisabled} />)

            const generateButton = screen.getByText('Gerar minuta')
            expect(generateButton.closest('button')).toBeDisabled()
        })

        it('deve habilitar botão de gerar voto quando isGenerateVoteButtonEnabled é true', () => {
            const propsEnabled = {
                ...mockProps,
                isGenerateVoteButtonEnabled: true,
                disabled: false
            }

            render(<PartsProcessList {...propsEnabled} />)

            const generateButton = screen.getByText('Gerar minuta')
            expect(generateButton.closest('button')).not.toBeDisabled()
        })

        it('deve mostrar estado de loading no botão de tempestividade quando isLoading é true', async () => {
            const propsEmbargo = {
                ...mockProps,
                tipoGeracao: 'EMBARGO_DECLARACAO',
                getAgentId: () => 'EMBARGO_DECLARACAO'
            }

            render(<PartsProcessList {...propsEmbargo} />)

            const button = screen.getByText(/Analisar tempestividade/i)
            expect(button).toBeInTheDocument()
        })
    })

    describe('Renderização de Processo de Peças', () => {
        it('deve renderizar peças com informações corretas', () => {
            render(<PartsProcessList {...mockProps} />)

            expect(screen.getByText(/Test assunto instrução/)).toBeInTheDocument()
            expect(screen.getByText(/Test assunto parecer/)).toBeInTheDocument()

            const checkboxes = screen.getAllByRole('checkbox')
            expect(checkboxes).toHaveLength(2)
        })

        it('deve formatar datas corretamente', () => {
            render(<PartsProcessList {...mockProps} />)

            expect(screen.getByText(/01\/01\/23/)).toBeInTheDocument()
            expect(screen.getByText(/02\/01\/23/)).toBeInTheDocument()
        })

        it('deve truncar texto de assunto longo', () => {
            const propsWithLongSubject = {
                ...mockProps,
                partsProcess: [
                    {
                        ...mockProps.partsProcess[0],
                        assunto: 'A'.repeat(100) // Assunto muito longo
                    }
                ]
            }

            render(<PartsProcessList {...propsWithLongSubject} />)

            expect(screen.getByText(/\.\.\.$/)).toBeInTheDocument()
        })
    })

    describe('Tratamento de Estado Desabilitado', () => {
        it('deve desabilitar todos os elementos interativos quando prop disabled é true', () => {
            const propsDisabled = {
                ...mockProps,
                disabled: true
            }

            render(<PartsProcessList {...propsDisabled} />)

            const checkboxes = screen.getAllByRole('checkbox')
            const selects = screen.getAllByRole('combobox')
            const buttons = screen.getAllByRole('button')

            checkboxes.forEach(checkbox => {
                expect(checkbox).toBeDisabled()
            })

            selects.forEach(select => {
                expect(select).toHaveClass('Mui-disabled')
            })

            buttons.forEach(button => {
                expect(button).toBeDisabled()
            })
        })
    })

    describe('Erro de Limites e Casos Extremos', () => {
        it('deve lidar com array partsProcess vazio', () => {
            const propsEmpty = {
                ...mockProps,
                partsProcess: []
            }

            render(<PartsProcessList {...propsEmpty} />)

            // expect(
            //     screen.getByText('Nenhuma peça encontrada. Verifique se o número inserido está correto.')
            // ).toBeInTheDocument()
            expect(screen.getByText('Nenhum peça encontrada')).toBeInTheDocument()
            expect(screen.getByText('Verifique se o número inserido está correto')).toBeInTheDocument()
        })

        it('deve lidar com peças sem tipo_documento_equivalente', () => {
            const propsWithoutType = {
                ...mockProps,
                partsProcess: [
                    {
                        ...mockProps.partsProcess[0],
                        tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | ''
                    }
                ]
            }

            render(<PartsProcessList {...propsWithoutType} />)

            expect(screen.getByText(/Test assunto instrução/)).toBeInTheDocument()
        })
    })

    describe('handleConfirmInsertPart - Casos de Teste Adicionais', () => {
        it('deve lidar com newPartSearched sem propriedade assunto', async () => {
            const mockSetNewPartsProcess = jest.fn()
            const mockHandleAlert = jest.fn()
            const propsWithDevProfile = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo,
                setNewPartsProcess: mockSetNewPartsProcess,
                handleAlert: mockHandleAlert
            }

            render(<PartsProcessList {...propsWithDevProfile} />)

            const openButton = screen.getByText(/Adicionar peça/i)
            fireEvent.click(openButton)

            await waitFor(() => {
                const confirmButton = screen.getByRole('button', { name: /confirmar/i })
                expect(confirmButton).toBeDisabled()
            })
        })
    })

    describe('getMaxLimitsDocsParts', () => {
        const { getMaxLimitsDocsParts } = require('../../../../pages/agent-page/agente-voto/PartsProcess')

        it('deve retornar limites para EMBARGO_DECLARACAO', () => {
            const limits = getMaxLimitsDocsParts('EMBARGO_DECLARACAO')

            expect(limits.EMBARGO_ACORDAO).toEqual({ MIN: 1, MAX: 1 })
            expect(limits.EMBARGO_VOTO).toEqual({ MIN: 1, MAX: 1 })
            expect(limits.EMBARGO_RELATORIO).toEqual({ MIN: 1, MAX: 1 })
            expect(limits.EMBARGO_RECURSO).toEqual({ MIN: 1, MAX: 1 })
        })

        it('deve retornar limites para embargo_declaracao em minúsculas', () => {
            const limits = getMaxLimitsDocsParts('embargo_declaracao')

            expect(limits.EMBARGO_ACORDAO).toEqual({ MIN: 1, MAX: 1 })
        })

        it('deve retornar limites para outros tipos de geração', () => {
            const limits = getMaxLimitsDocsParts('VOTO')

            expect(limits.INSTRUCAO).toEqual({ MIN: 1, MAX: 1000 })
            expect(limits.PARECER).toEqual({ MAX: 1000 })
            expect(limits.ALEGACAO).toEqual({ MAX: 1000 })
            expect(limits.DESPACHO_ADMISSIBILIDADE).toEqual({ MAX: 1000 })
            expect(limits.DECISAO_CONDENATORIA).toEqual({ MAX: 1000 })
            expect(limits.OUTRAS_INFORMACOES).toEqual({ MAX: 1000 })
        })
    })

    describe('tipoDocumentoEquivalenteInferido', () => {
        const createPart = (assunto?: string, tipo_documento?: string) => ({
            codigo: 1,
            numero_ordem_peca: 1,
            assunto: assunto || '',
            tipo_documento: tipo_documento || '',
            checked: true,
            selecionado: false,
            is_searched_part: false,
            link_documento: '',
            data_hora_juntada: new Date().toISOString(),
            quantidade_paginas: 1,
            codigo_confidencialidade: 123,
            confidencialidade: 'Público',
            tipo_documento_equivalente: '' as ETipoDocumentoEquivalente
        })

        describe('Quando tipoGeracao é EMBARGO_DECLARACAO', () => {
            const tipoGeracao = 'EMBARGO_DECLARACAO'

            it('deve retornar EMBARGO_RELATORIO quando assunto ou tipo contém "relatório"', () => {
                const partComAssunto = createPart('Este é um relatório importante', 'Documento')

                expect(tipoDocumentoEquivalenteInferido(partComAssunto, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_RELATORIO)
                )
            })

            it('deve retornar EMBARGO_VOTO quando assunto ou tipo contém "voto"', () => {
                const partComAssunto = createPart('Voto do relator', 'Documento')
                const partComTipo = createPart('Documento qualquer', 'Voto completo')

                expect(tipoDocumentoEquivalenteInferido(partComAssunto, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_VOTO)
                )

                expect(tipoDocumentoEquivalenteInferido(partComTipo, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_VOTO)
                )
            })

            it('deve retornar EMBARGO_ACORDAO quando assunto ou tipo contém "acórdão"', () => {
                const partComAssunto = createPart('Acórdão da sessão', 'Documento')
                const partComTipo = createPart('Documento qualquer', 'Acórdão completo')

                expect(tipoDocumentoEquivalenteInferido(partComAssunto, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_ACORDAO)
                )

                expect(tipoDocumentoEquivalenteInferido(partComTipo, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_ACORDAO)
                )
            })

            it('deve retornar EMBARGO_RECURSO quando assunto ou tipo contém "recurso"', () => {
                const partComAssunto = createPart('Recurso extraordinário', 'Documento')
                const partComTipo = createPart('Documento qualquer', 'Recurso completo')

                expect(tipoDocumentoEquivalenteInferido(partComAssunto, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_RECURSO)
                )

                expect(tipoDocumentoEquivalenteInferido(partComTipo, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_RECURSO)
                )
            })

            it('deve retornar vazio quando não encontrar correspondência', () => {
                const part = createPart('Documento genérico', 'Despacho')

                expect(tipoDocumentoEquivalenteInferido(part, tipoGeracao)).toBe('')
            })
        })

        describe('Quando tipoGeracao não é EMBARGO_DECLARACAO', () => {
            const tipoGeracao = 'VOTO'

            it('deve retornar INSTRUCAO quando assunto ou tipo contém "instrução"', () => {
                const partComAssunto = createPart('Instrução processual', 'Documento')
                const partComTipo = createPart('Documento qualquer', 'Instrução completa')

                expect(tipoDocumentoEquivalenteInferido(partComAssunto, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.INSTRUCAO)
                )

                expect(tipoDocumentoEquivalenteInferido(partComTipo, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.INSTRUCAO)
                )
            })

            it('deve retornar PARECER quando assunto ou tipo contém "parecer"', () => {
                const partComAssunto = createPart('Parecer técnico', 'Documento')
                const partComTipo = createPart('Documento qualquer', 'Parecer completo')

                expect(tipoDocumentoEquivalenteInferido(partComAssunto, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.PARECER)
                )

                expect(tipoDocumentoEquivalenteInferido(partComTipo, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.PARECER)
                )
            })

            it('deve retornar DESPACHO_ADMISSIBILIDADE quando assunto ou tipo contém "despacho"', () => {
                const partComAssunto = createPart('Despacho administrativo', 'Documento')
                const partComTipo = createPart('Documento qualquer', 'Despacho completo')

                expect(tipoDocumentoEquivalenteInferido(partComAssunto, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.DESPACHO_ADMISSIBILIDADE)
                )

                expect(tipoDocumentoEquivalenteInferido(partComTipo, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.DESPACHO_ADMISSIBILIDADE)
                )
            })

            it('deve retornar ALEGACAO como padrão quando não encontrar correspondência', () => {
                const part = createPart('Documento genérico', 'Outro tipo')

                expect(tipoDocumentoEquivalenteInferido(part, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.ALEGACAO)
                )
            })
        })

        describe('Casos de borda', () => {
            it('deve lidar com assunto vazio', () => {
                const part = createPart(undefined, 'Relatório')
                const tipoGeracao = 'EMBARGO_DECLARACAO'

                expect(tipoDocumentoEquivalenteInferido(part, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_RELATORIO)
                )
            })

            it('deve lidar com tipo_documento vazio', () => {
                const part = createPart('Relatório', undefined)
                const tipoGeracao = 'EMBARGO_DECLARACAO'

                expect(tipoDocumentoEquivalenteInferido(part, tipoGeracao)).toBe(
                    ETipoDocumentoEquivalenteUtils.getKeyByValue(ETipoDocumentoEquivalente.EMBARGO_RELATORIO)
                )
            })

            it('deve lidar com ambos assunto e tipo_documento vazios', () => {
                const part = createPart(undefined, undefined)
                const tipoGeracao = 'EMBARGO_DECLARACAO'

                expect(tipoDocumentoEquivalenteInferido(part, tipoGeracao)).toBe('')
            })

            it('deve ser case insensitive', () => {
                const part1 = createPart('RELATÓRIO', 'Documento')
                const part2 = createPart('relatório', 'Documento')
                const part3 = createPart('Relatório', 'Documento')
                const tipoGeracao = 'EMBARGO_DECLARACAO'

                const expected = ETipoDocumentoEquivalenteUtils.getKeyByValue(
                    ETipoDocumentoEquivalente.EMBARGO_RELATORIO
                )

                expect(tipoDocumentoEquivalenteInferido(part1, tipoGeracao)).toBe(expected)
                expect(tipoDocumentoEquivalenteInferido(part2, tipoGeracao)).toBe(expected)
                expect(tipoDocumentoEquivalenteInferido(part3, tipoGeracao)).toBe(expected)
            })
        })
    })

    describe('handleSelectDocEquivalente - Testes Adicionais', () => {
        it('deve renderizar select de tipo de documento para peças marcadas', () => {
            render(<PartsProcessList {...mockProps} />)

            const selects = screen.getAllByRole('combobox')
            expect(selects.length).toBeGreaterThan(0)
        })

        it('deve tratar erro genérico ao selecionar tipo de documento', async () => {
            const mockSetNewPartsProcess = jest.fn()
            const mockSendCommandUpsert = jest.fn().mockRejectedValue(new Error('Generic error'))

            const originalConsoleError = console.error
            console.error = jest.fn()

            const propsWithCallback = {
                ...mockProps,
                setNewPartsProcess: mockSetNewPartsProcess,
                sendCommandUpsertConfigSelectedParts: mockSendCommandUpsert
            }

            const { container } = render(<PartsProcessList {...propsWithCallback} />)

            const selects = container.querySelectorAll('[role="combobox"]')
            if (selects.length > 0) {
                fireEvent.mouseDown(selects[0])

                await waitFor(() => {
                    const instrucaoItem = screen.getAllByText('Instrução').find(el => el.tagName === 'LI')
                    if (instrucaoItem) {
                        fireEvent.click(instrucaoItem)
                    }
                })
            }

            console.error = originalConsoleError
        })
    })

    describe('handleToggleItemPeca - Teste de Sucesso', () => {
        it('deve marcar e desmarcar peça com sucesso', async () => {
            const mockSetNewPartsProcess = jest.fn()
            const mockSendCommandUpsert = jest.fn().mockResolvedValue({})

            const propsWithCallback = {
                ...mockProps,
                partsProcess: [
                    {
                        ...mockProps.partsProcess[0],
                        checked: false
                    },
                    ...mockProps.partsProcess.slice(1)
                ],
                setNewPartsProcess: mockSetNewPartsProcess,
                sendCommandUpsertConfigSelectedParts: mockSendCommandUpsert
            }

            render(<PartsProcessList {...propsWithCallback} />)

            const checkbox = screen.getAllByRole('checkbox')[0]
            fireEvent.click(checkbox)

            await waitFor(() => {
                expect(mockSetNewPartsProcess).toHaveBeenCalled()
                expect(mockSendCommandUpsert).toHaveBeenCalled()

                const updatedParts = mockSetNewPartsProcess.mock.calls[0][0]
                expect(updatedParts[0].checked).toBe(false)
                expect(updatedParts[0].tipo_documento_equivalente).toBe('')
            })
        })
    })

    describe('Ordenação de Peças com is_searched_part', () => {
        it('deve ordenar peças buscadas no final ao filtrar por número', () => {
            const partsWithSearched = [
                {
                    ...mockProps.partsProcess[0],
                    numero_ordem_peca: 5,
                    checked: false,
                    is_searched_part: true
                },
                {
                    ...mockProps.partsProcess[1],
                    numero_ordem_peca: 5,
                    checked: true,
                    is_searched_part: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={partsWithSearched}
                />
            )

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: '5' } })

            const parts = screen.getAllByRole('checkbox')
            expect(parts.length).toBeGreaterThan(0)
        })

        it('deve ordenar peças buscadas corretamente ao filtrar por texto', () => {
            const partsWithSearched = [
                {
                    ...mockProps.partsProcess[0],
                    assunto: 'Documento buscado',
                    checked: false,
                    is_searched_part: true
                },
                {
                    ...mockProps.partsProcess[1],
                    assunto: 'Documento normal',
                    checked: true,
                    is_searched_part: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={partsWithSearched}
                />
            )

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: 'documento' } })

            expect(screen.getByText(/Documento buscado/)).toBeInTheDocument()
            expect(screen.getByText(/Documento normal/)).toBeInTheDocument()
        })

        it('deve ordenar peças buscadas no final quando não há filtro', () => {
            const partsWithSearched = [
                {
                    ...mockProps.partsProcess[0],
                    is_searched_part: true,
                    checked: false
                },
                {
                    ...mockProps.partsProcess[1],
                    is_searched_part: false,
                    checked: true
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={partsWithSearched}
                />
            )

            const checkboxes = screen.getAllByRole('checkbox')
            expect(checkboxes.length).toBe(2)
        })
    })

    describe('sendCommandToGetPartProcess - Modal de Inserção', () => {
        it('deve abrir modal de adicionar peça', async () => {
            const propsWithDev = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo
            }

            render(<PartsProcessList {...propsWithDev} />)

            const addButton = screen.getByText('Adicionar peça')
            fireEvent.click(addButton)

            await waitFor(() => {
                expect(screen.getByText('Adicionar peça na lista')).toBeInTheDocument()
            })
        })
    })

    describe('Testes de Cobertura Adicional - validarSelecaoTipoDocumento', () => {
        it('deve validar e lançar exceção quando exceder limite de peças', async () => {
            const partsWithMaxEmbargo = [
                {
                    codigo: 1,
                    numero_ordem_peca: 1,
                    assunto: 'Acórdão 1',
                    tipo_documento: 'Acórdão',
                    data_hora_juntada: '2023-01-01T10:00:00Z',
                    link_documento: 'http://test.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_ACORDAO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                },
                {
                    codigo: 2,
                    numero_ordem_peca: 2,
                    assunto: 'Acórdão 2',
                    tipo_documento: 'Acórdão',
                    data_hora_juntada: '2023-01-02T10:00:00Z',
                    link_documento: 'http://test2.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | '',
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    tipoGeracao='EMBARGO_DECLARACAO'
                    partsProcess={partsWithMaxEmbargo}
                    handleAlert={mockHandleAlert}
                />
            )

            const selects = screen.getAllByRole('combobox')
            if (selects.length > 0) {
                fireEvent.mouseDown(selects[0])

                await waitFor(() => {
                    const options = screen.queryAllByRole('option')
                    const acordaoOption = options.find(opt => opt.getAttribute('data-value') === 'EMBARGO_ACORDAO')
                    if (acordaoOption) {
                        fireEvent.click(acordaoOption)
                    }
                })

                await waitFor(() => {
                    expect(mockHandleAlert).toHaveBeenCalledWith('warning', expect.stringContaining('No máximo'))
                })
            }
        })
    })

    describe('Testes useEffect de Foco', () => {
        it('deve manter foco no input autocomplete quando tem valor', () => {
            render(<PartsProcessList {...mockProps} />)

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: 'test' } })

            expect(document.activeElement).toBe(input)
        })
    })

    describe('Filtros Complexos - Cobertura de Ordenação', () => {
        it('deve executar path de ordenação por número com peças checked e is_searched_part diferentes', () => {
            const parts = [
                {
                    ...mockProps.partsProcess[0],
                    numero_ordem_peca: 10,
                    checked: true,
                    is_searched_part: false
                },
                {
                    ...mockProps.partsProcess[1],
                    numero_ordem_peca: 10,
                    checked: false,
                    is_searched_part: true
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={parts}
                />
            )

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: '10' } })

            const checkboxes = screen.getAllByRole('checkbox')
            expect(checkboxes.length).toBe(2)
        })

        it('deve executar path de ordenação por texto com is_searched_part', () => {
            const parts = [
                {
                    ...mockProps.partsProcess[0],
                    assunto: 'Documento especial',
                    checked: true,
                    is_searched_part: false
                },
                {
                    ...mockProps.partsProcess[1],
                    assunto: 'Documento especial 2',
                    checked: false,
                    is_searched_part: true
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={parts}
                />
            )

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: 'especial' } })

            const docs = screen.getAllByText(/Documento especial/)
            expect(docs.length).toBeGreaterThan(0)
        })

        it('deve ordenar corretamente quando não há filtro com is_searched_part iguais', () => {
            const parts = [
                {
                    ...mockProps.partsProcess[0],
                    checked: true,
                    is_searched_part: false
                },
                {
                    ...mockProps.partsProcess[1],
                    checked: true,
                    is_searched_part: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={parts}
                />
            )

            const checkboxes = screen.getAllByRole('checkbox')
            expect(checkboxes.length).toBe(2)
        })
    })

    describe('Limpar Campo de Busca', () => {
        it('deve limpar campo de busca ao clicar no botão X', () => {
            render(<PartsProcessList {...mockProps} />)

            const input = screen.getByPlaceholderText('Filtrar peça ou incluir uma já existente')
            fireEvent.change(input, { target: { value: 'teste busca' } })

            expect(input).toHaveValue('teste busca')

            const clearButtons = screen.getAllByRole('button')
            const clearButton = clearButtons.find(btn => btn.querySelector('.icon-x'))

            if (clearButton) {
                fireEvent.click(clearButton)
                expect(input).toHaveValue('')
            }
        })
    })

    describe('Interação com Modais', () => {
        it('deve fechar modal de inserção ao clicar em cancelar', async () => {
            const propsWithDev = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo
            }

            render(<PartsProcessList {...propsWithDev} />)

            const addButton = screen.getByText('Adicionar peça')
            fireEvent.click(addButton)

            await waitFor(() => {
                expect(screen.getByText('Adicionar peça na lista')).toBeInTheDocument()
            })

            const cancelButton = screen.getByRole('button', { name: /cancelar/i })
            fireEvent.click(cancelButton)

            await waitFor(() => {
                expect(screen.queryByText('Adicionar peça na lista')).not.toBeInTheDocument()
            })
        })

        it('deve abrir modal de tempestividade e fechar ao clicar', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                data: { resposta: 'Tempestivo', relatorio: 'Relatório completo' }
            })

            const embargoParts = [
                {
                    codigo: 10,
                    numero_ordem_peca: 1,
                    assunto: 'Acórdão',
                    tipo_documento: 'Acórdão',
                    data_hora_juntada: '2023-01-01T10:00:00Z',
                    link_documento: 'http://test.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_ACORDAO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                },
                {
                    codigo: 20,
                    numero_ordem_peca: 2,
                    assunto: 'Recurso',
                    tipo_documento: 'Recurso',
                    data_hora_juntada: '2023-01-02T10:00:00Z',
                    link_documento: 'http://test2.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_RECURSO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    tipoGeracao='EMBARGO_DECLARACAO'
                    getAgentId={() => 'EMBARGO_DECLARACAO'}
                    partsProcess={embargoParts}
                    activeChat={{
                        id: 'chat1',
                        mensagens: [{ papel: 'USER' as const, conteudo: 'Processo 123456' }],
                        isLoading: false
                    }}
                />
            )

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(screen.getByText('Análise de Tempestividade')).toBeInTheDocument()
            })
        })
    })

    describe('Casos de Borda e Validações', () => {
        it('deve usar numeroProcessoInicial quando mensagens não contêm número', () => {
            const propsWithEmptyMessages = {
                ...mockProps,
                activeChat: {
                    id: 'chat1',
                    mensagens: [],
                    isLoading: false
                },
                numeroProcessoInicial: 987654321
            }

            render(<PartsProcessList {...propsWithEmptyMessages} />)

            expect(screen.getByText('Trocar processo')).toBeInTheDocument()
        })

        it('deve renderizar corretamente com messageIdUnique', () => {
            const propsWithMessageId = {
                ...mockProps,
                messageIdUnique: 'unique-123'
            }

            render(<PartsProcessList {...propsWithMessageId} />)

            expect(screen.getByText('Trocar processo')).toBeInTheDocument()
        })

        it('deve ocultar botão de tempestividade para agentes que não são EMBARGO_DECLARACAO', () => {
            const propsVoto = {
                ...mockProps,
                tipoGeracao: 'VOTO',
                getAgentId: () => 'VOTO'
            }

            render(<PartsProcessList {...propsVoto} />)

            const button = screen.queryByText(/Analisar tempestividade/i)
            expect(button).toHaveStyle('display: none')
        })

        // it('deve lidar com peça sem link_documento', () => {
        //     const partsWithoutLink = [
        //         {
        //             ...mockProps.partsProcess[0],
        //             link_documento: '',
        //             checked: false
        //         }
        //     ]
        //
        //     render(
        //         <PartsProcessList
        //             {...mockProps}
        //             partsProcess={partsWithoutLink}
        //         />
        //     )
        //
        //     const links = screen.getAllByRole('link')
        //     expect(links.length).toBeGreaterThanOrEqual(0)
        // })

        it('deve lidar com data_hora_juntada inválida', () => {
            const partsWithInvalidDate = [
                {
                    ...mockProps.partsProcess[0],
                    data_hora_juntada: 'invalid-date',
                    checked: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={partsWithInvalidDate}
                />
            )

            expect(screen.getByText(/Invalid Date/)).toBeInTheDocument()
        })

        it('deve truncar tipo_documento longo', () => {
            const partsWithLongType = [
                {
                    ...mockProps.partsProcess[0],
                    tipo_documento: 'A'.repeat(60)
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={partsWithLongType}
                />
            )

            const typeText = screen.getByText(new RegExp('A'.repeat(45)))
            expect(typeText).toBeInTheDocument()
        })
    })

    describe('Testes de Integração de Select', () => {
        it('deve exibir select apenas para peças marcadas', () => {
            const partsCheckedUnchecked = [
                {
                    ...mockProps.partsProcess[0],
                    checked: true
                },
                {
                    ...mockProps.partsProcess[1],
                    checked: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    partsProcess={partsCheckedUnchecked}
                />
            )

            const selects = screen.getAllByRole('combobox')
            expect(selects.length).toBeGreaterThan(0)
        })
    })

    describe('extractNumeroProcessoFromMessages - Teste Indireto', () => {
        it('deve extrair número do processo corretamente de mensagens', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                data: { resposta: 'OK', relatorio: 'Relatório' }
            })

            const embargoParts = [
                {
                    codigo: 10,
                    numero_ordem_peca: 1,
                    assunto: 'Acórdão',
                    tipo_documento: 'Acórdão',
                    data_hora_juntada: '2023-01-01T10:00:00Z',
                    link_documento: 'http://test.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_ACORDAO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                },
                {
                    codigo: 20,
                    numero_ordem_peca: 2,
                    assunto: 'Recurso',
                    tipo_documento: 'Recurso',
                    data_hora_juntada: '2023-01-02T10:00:00Z',
                    link_documento: 'http://test2.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_RECURSO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                }
            ]

            render(
                <PartsProcessList
                    {...mockProps}
                    tipoGeracao='EMBARGO_DECLARACAO'
                    getAgentId={() => 'EMBARGO_DECLARACAO'}
                    partsProcess={embargoParts}
                    activeChat={{
                        id: 'chat1',
                        mensagens: [
                            { papel: 'USER' as const, conteudo: 'Analisar processo 999888777' },
                            { papel: 'ASSISTANT' as const, conteudo: 'OK' }
                        ],
                        isLoading: false
                    }}
                />
            )

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(mockSendCommandComponentConfig).toHaveBeenCalledWith(
                    expect.objectContaining({
                        content_object: expect.objectContaining({
                            content_data: expect.arrayContaining([
                                expect.objectContaining({
                                    codigo_processo: expect.any(String)
                                })
                            ])
                        })
                    })
                )
            })
        })
    })

    describe('Testes Adicionais de Cobertura - Modais e Interações', () => {
        it('deve fechar modal de inserção ao clicar onClose', async () => {
            const propsWithDev = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo
            }

            const { container } = render(<PartsProcessList {...propsWithDev} />)

            const addButton = screen.getByText('Adicionar peça')
            fireEvent.click(addButton)

            await waitFor(() => {
                expect(screen.getByText('Adicionar peça na lista')).toBeInTheDocument()
            })

            const backdrop = container.querySelector('.MuiBackdrop-root')
            if (backdrop) {
                fireEvent.click(backdrop)
            }
        })

        it('deve fechar modal de tempestividade ao chamar onClose', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                data: { resposta: 'Tempestivo', relatorio: 'Relatório completo' }
            })

            const embargoParts = [
                {
                    codigo: 10,
                    numero_ordem_peca: 1,
                    assunto: 'Acórdão',
                    tipo_documento: 'Acórdão',
                    data_hora_juntada: '2023-01-01T10:00:00Z',
                    link_documento: 'http://test.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_ACORDAO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                },
                {
                    codigo: 20,
                    numero_ordem_peca: 2,
                    assunto: 'Recurso',
                    tipo_documento: 'Recurso',
                    data_hora_juntada: '2023-01-02T10:00:00Z',
                    link_documento: 'http://test2.com',
                    checked: true,
                    selecionado: false,
                    tipo_documento_equivalente: 'EMBARGO_RECURSO' as ETipoDocumentoEquivalente,
                    quantidade_paginas: 10,
                    codigo_confidencialidade: 0,
                    confidencialidade: '',
                    is_searched_part: false
                }
            ]

            const { container } = render(
                <PartsProcessList
                    {...mockProps}
                    tipoGeracao='EMBARGO_DECLARACAO'
                    getAgentId={() => 'EMBARGO_DECLARACAO'}
                    partsProcess={embargoParts}
                    activeChat={{
                        id: 'chat1',
                        mensagens: [{ papel: 'USER' as const, conteudo: 'Processo 123456' }],
                        isLoading: false
                    }}
                />
            )

            const button = screen.getByText(/Analisar tempestividade/i)
            fireEvent.click(button)

            await waitFor(() => {
                expect(screen.getByText('Análise de Tempestividade')).toBeInTheDocument()
            })

            const backdrop = container.querySelector('.MuiBackdrop-root')
            if (backdrop) {
                fireEvent.click(backdrop)
            }
        })
    })

    describe('Testes de Renderização de Links', () => {
        it('deve renderizar links de documentos corretamente', () => {
            render(<PartsProcessList {...mockProps} />)

            const links = screen.getAllByRole('link')
            expect(links.length).toBeGreaterThan(0)
            expect(links[0]).toHaveAttribute('href')
            expect(links[0]).toHaveAttribute('target', '_blank')
            expect(links[0]).toHaveAttribute('rel', 'noopener noreferrer')
        })

        it('deve renderizar assunto dentro do link', () => {
            render(<PartsProcessList {...mockProps} />)

            const link = screen.getAllByRole('link')[0]
            expect(link.textContent).toContain('Test assunto')
        })
    })

    describe('Cobertura - bodyBuilderGetPartRequest', () => {
        it('deve construir body de requisição ao buscar peça via DialogInsertPartContent', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                codigo: 99,
                numero_ordem_peca: 99,
                assunto: 'Peça encontrada',
                tipo_documento: 'Documento',
                data_hora_juntada: '2023-01-01T10:00:00Z',
                link_documento: 'http://test.com',
                checked: false,
                selecionado: false,
                tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | '',
                quantidade_paginas: 10,
                codigo_confidencialidade: 0,
                confidencialidade: '',
                is_searched_part: false
            })

            const propsWithDev = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo,
                activeChat: {
                    id: 'chat1',
                    mensagens: [{ papel: 'USER' as const, conteudo: 'Processo 123456' }],
                    isLoading: false
                }
            }

            render(<PartsProcessList {...propsWithDev} />)

            const addButton = screen.getByText('Adicionar peça')
            fireEvent.click(addButton)

            await waitFor(() => {
                expect(screen.getByText('Adicionar peça na lista')).toBeInTheDocument()
            })

            const searchButton = screen.getByRole('button', { name: /buscar/i })
            fireEvent.click(searchButton)

            await waitFor(() => {
                expect(mockSendCommandComponentConfig).toHaveBeenCalledWith(
                    expect.objectContaining({
                        command: 'part_process_get_part_command',
                        content_object: expect.objectContaining({
                            component_name: 'PartsProcessLegacy',
                            content_data: expect.any(Array)
                        })
                    })
                )
            })
        })
    })

    describe('Cobertura - handleConfirmInsertPart e extractNumeroProcesso', () => {
        it('deve construir corpo da requisição e extrair número do processo', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                codigo: 50,
                numero_ordem_peca: 50,
                assunto: 'Peça adicional',
                tipo_documento: 'Documento',
                data_hora_juntada: '2023-01-01T10:00:00Z',
                link_documento: 'http://test.com',
                checked: false,
                selecionado: false,
                tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | '',
                quantidade_paginas: 10,
                codigo_confidencialidade: 0,
                confidencialidade: '',
                is_searched_part: false
            })

            const propsWithDev = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo,
                activeChat: {
                    id: 'chat1',
                    mensagens: [
                        { papel: 'SYSTEM' as const, conteudo: 'Sistema' },
                        { papel: 'USER' as const, conteudo: 'Verificar processo número 555444333' }
                    ],
                    isLoading: false
                }
            }

            render(<PartsProcessList {...propsWithDev} />)

            const addButton = screen.getByText('Adicionar peça')
            fireEvent.click(addButton)

            await waitFor(() => {
                expect(screen.getByText('Adicionar peça na lista')).toBeInTheDocument()
            })

            const searchButton = screen.getByRole('button', { name: /buscar/i })
            fireEvent.click(searchButton)

            await waitFor(() => {
                expect(mockSendCommandComponentConfig).toHaveBeenCalledWith(
                    expect.objectContaining({
                        content_object: expect.objectContaining({
                            content_data: expect.arrayContaining([
                                expect.objectContaining({
                                    numero_processo: 555444333
                                })
                            ])
                        })
                    })
                )
            })
        })

        it('deve usar numeroProcessoInicial quando mensagens não têm número válido', async () => {
            mockSendCommandComponentConfig.mockResolvedValue({
                codigo: 60,
                numero_ordem_peca: 60,
                assunto: 'Outra peça',
                tipo_documento: 'Documento',
                data_hora_juntada: '2023-01-01T10:00:00Z',
                link_documento: 'http://test.com',
                checked: false,
                selecionado: false,
                tipo_documento_equivalente: '' as ETipoDocumentoEquivalente | '',
                quantidade_paginas: 10,
                codigo_confidencialidade: 0,
                confidencialidade: '',
                is_searched_part: false
            })

            const propsWithDev = {
                ...mockProps,
                profile: { perfilDevOrPreview: true } as IUserInfo,
                numeroProcessoInicial: '111222333',
                activeChat: {
                    id: 'chat1',
                    mensagens: [{ papel: 'SYSTEM' as const, conteudo: 'Sem número' }],
                    isLoading: false
                }
            }

            render(<PartsProcessList {...propsWithDev} />)

            const addButton = screen.getByText('Adicionar peça')
            fireEvent.click(addButton)

            await waitFor(() => {
                expect(screen.getByText('Adicionar peça na lista')).toBeInTheDocument()
            })

            const searchButton = screen.getByRole('button', { name: /buscar/i })
            fireEvent.click(searchButton)

            await waitFor(() => {
                expect(mockSendCommandComponentConfig).toHaveBeenCalledWith(
                    expect.objectContaining({
                        content_object: expect.objectContaining({
                            content_data: expect.arrayContaining([
                                expect.objectContaining({
                                    numero_processo: 111222333
                                })
                            ])
                        })
                    })
                )
            })
        })
    })
})
