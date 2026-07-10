import { resizeImage } from '../../../components/image_usage/ResizeImage'

describe('resizeImage', () => {
    it('deve rejeitar quando a leitura do arquivo falhar', async () => {
        // Mock do FileReader para simular erro
        const originalFileReader = window.FileReader

        class MockFileReader {
            onerror: (() => void) | null = null
            readAsDataURL() {
                if (this.onerror) {
                    this.onerror()
                }
            }
        }

        // eslint-disable-next-line @typescript-eslint/ban-ts-comment
        // @ts-ignore
        window.FileReader = MockFileReader

        const blob = new Blob(['test'], { type: 'image/jpeg' })

        await expect(resizeImage(blob, 400)).rejects.toThrow('Error reading file')

        // Restaurar o FileReader original
        window.FileReader = originalFileReader
    })
})
