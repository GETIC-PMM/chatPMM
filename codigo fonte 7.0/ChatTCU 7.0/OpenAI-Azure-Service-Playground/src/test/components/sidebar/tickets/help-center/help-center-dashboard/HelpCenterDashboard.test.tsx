import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import HelpCanterDashboard from 'src/components/sidebar/tickets/help-center/help-center-dashboard/HelpCenterDashboard'

jest.mock('src/components/sidebar/tickets/help-center/HelpCenter', () => ({
    __esModule: true,
    default: () => <div data-testid='help-center-mock'>HelpCenter Mock</div>
}))

jest.mock('src/components/sidebar/tickets/comment_manager/CommentManager', () => ({
    __esModule: true,
    default: () => <div data-testid='comment-manager-mock'>CommentManager Mock</div>
}))

describe('HelpCenterDashboard', () => {
    const renderComponent = () => {
        return render(<HelpCanterDashboard profile={{} as any} />)
    }

    it('renderiza estrutura base com tabs e conteúdo padrão', () => {
        const { container } = renderComponent()

        expect(container.querySelector('.tickets-dashboard')).toBeInTheDocument()
        expect(container.querySelector('.tickets-dashboard__tabs')).toBeInTheDocument()
        expect(container.querySelector('.tickets-dashboard__content')).toBeInTheDocument()

        expect(screen.getByRole('tab', { name: 'Avaliação' })).toBeInTheDocument()
        expect(screen.getByRole('tab', { name: 'Fale conosco' })).toBeInTheDocument()
    })

    it('inicia na aba Avaliação e exibe CommentManager', () => {
        renderComponent()

        const tabAvaliacao = screen.getByRole('tab', { name: 'Avaliação' })
        const tabFaleConosco = screen.getByRole('tab', { name: 'Fale conosco' })

        expect(tabAvaliacao).toHaveAttribute('aria-selected', 'true')
        expect(tabFaleConosco).toHaveAttribute('aria-selected', 'false')

        expect(screen.getByTestId('comment-manager-mock')).toBeInTheDocument()
        expect(screen.queryByTestId('help-center-mock')).not.toBeInTheDocument()
    })

    it('alterna para aba Fale conosco ao clicar e exibe HelpCenter', () => {
        renderComponent()

        fireEvent.click(screen.getByRole('tab', { name: 'Fale conosco' }))

        const tabAvaliacao = screen.getByRole('tab', { name: 'Avaliação' })
        const tabFaleConosco = screen.getByRole('tab', { name: 'Fale conosco' })

        expect(tabAvaliacao).toHaveAttribute('aria-selected', 'false')
        expect(tabFaleConosco).toHaveAttribute('aria-selected', 'true')

        expect(screen.getByTestId('help-center-mock')).toBeInTheDocument()
        expect(screen.queryByTestId('comment-manager-mock')).not.toBeInTheDocument()
    })

    it('permite voltar para Avaliação após trocar para Fale conosco', () => {
        renderComponent()

        fireEvent.click(screen.getByRole('tab', { name: 'Fale conosco' }))
        expect(screen.getByTestId('help-center-mock')).toBeInTheDocument()

        fireEvent.click(screen.getByRole('tab', { name: 'Avaliação' }))

        const tabAvaliacao = screen.getByRole('tab', { name: 'Avaliação' })
        const tabFaleConosco = screen.getByRole('tab', { name: 'Fale conosco' })

        expect(tabAvaliacao).toHaveAttribute('aria-selected', 'true')
        expect(tabFaleConosco).toHaveAttribute('aria-selected', 'false')

        expect(screen.getByTestId('comment-manager-mock')).toBeInTheDocument()
        expect(screen.queryByTestId('help-center-mock')).not.toBeInTheDocument()
    })

    it('mantém apenas um painel ativo por vez em múltiplas trocas', () => {
        renderComponent()

        expect(screen.getByTestId('comment-manager-mock')).toBeInTheDocument()
        expect(screen.queryByTestId('help-center-mock')).not.toBeInTheDocument()

        fireEvent.click(screen.getByRole('tab', { name: 'Fale conosco' }))
        expect(screen.getByTestId('help-center-mock')).toBeInTheDocument()
        expect(screen.queryByTestId('comment-manager-mock')).not.toBeInTheDocument()

        fireEvent.click(screen.getByRole('tab', { name: 'Avaliação' }))
        expect(screen.getByTestId('comment-manager-mock')).toBeInTheDocument()
        expect(screen.queryByTestId('help-center-mock')).not.toBeInTheDocument()
    })
})
