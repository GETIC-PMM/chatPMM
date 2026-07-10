import React from 'react'
import { render, waitFor } from '@testing-library/react'
import InputImage from '../../../components/image_usage/InputImage'
import * as resizeImageModule from '../../../components/image_usage/ResizeImage'
jest.mock('../../../components/image_usage/ResizeImage', () => ({
    resizeImage: jest.fn()
}))
jest.mock('../../../components/image_usage/InputImage', () => {
    const originalModule = jest.requireActual('../../../components/image_usage/InputImage')
    return {
        __esModule: true,
        ...originalModule,
        resizeImage: jest.fn()
    }
})

jest.mock('../../../components/image_usage/InputImage')

describe('InputImage Component', () => {
    const mockedResizeImage = resizeImageModule.resizeImage as jest.MockedFunction<typeof resizeImageModule.resizeImage>

    afterEach(() => {
        jest.clearAllMocks()
    })

    it('deve chamar onImagesConverted com um array vazio quando nenhuma imagem for fornecida', async () => {
        const onImagesConverted = jest.fn()

        render(
            <InputImage
                images={[]}
                onImagesConverted={onImagesConverted}
                setBase64Images={jest.fn()}
                disabled={false}
            />
        )

        await waitFor(() => {
            expect(onImagesConverted).toHaveBeenCalledWith([])
        })
    })

    it('deve chamar onImagesConverted com as imagens convertidas em base64 quando imagens são fornecidas', async () => {
        const onImagesConverted = jest.fn()

        const file1 = new File(['dummy content'], 'image1.png', { type: 'image/png' })

        mockedResizeImage.mockResolvedValueOnce('base64string1')

        render(
            <InputImage
                images={[file1]}
                onImagesConverted={onImagesConverted}
                setBase64Images={jest.fn()}
                disabled={false}
            />
        )

        await waitFor(() => {
            expect(mockedResizeImage).toHaveBeenCalledTimes(1)
            expect(mockedResizeImage).toHaveBeenNthCalledWith(1, file1, 512)
            expect(onImagesConverted).toHaveBeenCalledWith(['base64string1'])
        })
    })

    // it('deve lidar com erros na função resizeImage de forma apropriada', async () => {
    //     const onImagesConverted = jest.fn()
    //
    //     const file = new File(['dummy content'], 'image.png', { type: 'image/png' })
    //
    //     mockedResizeImage.mockRejectedValueOnce('Error resizing image')
    //
    //     const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})
    //
    //     render(
    //         <InputImage
    //             images={[file]}
    //             onImagesConverted={onImagesConverted}
    //             setBase64Images={jest.fn()}
    //             disabled={false}
    //         />
    //     )
    //
    //     await waitFor(() => {
    //         expect(onImagesConverted).not.toHaveBeenCalled()
    //     })
    //
    //     consoleErrorSpy.mockRestore()
    // })
})
