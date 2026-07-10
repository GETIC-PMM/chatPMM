import React from 'react'
import { render, screen, fireEvent, act, waitFor } from '@testing-library/react'

import '@testing-library/jest-dom'
import ThumbnailImageMessage from '../../../components/image_usage/ThumbnailImageMessage'

jest.mock('uuid', () => ({
    v4: () => 'test-uuid'
}))

const mockImages = [
    'iVBORw0KGgoAAAANSUhEUgAAAAUA...',
    'iVBORw0KGgoAAAANSUhEUgAAAAUA...',
    'iVBORw0KGgoAAAANSUhEUgAAAAUA...'
]

describe('ThumbnailImageMessage', () => {
    // Teste de renderização inicial
    describe('Renderização inicial', () => {
        it('deve renderizar corretamente sem imagens', () => {
            render(<ThumbnailImageMessage images={[]} />)
            expect(screen.queryByRole('button')).not.toBeInTheDocument()
        })

        it('deve renderizar corretamente com imagens', () => {
            render(<ThumbnailImageMessage images={mockImages} />)
            const buttons = screen.getAllByRole('button')
            expect(buttons).toHaveLength(mockImages.length)
        })
    })

    describe('Renderização das imagens', () => {
        it('deve renderizar uma <img> por imagem informada', () => {
            render(<ThumbnailImageMessage images={mockImages} />)
            mockImages.forEach((_, index) => {
                const img = screen.getByAltText(`Thumbnail ${index}`)
                expect(img).toBeInTheDocument()
                expect(img).toHaveAttribute('src', expect.stringContaining('data:image/jpeg;base64'))
                expect(img).toHaveAttribute('loading', 'lazy')
            })
        })
    })

    describe('Modal de imagem', () => {
        it('deve abrir o modal ao clicar na imagem', async () => {
            render(<ThumbnailImageMessage images={mockImages} />)

            await waitFor(() => {
                expect(screen.getAllByRole('button')).toHaveLength(mockImages.length)
            })

            const firstImageButton = screen.getAllByRole('button')[0]

            act(() => {
                fireEvent.click(firstImageButton)
            })

            await waitFor(() => {
                const modal = document.querySelector('.MuiModal-root')
                expect(modal).toBeInTheDocument()
                expect(screen.getByAltText('Full size')).toBeInTheDocument()
            })
        })

        it('deve navegar entre as imagens no modal', () => {
            render(<ThumbnailImageMessage images={mockImages} />)

            const firstImageButton = screen.getAllByRole('button')[0]
            fireEvent.click(firstImageButton)

            const buttons = screen.getAllByRole('button')
            const nextButton = buttons[1] // ou screen.getByLabelText('next')
            const prevButton = buttons[0] // ou screen.getByLabelText('previous')

            fireEvent.click(nextButton)
            expect(screen.getByAltText('Full size')).toHaveAttribute('src', `data:image/jpeg;base64,${mockImages[1]}`)

            fireEvent.click(prevButton)
            expect(screen.getByAltText('Full size')).toHaveAttribute('src', `data:image/jpeg;base64,${mockImages[0]}`)
        })

        it('deve desabilitar botões de navegação apropriadamente', () => {
            render(<ThumbnailImageMessage images={mockImages} />)

            const firstImageButton = screen.getAllByRole('button')[0]
            fireEvent.click(firstImageButton)

            const buttons = screen.getAllByRole('button')
            const nextButton = buttons[1] // ou screen.getByLabelText('next')
            const prevButton = buttons[0] // ou screen.getByLabelText('previous')

            expect(prevButton).toBeDisabled()

            fireEvent.click(nextButton)
            fireEvent.click(nextButton)

            expect(nextButton).toBeDisabled()
        })

        it('deve fechar o modal ao clicar no botão fechar', () => {
            render(<ThumbnailImageMessage images={mockImages} />)
            const firstImageButton = screen.getAllByRole('button')[0]
            fireEvent.click(firstImageButton)

            const closeButton = screen.getByLabelText('Fechar modal')
            fireEvent.click(closeButton)

            expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
        })
    })

    describe('Tratamento de tipos de imagem', () => {
        it('deve renderizar corretamente imagens jpg', () => {
            const jpgImages = ['image1.jpg', 'image2.jpg']
            render(<ThumbnailImageMessage images={jpgImages} />)
            expect(screen.queryByRole('button')).not.toBeInTheDocument()
        })

        it('deve renderizar corretamente imagens base64', () => {
            render(<ThumbnailImageMessage images={mockImages} />)
            const buttons = screen.getAllByRole('button')
            expect(buttons.length).toBe(mockImages.length)
        })
    })
})
