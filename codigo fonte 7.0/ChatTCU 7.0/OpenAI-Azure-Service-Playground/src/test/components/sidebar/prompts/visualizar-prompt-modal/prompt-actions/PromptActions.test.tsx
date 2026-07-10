import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import PromptActions from 'src/components/sidebar/prompts/visualizar-prompt-modal/prompt-actions/PromptActions'
import { IPrompt } from 'src/infrastructure/utils/types'
import { IUserInfo } from 'src/hooks/useUserInfo'

jest.mock('src/locales/intlHelper', () => ({
    formatMessage: jest.fn((key: string) => key)
}))

describe('PromptActions', () => {
    const mockOnEdit = jest.fn()
    const mockOnCloneForEdit = jest.fn()
    const mockOnCopy = jest.fn()
    const mockOnFavoritar = jest.fn()

    const mockPrompt: IPrompt = {
        id: '1',
        authorId: 'testuser',
        isFavorito: false
    } as IPrompt

    const mockProfile: IUserInfo = {
        login: 'testuser@example.com'
    } as IUserInfo

    beforeEach(() => {
        jest.clearAllMocks()
        jest.useFakeTimers()
    })

    afterEach(() => {
        jest.runOnlyPendingTimers()
        jest.useRealTimers()
    })

    it('should render without crashing', () => {
        render(
            <PromptActions
                prompt={mockPrompt}
                profile={mockProfile}
            />
        )
        expect(screen.getByRole('button', { name: 'Favoritar' })).toBeInTheDocument()
    })

    it('should show edit button when user is the author', () => {
        render(
            <PromptActions
                onEdit={mockOnEdit}
                prompt={mockPrompt}
                profile={mockProfile}
            />
        )
        expect(screen.getByRole('button', { name: 'Editar' })).toBeInTheDocument()
    })

    it('should not show edit button when user is not the author', () => {
        render(
            <PromptActions
                onEdit={mockOnEdit}
                prompt={mockPrompt}
                profile={{ login: 'other@example.com' } as IUserInfo}
            />
        )
        expect(screen.queryByRole('button', { name: 'Editar' })).not.toBeInTheDocument()
    })

    it('should call onEdit when edit button is clicked', () => {
        render(
            <PromptActions
                onEdit={mockOnEdit}
                prompt={mockPrompt}
                profile={mockProfile}
            />
        )

        fireEvent.click(screen.getByRole('button', { name: 'Editar' }))
        expect(mockOnEdit).toHaveBeenCalledTimes(1)
    })

    it('should show clone button when onCloneForEdit is provided', () => {
        render(
            <PromptActions
                onCloneForEdit={mockOnCloneForEdit}
                prompt={mockPrompt}
                profile={mockProfile}
            />
        )

        expect(screen.getByRole('button', { name: 'Clonar e Editar' })).toBeInTheDocument()
    })

    it('should disable clone button when isCloning is true', () => {
        render(
            <PromptActions
                onCloneForEdit={mockOnCloneForEdit}
                isCloning
                prompt={mockPrompt}
                profile={mockProfile}
            />
        )

        expect(screen.getByRole('button', { name: 'Clonar e Editar' })).toBeDisabled()
    })

    it('should show copy icon initially', () => {
        render(
            <PromptActions
                onCopy={mockOnCopy}
                prompt={mockPrompt}
                profile={mockProfile}
            />
        )

        const copyButton = screen.getByRole('button', { name: 'Copiar' })
        expect(copyButton.querySelector('.icon-copy')).toBeInTheDocument()
    })

    it('should show check icon after clicking copy', async () => {
        render(
            <PromptActions
                onCopy={mockOnCopy}
                prompt={mockPrompt}
                profile={mockProfile}
            />
        )

        const copyButton = screen.getByRole('button', { name: 'Copiar' })
        fireEvent.click(copyButton)

        expect(mockOnCopy).toHaveBeenCalledTimes(1)

        await waitFor(() => {
            expect(copyButton.querySelector('.icon-check')).toBeInTheDocument()
        })
    })

    it('should show filled star icon when prompt is favorite', () => {
        render(
            <PromptActions
                onFavoritar={mockOnFavoritar}
                prompt={{ ...mockPrompt, isFavorito: true }}
                profile={mockProfile}
            />
        )

        expect(screen.getByRole('button', { name: 'Favoritar' }).querySelector('.icon-star-filled')).toBeInTheDocument()
    })

    it('should call onFavoritar when favorite button is clicked', () => {
        render(
            <PromptActions
                onFavoritar={mockOnFavoritar}
                prompt={mockPrompt}
                profile={mockProfile}
            />
        )

        fireEvent.click(screen.getByRole('button', { name: 'Favoritar' }))
        expect(mockOnFavoritar).toHaveBeenCalledTimes(1)
    })

    it('should render without profile', () => {
        render(<PromptActions prompt={mockPrompt} />)
        expect(screen.queryByRole('button', { name: 'Editar' })).not.toBeInTheDocument()
    })
})
