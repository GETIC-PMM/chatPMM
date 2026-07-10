import { fireEvent, render, screen } from '@testing-library/react'
import ListCommentManager from 'src/components/sidebar/tickets/comment_manager/list_comment_manager/ListCommentManager'
import { IComentario } from 'src/infrastructure/utils/types'

const mockRefetch = jest.fn()
const mockHandleSort = jest.fn()
const mockAplicarFiltrosData = jest.fn()
const mockHandleOpenSituacaoModal = jest.fn()

let mockTodosComentariosState: {
    comentarios: IComentario[]
    total: number
    isLoading: boolean
    refetch: jest.Mock
}

let mockSituacaoState: {
    isSituacaoModalOpen: boolean
    selectedItemForSituacao: IComentario | null
    handleOpenSituacaoModal: jest.Mock
    handleCloseSituacaoModal: jest.Mock
    handleSaveSituacao: jest.Mock
}

const comentariosMock: IComentario[] = [
    {
        id: '1',
        avaliacao: 'LIKED',
        chatId: 'chat-1',
        mensagemId: 'msg-1',
        usuario: 'Lucas',
        data: '2026-03-01T10:00:00.000Z',
        motivo: 'ajudou',
        comentarios: 'Ótimo atendimento',
        acao: 'avaliacao',
        autoriza_acesso_interacao: false
    },
    {
        id: '2',
        avaliacao: 'DISLIKED',
        chatId: 'chat-2',
        mensagemId: 'msg-2',
        usuario: 'Maria',
        data: '2026-03-02T10:00:00.000Z',
        motivo: 'ofensivo',
        comentarios: 'Precisa melhorar',
        acao: 'avaliacao',
        autoriza_acesso_interacao: true
    }
]

jest.mock('src/hooks/useUserInfo', () => ({
    useUserInfo: jest.fn(() => ({ nome: 'Admin' }))
}))

jest.mock('src/hooks/useComentarios', () => ({
    useComentarios: jest.fn(() => ({
        atualizarComentario: jest.fn()
    }))
}))

jest.mock('src/hooks/useAvaliacoes', () => ({
    useTodosComentarios: jest.fn(() => mockTodosComentariosState)
}))

jest.mock('src/components/sidebar/tickets/comment_manager/list_comment_manager/comentariosSort.utils', () => ({
    sortComentarios: jest.fn((comentarios: IComentario[]) => comentarios),
    getSequentialIdGlobal: jest.fn(
        (_total: number, _lista: IComentario[], comentario: IComentario) => `SEQ-${comentario.id}`
    ),
    useComentariosSort: jest.fn(() => ({
        ordenarPor: 'data',
        ordem: 'desc',
        handleSort: mockHandleSort,
        renderSortIcon: jest.fn(() => <span data-testid='sort-icon'>↕</span>)
    }))
}))

jest.mock('src/components/sidebar/tickets/utils/useFiltroData', () => ({
    useFiltroData: jest.fn(() => ({
        periodoInicial: null,
        periodoFinal: null,
        periodoInicialAplicado: null,
        periodoFinalAplicado: null,
        erroDataInicial: '',
        erroDataFinal: '',
        handleChangePeriodoInicial: jest.fn(),
        handleChangePeriodoFinal: jest.fn(),
        handleLimparDataInicial: jest.fn(),
        handleLimparDataFinal: jest.fn(),
        handleAplicarFiltros: mockAplicarFiltrosData,
        filtrosDesabilitados: false
    }))
}))

jest.mock('src/components/sidebar/tickets/utils/useExportAvaliacoes', () => ({
    useExportAvaliacoes: jest.fn(() => ({
        handleExport: jest.fn()
    }))
}))

jest.mock('src/components/sidebar/tickets/utils/useSituacao', () => ({
    convertSituacaoToComentarioBackend: jest.fn(),
    useSituacao: jest.fn(() => mockSituacaoState)
}))

jest.mock('src/components/simple-loading/SimpleLoading', () => () => <div data-testid='simple-loading'>loading</div>)

jest.mock('src/components/sidebar/tickets/comment_manager/comment-details-modal/CommentDetailsModal', () => {
    return function MockCommentDetailsModal({ open, comentario }: any) {
        if (!open) return null
        return <div data-testid='comment-details-modal'>Comentário {comentario?.id}</div>
    }
})

jest.mock('src/components/sidebar/tickets/situacao-modal/SituacaoModal', () => {
    return function MockSituacaoModal({ open, item }: any) {
        if (!open) return null
        return <div data-testid='situacao-modal'>Situação {item?.id}</div>
    }
})

jest.mock('src/components/sidebar/tickets/arquivados-drawer/ArquivadosDrawerGeneric', () => {
    return function MockArquivadosDrawer({ open }: any) {
        if (!open) return null
        return <div data-testid='arquivados-drawer'>Arquivados</div>
    }
})

jest.mock('src/components/sidebar/tickets/situacao-select/SituacaoSelect', () => {
    const actual = jest.requireActual('src/components/sidebar/tickets/situacao-select/SituacaoSelect')

    return {
        __esModule: true,
        ...actual,
        default: ({ item, onClick }: any) => (
            <button
                data-testid={`situacao-select-${item.id}`}
                onClick={onClick}>
                Situação
            </button>
        )
    }
})

jest.mock('src/components/sidebar/tickets/ExportButton', () => {
    return function MockExportButton({ count, disabled }: any) {
        return (
            <button
                data-testid='export-button'
                disabled={disabled}>
                Export {count}
            </button>
        )
    }
})

jest.mock('src/design-system', () => ({
    ButtonUnio: ({ children, ...props }: any) => <button {...props}>{children}</button>,
    CheckboxUnio: ({ indeterminate, ...props }: any) => (
        <input
            type='checkbox'
            data-indeterminate={indeterminate ? 'true' : 'false'}
            {...props}
        />
    ),
    FormControlUnio: ({ children, ...props }: any) => <div {...props}>{children}</div>,
    TextFieldUnio: ({ label, value, onChange, ...props }: any) => (
        <input
            aria-label={label}
            value={value}
            onChange={onChange}
            {...props}
        />
    )
}))

jest.mock('@tanstack/react-query', () => ({
    ...jest.requireActual('@tanstack/react-query'),
    useQueryClient: jest.fn(() => ({
        invalidateQueries: jest.fn()
    }))
}))

jest.mock('@mui/x-date-pickers', () => ({
    LocalizationProvider: ({ children }: any) => <div>{children}</div>,
    DatePicker: ({ label }: any) => <div>{label}</div>
}))

jest.mock('@mui/x-date-pickers/AdapterDayjs', () => ({
    AdapterDayjs: jest.fn()
}))

jest.mock('src/context/AlertContext', () => ({
    useAlert: jest.fn(() => ({
        handleAlert: jest.fn()
    }))
}))

describe('ListCommentManager', () => {
    beforeEach(() => {
        jest.clearAllMocks()

        mockTodosComentariosState = {
            comentarios: comentariosMock,
            total: 2,
            isLoading: false,
            refetch: mockRefetch
        }

        mockSituacaoState = {
            isSituacaoModalOpen: false,
            selectedItemForSituacao: null,
            handleOpenSituacaoModal: mockHandleOpenSituacaoModal,
            handleCloseSituacaoModal: jest.fn(),
            handleSaveSituacao: jest.fn()
        }
    })

    it('renders loading state while fetching comments', () => {
        mockTodosComentariosState = {
            comentarios: [],
            total: 0,
            isLoading: true,
            refetch: mockRefetch
        }

        render(<ListCommentManager />)

        expect(screen.getByTestId('simple-loading')).toBeInTheDocument()
        expect(screen.getByText('Carregando avaliações...')).toBeInTheDocument()
    })

    it('renders empty state when there are no comments', () => {
        mockTodosComentariosState = {
            comentarios: [],
            total: 0,
            isLoading: false,
            refetch: mockRefetch
        }

        render(<ListCommentManager />)

        expect(screen.getByText('Nenhum comentário encontrado')).toBeInTheDocument()
    })

    it('renders comments, sequential id and confidential data mapping', () => {
        render(<ListCommentManager />)

        expect(screen.getByText('SEQ-1')).toBeInTheDocument()
        expect(screen.getByText('Lucas')).toBeInTheDocument()
        expect(screen.getByText('01/03/2026')).toBeInTheDocument()
        expect(screen.getByText('Ótimo atendimento')).toBeInTheDocument()
        expect(screen.getByText('Sim')).toBeInTheDocument()
        expect(screen.getAllByText('Não').length).toBeGreaterThan(0)
    })

    it('opens comment details modal on row click', () => {
        render(<ListCommentManager />)

        fireEvent.click(screen.getByText('Ótimo atendimento'))

        expect(screen.getByTestId('comment-details-modal')).toBeInTheDocument()
        expect(screen.getByText('Comentário 1')).toBeInTheDocument()
    })

    it('calls sort handler for ID and Data columns', () => {
        render(<ListCommentManager />)

        fireEvent.click(screen.getByText(/ID/))
        fireEvent.click(screen.getByText(/Data/))

        expect(mockHandleSort).toHaveBeenCalledWith('id')
        expect(mockHandleSort).toHaveBeenCalledWith('data')
    })

    it('selects one row and updates selected count and export state', () => {
        render(<ListCommentManager />)

        const checkboxes = screen.getAllByRole('checkbox')
        fireEvent.click(checkboxes[1])

        expect(screen.getByText('1 itens selecionados')).toBeInTheDocument()
        expect(screen.getByTestId('export-button')).toHaveTextContent('Export 1')
        expect(screen.getByTestId('export-button')).not.toBeDisabled()
    })

    it('toggles select all checkbox for current page rows', () => {
        render(<ListCommentManager />)

        const checkboxes = screen.getAllByRole('checkbox')
        fireEvent.click(checkboxes[0])
        expect(screen.getByText('2 itens selecionados')).toBeInTheDocument()

        fireEvent.click(checkboxes[0])
        expect(screen.getByText('0 itens selecionados')).toBeInTheDocument()
    })

    it('toggles global selection across all items', () => {
        mockTodosComentariosState = {
            comentarios: comentariosMock,
            total: 20,
            isLoading: false,
            refetch: mockRefetch
        }

        render(<ListCommentManager />)

        fireEvent.click(screen.getByText('Selecionar todos os 20 itens'))
        expect(screen.getByText('20 itens selecionados')).toBeInTheDocument()
        expect(screen.getByText('Desmarcar todos os 20 itens')).toBeInTheDocument()

        fireEvent.click(screen.getByText('Desmarcar todos os 20 itens'))
        expect(screen.getByText('0 itens selecionados')).toBeInTheDocument()
    })

    it('applies filters and refetches comments', () => {
        render(<ListCommentManager />)

        fireEvent.click(screen.getByText('Aplicar filtros'))

        expect(mockAplicarFiltrosData).toHaveBeenCalledTimes(1)
        expect(mockRefetch).toHaveBeenCalledTimes(1)
    })

    it('opens situacao flow when clicking SituacaoSelect action', () => {
        render(<ListCommentManager />)

        fireEvent.click(screen.getByTestId('situacao-select-1'))

        expect(mockHandleOpenSituacaoModal).toHaveBeenCalledWith(comentariosMock[0])
    })

    it('renders situacao modal when hook indicates it is open', () => {
        mockSituacaoState = {
            isSituacaoModalOpen: true,
            selectedItemForSituacao: comentariosMock[0],
            handleOpenSituacaoModal: mockHandleOpenSituacaoModal,
            handleCloseSituacaoModal: jest.fn(),
            handleSaveSituacao: jest.fn()
        }

        render(<ListCommentManager />)

        expect(screen.getByTestId('situacao-modal')).toBeInTheDocument()
        expect(screen.getByText('Situação 1')).toBeInTheDocument()
    })
})
