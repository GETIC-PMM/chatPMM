import { render, screen, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import ThumbnailImageInputBox from '../../../components/image_usage/ThumbnailImageInputBox' // Ajuste o caminho conforme necessário

describe('ThumbnailImageInputBox', () => {
    const mockOnRemoveImage = jest.fn()

    const images = ['image1base64string', 'image2base64string']

    beforeEach(() => {
        mockOnRemoveImage.mockClear()
    })

    it('should render the correct number of images', () => {
        render(
            <ThumbnailImageInputBox
                images={images}
                onRemoveImage={mockOnRemoveImage}
            />
        )

        const imageElements = screen.getAllByAltText(/Thumbnail/i)
        expect(imageElements).toHaveLength(images.length)
    })

    it('should call onRemoveImage with the correct index when the remove button is clicked', () => {
        render(
            <ThumbnailImageInputBox
                images={images}
                onRemoveImage={mockOnRemoveImage}
            />
        )

        const removeButtons = screen.getAllByRole('button')
        fireEvent.click(removeButtons[0])

        expect(mockOnRemoveImage).toHaveBeenCalledWith(0)

        fireEvent.click(removeButtons[1])

        expect(mockOnRemoveImage).toHaveBeenCalledWith(1)
    })

    it('should render an image with correct base64 source and alt text', () => {
        render(
            <ThumbnailImageInputBox
                images={images}
                onRemoveImage={mockOnRemoveImage}
            />
        )

        const imageElements = screen.getAllByAltText(/Thumbnail/i)
        expect(imageElements[0]).toHaveAttribute('src', 'data:image/jpeg;base64,image1base64string')
        expect(imageElements[1]).toHaveAttribute('src', 'data:image/jpeg;base64,image2base64string')
    })
})
