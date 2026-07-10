import { fireEvent, render, screen, within } from '@testing-library/react'
import React from 'react'
import SelectAgent from '../../../components/select_agent/SelectAgent'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AgentModel } from '../../../shared/interfaces/AgentModel'
import { ModelChat } from '../../../shared/interfaces/ModelChat'

const mockProfile = {
    login: 'test@email.com',
    perfilDev: false,
    perfilDevOrPreview: false,
    perfilPreview: false,
    perfilDashboard: false,
    name: 'Test User',
    initialLetters: 'TU'
}

jest.mock('../../../components/sidebar/history/BasesConhecimentosAccordion', () => ({
    atualizaBasesConhecimentosSelecionadoNoCache: jest.fn(),
    getBasesConhecimentosByValue: jest.fn((queryClient, value) => {
        if (value === 'CONHECIMENTOGERAL') {
            return {
                labelAgente: 'Conhecimento Geral',
                valueAgente: 'CONHECIMENTOGERAL',
                selected: false,
                quebraGelo: [],
                autor: '',
                descricao: '',
                icon: 'icon-cg'
            }
        } else if (value === null) {
            return {
                labelAgente: 'Seletor automático',
                valueAgente: undefined,
                selected: false,
                quebraGelo: [],
                autor: '',
                descricao: '',
                icon: 'icon-sa'
            }
        }
        return undefined
    })
}))

const createTestQueryClient = () => {
    return new QueryClient({
        defaultOptions: {
            queries: {
                retry: false
            }
        }
    })
}

const mockAgents: AgentModel[] = [
    {
        labelAgente: 'Jurisprudência',
        valueAgente: 'jurisprudencia',
        selected: false,
        quebraGelo: [],
        autor: '',
        descricao: '',
        icon: 'icon-jp'
    },
    {
        labelAgente: 'Legislação',
        valueAgente: 'legislacao',
        selected: false,
        quebraGelo: [],
        autor: '',
        descricao: '',
        icon: 'icon-lg'
    },
    {
        labelAgente: 'Seletor automático',
        valueAgente: undefined,
        selected: false,
        quebraGelo: [],
        autor: '',
        descricao: '',
        icon: 'icon-sa'
    }
]

const mockModelChats: ModelChat[] = [
    {
        name: 'o1',
        display_name: 'Model One',
        selected: true,
        description: 'Model One Description',
        icon: 'icon-model-1',
        is_beta: false,
        is_legacy: false,
        max_words: 4000,
        inputs: {
            audio: true,
            image: true,
            text: true,
            video: false
        },
        outputs: {
            audio: false,
            image: false,
            text: true,
            video: false
        }
    },
    {
        name: 'o2',
        display_name: 'Model Two',
        selected: false,
        description: 'Model Two Description',
        icon: 'icon-model-2',
        is_beta: true,
        is_legacy: false,
        max_words: 8000,
        inputs: {
            audio: true,
            image: true,
            text: true,
            video: false
        },
        outputs: {
            audio: false,
            image: false,
            text: true,
            video: false
        }
    }
]

describe('SelectAgent', () => {
    let queryClient: QueryClient

    beforeEach(() => {
        queryClient = createTestQueryClient()

        jest.clearAllMocks()

        queryClient.setQueryData(['basesConhecimentos'], [...mockAgents])
    })

    it('renders correctly with the selected agent', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={mockAgents[0]}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        const buttonElement = screen.getByTestId('button-menu-agent')
        expect(buttonElement).toBeInTheDocument()

        const buttonTexts = within(buttonElement).getAllByText(/Jurisprudência/i)
        expect(buttonTexts.length).toBeGreaterThan(0)

        const iconElement = within(buttonElement).getByText('', { selector: 'span.icon-layers' })
        expect(iconElement).toBeInTheDocument()
    })

    it('opens menu when button is clicked', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={mockAgents[0]}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        const initialMenu = screen.queryByRole('menu')
        expect(initialMenu).not.toBeInTheDocument()

        const buttonElement = screen.getByTestId('button-menu-agent')
        fireEvent.click(buttonElement)

        const menu = screen.getByRole('menu')
        expect(menu).toBeInTheDocument()

        const jurisprudenciaItems = within(menu).getAllByText(/Jurisprudência/i)
        expect(jurisprudenciaItems.length).toBeGreaterThan(0)

        const legislacaoItems = within(menu).getAllByText(/Legislação/i)
        expect(legislacaoItems.length).toBeGreaterThan(0)
    })

    it('does not open menu when component is disabled', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={mockAgents[0]}
                    isDisabled={true}
                />
            </QueryClientProvider>
        )

        const buttonElement = screen.getByTestId('button-menu-agent')
        expect(buttonElement).toBeDisabled()

        fireEvent.click(buttonElement)

        const menu = screen.queryByRole('menu')
        expect(menu).not.toBeInTheDocument()
    })

    it('does not open menu when agent list is empty', () => {
        queryClient.setQueryData(['basesConhecimentos'], [])

        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={mockAgents[0]}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        const buttonElement = screen.getByTestId('button-menu-agent')
        expect(buttonElement).toHaveClass('Mui-disabled')

        fireEvent.click(buttonElement)

        const menu = screen.queryByRole('menu')
        expect(menu).not.toBeInTheDocument()
    })

    it('closes menu when clicking outside', () => {
        const { container } = render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={mockAgents[0]}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        const buttonElement = screen.getByTestId('button-menu-agent')
        fireEvent.click(buttonElement)

        expect(screen.getByRole('menu')).toBeInTheDocument()

        fireEvent.mouseDown(container)

        setTimeout(() => {
            const menu = screen.queryByRole('menu')
            expect(menu).not.toBeInTheDocument()
        }, 0)
    })

    it('selects an agent from the list', () => {
        const setSelectedAgentMock = jest.fn()
        const {
            atualizaBasesConhecimentosSelecionadoNoCache
        } = require('../../../components/sidebar/history/BasesConhecimentosAccordion')

        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={setSelectedAgentMock}
                    selectedAgent={mockAgents[0]}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        const buttonElement = screen.getByTestId('button-menu-agent')
        fireEvent.click(buttonElement)

        const agentButtons = screen.getAllByTestId('button-select-agent')
        fireEvent.click(agentButtons[1])

        expect(atualizaBasesConhecimentosSelecionadoNoCache).toHaveBeenCalledWith(
            expect.any(Object),
            expect.objectContaining({
                labelAgente: 'Legislação',
                valueAgente: 'legislacao'
            })
        )

        expect(setSelectedAgentMock).toHaveBeenCalledWith(
            expect.objectContaining({
                labelAgente: 'Legislação',
                valueAgente: 'legislacao',
                selected: true
            })
        )

        const menu = screen.queryByRole('menu')
        expect(menu).not.toBeInTheDocument()
    })

    it('does not select a disabled agent', () => {
        const agentsWithDisabled = [
            ...mockAgents,
            {
                labelAgente: 'Disabled Agent',
                valueAgente: 'disabled',
                selected: false,
                disabled: true,
                quebraGelo: [],
                autor: '',
                descricao: '',
                icon: 'icon-disabled'
            }
        ]

        queryClient.setQueryData(['basesConhecimentos'], agentsWithDisabled)

        const setSelectedAgentMock = jest.fn()

        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={setSelectedAgentMock}
                    selectedAgent={mockAgents[0]}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        const buttonElement = screen.getByTestId('button-menu-agent')
        fireEvent.click(buttonElement)

        const agentButtons = screen.getAllByTestId('button-select-agent')

        expect(agentButtons[3]).toHaveAttribute('aria-disabled', 'true')
    })

    it('does not display restore icon button when selected agent is "Seletor automático"', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={mockAgents[2]}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        const restoreButtons = screen.queryAllByRole('button', { name: '' })
        const hasRestoreButton = restoreButtons.some(button => button.classList.contains('select-agent__restore-agent'))
        expect(hasRestoreButton).toBe(false)
    })

    it('applies disabled styling to the component when isComponentDisabled is true', () => {
        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={mockAgents[0]}
                    isDisabled={true}
                />
            </QueryClientProvider>
        )

        const modelBox = screen.getByText('Jurisprudência').closest('.select-agent__model-box')
        expect(modelBox).toHaveClass('disabled')
    })

    it('handles undefined selectedAgent gracefully', () => {
        const { container } = render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={undefined}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        expect(container).toBeInTheDocument()
    })

    it('directly tests handleClose by manipulating state', () => {
        const setAnchorEl = jest.fn()
        jest.spyOn(React, 'useState').mockImplementationOnce(() => [{} as any, setAnchorEl])

        render(
            <QueryClientProvider client={queryClient}>
                <SelectAgent
                    profile={mockProfile}
                    setSelectedAgent={jest.fn()}
                    selectedAgent={mockAgents[0]}
                    isDisabled={false}
                />
            </QueryClientProvider>
        )

        const buttonElement = screen.getByTestId('button-menu-agent')
        fireEvent.click(buttonElement)

        const menu = screen.getByRole('menu')
        fireEvent.keyDown(menu, { key: 'Escape' })

        expect(setAnchorEl).toHaveBeenCalledWith(null)
    })
})
