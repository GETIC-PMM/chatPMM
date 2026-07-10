import { render, screen, fireEvent } from '@testing-library/react'
import SelectBase from '../../components/select-base/SelectBase'

const mockBases = [
    { id: '1', nome: 'Base 1' },
    { id: '2', nome: 'Base 2' },
    { id: '3', nome: 'Base 3' }
]

describe('SelectBase', () => {
    const mockSetOpcaoSelecionada = jest.fn()

    beforeEach(() => {
        jest.clearAllMocks()
    })

    test('Deve renderizar o componente corretamente', () => {
        render(
            <SelectBase
                bases={mockBases}
                opcaoSelecionada=''
                setOpcaoSelecionada={mockSetOpcaoSelecionada}
                selectError={false}
            />
        )
        expect(screen.getByText('Escolher base')).toBeInTheDocument()
    })

    test('Deve renderizar todas as opções de base', () => {
        render(
            <SelectBase
                bases={mockBases}
                opcaoSelecionada=''
                setOpcaoSelecionada={mockSetOpcaoSelecionada}
                selectError={false}
            />
        )

        const select = screen.getByRole('combobox')
        fireEvent.mouseDown(select)

        const listbox = screen.getByRole('listbox')
        mockBases.forEach(base => {
            expect(listbox).toBeInTheDocument()
            expect(screen.getByText(base.nome)).toBeInTheDocument()
        })
    })

    test('Deve chamar setOpcaoSelecionada ao selecionar uma base', () => {
        render(
            <SelectBase
                bases={mockBases}
                opcaoSelecionada=''
                setOpcaoSelecionada={mockSetOpcaoSelecionada}
                selectError={false}
            />
        )

        const select = screen.getByRole('combobox')
        fireEvent.mouseDown(select)

        const option = screen.getByText('Base 1')
        fireEvent.click(option)

        expect(mockSetOpcaoSelecionada).toHaveBeenCalledWith('1')
    })

    test('Deve exibir mensagem de erro quando selectError é true', () => {
        render(
            <SelectBase
                bases={mockBases}
                opcaoSelecionada=''
                setOpcaoSelecionada={mockSetOpcaoSelecionada}
                selectError={true}
            />
        )

        expect(screen.getByText('Por favor, selecione uma base.')).toBeInTheDocument()
    })

    test('Deve renderizar com uma opção selecionada', () => {
        render(
            <SelectBase
                bases={mockBases}
                opcaoSelecionada='1'
                setOpcaoSelecionada={mockSetOpcaoSelecionada}
                selectError={false}
            />
        )

        expect(screen.getByText('Base 1')).toBeInTheDocument()
    })

    test('Deve lidar com array de bases vazio', () => {
        render(
            <SelectBase
                bases={[]}
                opcaoSelecionada=''
                setOpcaoSelecionada={mockSetOpcaoSelecionada}
                selectError={false}
            />
        )

        expect(screen.getByText('Escolher base')).toBeInTheDocument()
    })

    test('Deve manter seleção atual ao receber novas props', () => {
        const { rerender } = render(
            <SelectBase
                bases={mockBases}
                opcaoSelecionada='1'
                setOpcaoSelecionada={mockSetOpcaoSelecionada}
                selectError={false}
            />
        )

        rerender(
            <SelectBase
                bases={mockBases}
                opcaoSelecionada='1'
                setOpcaoSelecionada={mockSetOpcaoSelecionada}
                selectError={false}
            />
        )

        expect(screen.getByText('Base 1')).toBeInTheDocument()
    })
})
