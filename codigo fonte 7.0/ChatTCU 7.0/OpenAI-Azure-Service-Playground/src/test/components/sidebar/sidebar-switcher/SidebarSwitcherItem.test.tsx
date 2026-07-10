import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import SidebarSwitcherItem from '../../../../components/sidebar/sidebar-switcher/SidebarSwitcherItem'
import { LabelSwitcher } from '../../../../shared/types/label-switcher'

jest.mock('@mui/material', () => {
    const originalModule = jest.requireActual('@mui/material')
    return {
        ...originalModule,
        Tooltip: ({ title, children }: { title: string; children: React.ReactNode }) => (
            <div data-testid='tooltip'>
                {title}
                {children}
            </div>
        )
    }
})

describe('SidebarSwitcherItem', () => {
    const mockOnContentTypeChange = jest.fn()
    const mockLabelSwitcher: LabelSwitcher = 'Chats'
    const defaultProps = {
        label: mockLabelSwitcher,
        contentType: 'test-content' as any,
        icon: <span data-testid='test-icon'>🔍</span>,
        className: 'test-class',
        onContentTypeChange: mockOnContentTypeChange,
        isExpanded: true,
        isMenuClose: true
    }

    afterEach(() => {
        jest.clearAllMocks()
    })

    test('deve renderizar corretamente com os props fornecidos', () => {
        render(<SidebarSwitcherItem {...defaultProps} />)
        const chatsElements = screen.getAllByText('Chats')
        expect(chatsElements).toHaveLength(1)
        expect(screen.getByTestId('test-icon')).toBeInTheDocument()
        expect(screen.getByRole('button')).toHaveClass('test-class sidebar-button')
    })

    test('deve chamar onContentTypeChange ao clicar no botão', () => {
        render(<SidebarSwitcherItem {...defaultProps} />)
        fireEvent.click(screen.getByRole('button'))
        expect(mockOnContentTypeChange).toHaveBeenCalledTimes(1)
        expect(mockOnContentTypeChange).toHaveBeenCalledWith('test-content')
    })

    test('não deve exibir o texto do label quando isExpanded é false', () => {
        render(
            <SidebarSwitcherItem
                {...defaultProps}
                isExpanded={false}
            />
        )
        expect(screen.queryByText('Test Label')).not.toBeInTheDocument()
        expect(screen.getByTestId('tooltip')).toHaveTextContent('Chats')
    })

    test('deve exibir o label quando isExpanded é true', () => {
        render(
            <SidebarSwitcherItem
                {...defaultProps}
                isExpanded={true}
            />
        )
        const chatsElements = screen.getAllByText('Chats')
        expect(chatsElements).toHaveLength(1)
    })
})
