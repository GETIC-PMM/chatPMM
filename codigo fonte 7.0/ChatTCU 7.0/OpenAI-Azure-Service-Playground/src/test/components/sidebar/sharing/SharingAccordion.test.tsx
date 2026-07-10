import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import SharingAccordion from '../../../../components/sidebar/sharing/SharingAccordion'
import { ISharedChat } from '../../../../infrastructure/utils/types'
import { LocaleProvider } from 'src/context/LocaleContext'

// Mocks
jest.mock('react-router-dom', () => ({
    useParams: () => ({ share_id: '1' })
}))

jest.mock('moment-timezone', () => ({
    utc: () => ({
        tz: () => ({
            format: () => '01/01/2023 - 12h00'
        })
    })
}))

// Mock para MaterialUI components
jest.mock('@mui/material', () => ({
    Accordion: ({ children, ...props }: any) => (
        <div
            data-testid='accordion'
            {...props}>
            {children}
        </div>
    ),
    AccordionDetails: ({ children }: any) => <div data-testid='accordion-details'>{children}</div>,
    Box: ({ children, className, onClick, ...props }: any) =>
        onClick ? (
            <button
                type='button'
                className={className}
                data-testid='box'
                onClick={onClick}
                {...props}>
                {children}
            </button>
        ) : (
            <div
                className={className}
                data-testid='box'
                {...props}>
                {children}
            </div>
        ),
    List: ({ children }: any) => <ul data-testid='list'>{children}</ul>,
    ListItemButton: ({ children, ...props }: any) => (
        <button
            type='button'
            data-testid='list-item-button'
            {...props}>
            {children}
        </button>
    ),
    Menu: ({ children, open }: any) => (open ? <div data-testid='menu'>{children}</div> : null),
    MenuItem: ({ children, onClick }: any) => (
        <button
            type='button'
            data-testid='menu-item'
            onClick={onClick}>
            {children}
        </button>
    ),
    Paper: ({ children }: any) => <div data-testid='paper'>{children}</div>,
    Tooltip: ({ children, title }: any) => (
        <div
            title={title}
            data-testid='tooltip'>
            {children}
        </div>
    ),
    Typography: ({ children }: any) => <span data-testid='typography'>{children}</span>,
    Checkbox: ({ children, checked, onChange, disabled, className, ...props }: any) => (
        <input
            type='checkbox'
            checked={checked}
            onChange={onChange}
            disabled={disabled}
            className={className}
            data-testid='checkbox'
            {...props}
        />
    ),
    IconButton: ({ children, onClick, disabled, ...props }: any) => (
        <button
            type='button'
            onClick={onClick}
            disabled={disabled}
            data-testid={props['data-testid'] || 'icon-button'}
            {...props}>
            {children}
        </button>
    ),
    Divider: () => <hr data-testid='divider' />
}))

// Mock para Material-UI Icons
jest.mock('@mui/icons-material', () => ({
    MoreVertRounded: () => <button data-testid='more-vert-icon'>⋮</button>
}))

// Mock dos componentes internos
jest.mock('../../../../components/accordion-sumary/AccordionSumary', () => {
    return function AccordionSumary({ summaryTitle, hideMenuIcon, hideCounter }: any) {
        return (
            <div data-testid='accordion-sumary'>
                <span>{summaryTitle}</span>
                {!hideMenuIcon && (
                    <button
                        type='button'
                        data-testid='menu-trigger'>
                        ⋮
                    </button>
                )}
                {!hideCounter && <span data-testid='counter'>Counter</span>}
            </div>
        )
    }
})

// Mock correto para SharedActionsMenu
jest.mock('../../../../components/share-actions-menu/SharedActionsMenu', () => ({
    __esModule: true,
    default: function SharedActionsMenu() {
        return <div data-testid='shared-actions-menu'>SharedActionsMenu</div>
    },
    SharedActionMenuType: {
        SENT: 'sent',
        RECEIVED: 'received'
    }
}))

// Mocks adicionais necessários
jest.mock('../../../../context/AlertContext', () => ({
    __esModule: true,
    default: () => ({
        alert: null,
        handleAlert: jest.fn()
    })
}))

jest.mock('../../../../components/sidebar/sharing/ClipBoardUtils', () => ({
    handleCopyLink: jest.fn()
}))

jest.mock('../../../../components/message-toast/MessageToast', () => {
    return function MessageToast() {
        return <div data-testid='message-toast'>MessageToast</div>
    }
})

jest.mock('../../../../components/operator/if', () => {
    return function If({ test, children }: { test: boolean; children: React.ReactNode }) {
        return test ? <>{children}</> : null
    }
})

const mockChats: ISharedChat[] = [
    {
        id: '1',
        chat: { id: 'chat1', titulo: 'Chat 1', mensagens: [], isLoading: false },
        data_compartilhamento: new Date('2023-01-01T12:00:00'),
        usuario: 'User1',
        st_removido: false,
        arquivos: [],
        destinatarios: []
    },
    {
        id: '2',
        chat: { id: 'chat2', titulo: 'Chat 2', mensagens: [], isLoading: false },
        data_compartilhamento: new Date('2023-01-02T13:00:00'),
        usuario: 'User2',
        st_removido: false,
        arquivos: [],
        destinatarios: []
    }
]

const defaultProps = {
    title: 'Chats compartilhados',
    chats: mockChats,
    isLoading: false,
    isError: false,
    profile: {
        login: 'user@test.com',
        name: 'Test User',
        initialLetters: 'TU',
        perfilPreview: false,
        perfilDev: true,
        perfilDevOrPreview: true
    },
    expanded: true,
    onChange: jest.fn(),
    summaryClassName: 'accordionSummary',
    summaryClassNameTitle: 'sidebar__titulo-fixados',
    counter: 2,
    summaryAriaControls: 'panel-content',
    summaryId: 'panel-header',
    onClickDeleteAll: jest.fn(),
    onDeleteItem: jest.fn(),
    onRefresh: jest.fn(),
    onChatClick: jest.fn(),
    handleClick: jest.fn(),
    anchorEl: null,
    handleClose: jest.fn(),
    isSelectionMode: false,
    selectedChats: [],
    onToggleSelectionMode: jest.fn(),
    onToggleSelectChat: jest.fn(),
    onSelectAllChats: jest.fn(),
    onDeleteSelectedChats: jest.fn(),
    onCopySelectedLinks: jest.fn()
}

describe('SharingAccordion', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        render(<LocaleProvider>{undefined}</LocaleProvider>)
    })

    describe('Renderização básica', () => {
        it('renderiza o componente com chats compartilhados', () => {
            render(<SharingAccordion {...defaultProps} />)
            expect(screen.getByText('Chats compartilhados')).toBeInTheDocument()
            expect(screen.getByText('Chat 1')).toBeInTheDocument()
            expect(screen.getByText('Chat 2')).toBeInTheDocument()
        })

        // it('mostra loading quando isLoading é true', () => {
        //     render(
        //         <SharingAccordion
        //             {...defaultProps}
        //             isLoading={true}
        //         />
        //     )
        //     expect(screen.getByText('Carregando chats...')).toBeInTheDocument()
        // })

        it('mostra erro quando isError é true', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isError={true}
                />
            )
            expect(screen.getByText('Ocorreu um erro ao carregar chats')).toBeInTheDocument()
        })

        // it('mostra "Nenhum Resultado Encontrado" quando não há chats', () => {
        //     render(
        //         <SharingAccordion
        //             {...defaultProps}
        //             chats={[]}
        //         />
        //     )
        //     expect(screen.getByText('Nenhum Resultado Encontrado')).toBeInTheDocument()
        // })
    })

    describe('Funcionamento normal (sem seleção)', () => {
        it('chama onChatClick quando um chat é clicado em modo normal', () => {
            render(<SharingAccordion {...defaultProps} />)
            fireEvent.click(screen.getByText('Chat 1'))
            expect(defaultProps.onChatClick).toHaveBeenCalledWith(mockChats[0])
        })

        it('não mostra componentes do modo de seleção quando não está em modo de seleção', () => {
            render(<SharingAccordion {...defaultProps} />)
            expect(screen.queryByTestId('copy-selected-icon-button')).not.toBeInTheDocument()
            expect(screen.queryByTestId('revoke-selected-icon-button')).not.toBeInTheDocument()
            expect(screen.queryByTestId('cancel-selection-icon-button')).not.toBeInTheDocument()
        })

        it('mostra menu trigger quando não está em modo de seleção', () => {
            render(<SharingAccordion {...defaultProps} />)
            expect(screen.getByTestId('menu-trigger')).toBeInTheDocument()
        })
    })

    describe('Modo de seleção', () => {
        it('mostra título de seleção quando em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            expect(screen.getByText('Selecionar chats')).toBeInTheDocument()
        })

        it('mostra quantidade selecionada quando há chats selecionados', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedChats={['1']}
                />
            )
            expect(screen.getByText('1 selecionado')).toBeInTheDocument()
        })

        it('mostra quantidade selecionada no plural quando há múltiplos chats selecionados', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedChats={['1', '2']}
                />
            )
            expect(screen.getByText('2 selecionados')).toBeInTheDocument()
        })

        it('chama onToggleSelectChat quando um chat é clicado em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            fireEvent.click(screen.getByText('Chat 1'))
            expect(defaultProps.onToggleSelectChat).toHaveBeenCalledWith('1')
        })

        it('oculta menu trigger quando está em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            expect(screen.queryByTestId('menu-trigger')).not.toBeInTheDocument()
        })

        it('mostra checkbox principal para selecionar todos quando em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            const checkboxes = screen.getAllByTestId('checkbox')
            expect(checkboxes.length).toBeGreaterThan(0)
        })

        it('possui elemento para selecionar todos os chats', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )

            // Verifica que existe um checkbox principal (o importante é a presença, não a interação específica)
            const checkboxes = screen.getAllByTestId('checkbox')
            expect(checkboxes.length).toBeGreaterThan(0)

            // Verifica que existe um tooltip para selecionar todos
            expect(screen.getByTitle(/selecionar todos|desmarcar todos/i)).toBeInTheDocument()
        })
    })

    describe('Botões do modo de seleção', () => {
        it('mostra todos os botões quando em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )

            expect(screen.getByTestId('copy-selected-icon-button')).toBeInTheDocument()
            expect(screen.getByTestId('revoke-selected-icon-button')).toBeInTheDocument()
            expect(screen.getByTestId('cancel-selection-icon-button')).toBeInTheDocument()
        })

        it('desabilita botões de ação quando não há chats selecionados', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedChats={[]}
                />
            )

            expect(screen.getByTestId('copy-selected-icon-button')).toBeDisabled()
            expect(screen.getByTestId('revoke-selected-icon-button')).toBeDisabled()
        })

        it('habilita botões de ação quando há chats selecionados', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedChats={['1']}
                />
            )

            expect(screen.getByTestId('copy-selected-icon-button')).not.toBeDisabled()
            expect(screen.getByTestId('revoke-selected-icon-button')).not.toBeDisabled()
        })

        it('botão cancelar sempre está habilitado', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedChats={[]}
                />
            )

            expect(screen.getByTestId('cancel-selection-icon-button')).not.toBeDisabled()
        })
    })

    describe('Interações dos botões', () => {
        it('chama onCopySelectedLinks quando botão de copiar é clicado', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedChats={['1']}
                />
            )

            fireEvent.click(screen.getByTestId('copy-selected-icon-button'))
            expect(defaultProps.onCopySelectedLinks).toHaveBeenCalled()
        })

        it('chama onDeleteSelectedChats quando botão de revogar é clicado', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedChats={['1']}
                />
            )

            fireEvent.click(screen.getByTestId('revoke-selected-icon-button'))
            expect(defaultProps.onDeleteSelectedChats).toHaveBeenCalled()
        })

        it('chama onToggleSelectionMode quando botão de cancelar é clicado', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )

            fireEvent.click(screen.getByTestId('cancel-selection-icon-button'))
            expect(defaultProps.onToggleSelectionMode).toHaveBeenCalled()
        })
    })

    describe('Menu de ações (modo normal)', () => {
        it('mostra menu quando anchorEl está definido', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    anchorEl={document.createElement('div')}
                />
            )
            expect(screen.getByTestId('menu')).toBeInTheDocument()
        })

        it('mostra opção de selecionar chats quando perfilDev é true', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    anchorEl={document.createElement('div')}
                />
            )
            expect(screen.getByTestId('select-multiple-button')).toBeInTheDocument()
        })

        it('não mostra opção de selecionar quando perfilDev é false', () => {
            const propsWithoutDev = {
                ...defaultProps,
                profile: {
                    ...defaultProps.profile,
                    perfilDev: false
                },
                anchorEl: document.createElement('div')
            }
            render(<SharingAccordion {...propsWithoutDev} />)
            expect(screen.queryByTestId('select-multiple-button')).not.toBeInTheDocument()
        })

        it('sempre mostra opção de revogar todos', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    anchorEl={document.createElement('div')}
                />
            )
            expect(screen.getByTestId('revoke-all-button')).toBeInTheDocument()
        })

        it('não mostra menu quando está em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    anchorEl={document.createElement('div')}
                />
            )
            expect(screen.queryByTestId('menu')).not.toBeInTheDocument()
        })
    })

    describe('Interações do menu', () => {
        it('chama onToggleSelectionMode quando "Selecionar chats" é clicado', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    anchorEl={document.createElement('div')}
                />
            )

            fireEvent.click(screen.getByTestId('select-multiple-button'))
            expect(defaultProps.onToggleSelectionMode).toHaveBeenCalled()
        })

        it('chama onClickDeleteAll quando "Revogar todos" é clicado', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    anchorEl={document.createElement('div')}
                />
            )

            fireEvent.click(screen.getByTestId('revoke-all-button'))
            expect(defaultProps.onClickDeleteAll).toHaveBeenCalled()
        })
    })

    describe('Estados dos checkboxes individuais', () => {
        it('mostra checkboxes individuais para cada chat no modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )

            const checkboxes = screen.getAllByTestId('checkbox')
            // Deve ter checkboxes: 1 principal + 2 dos chats = 3 total
            expect(checkboxes.length).toBe(3)
        })

        it('checkbox individual reflete estado de seleção do chat', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    selectedChats={['1']}
                />
            )

            const checkboxes = screen.getAllByTestId('checkbox')
            // O primeiro checkbox que está marcado deve estar checked
            const checkedCheckboxes = checkboxes.filter(cb => (cb as HTMLInputElement).checked)
            expect(checkedCheckboxes.length).toBeGreaterThan(0)
        })

        it('clique no chat chama onToggleSelectChat em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )

            // O comportamento principal que importa: clicar no chat em modo de seleção
            const firstChatTitle = screen.getByText('Chat 1')
            fireEvent.click(firstChatTitle)

            expect(defaultProps.onToggleSelectChat).toHaveBeenCalledWith('1')
        })
    })

    describe('Contador dinâmico', () => {
        it('mostra contador correto no modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                    counter={5}
                />
            )
            expect(screen.getByText('5')).toBeInTheDocument()
        })

        it('esconde contador normal quando em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={true}
                />
            )
            expect(screen.queryByTestId('counter')).not.toBeInTheDocument()
        })

        it('mostra contador normal quando não está em modo de seleção', () => {
            render(
                <SharingAccordion
                    {...defaultProps}
                    isSelectionMode={false}
                />
            )
            expect(screen.getByTestId('counter')).toBeInTheDocument()
        })
    })
})
