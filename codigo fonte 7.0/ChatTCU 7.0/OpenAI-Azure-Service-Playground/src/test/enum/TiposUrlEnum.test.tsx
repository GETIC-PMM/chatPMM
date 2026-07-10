import { getPrefixoUrl, getTipoURL, TipoUrlEnum } from '../../utils/enum/TiposUrlEnum'

describe('getTipoURL', () => {
    it('returns YOUTUBE for YouTube URLs', () => {
        expect(getTipoURL('https://www.youtube.com/watch?v=dQw4w9WgXcQ')).toBe(TipoUrlEnum.YOUTUBE)
        expect(getTipoURL('https://youtu.be/dQw4w9WgXcQ')).toBe(TipoUrlEnum.YOUTUBE)
    })

    it('returns INSTAGRAM for Instagram URLs', () => {
        expect(getTipoURL('https://www.instagram.com/p/xyz')).toBe(TipoUrlEnum.INSTAGRAM)
    })

    it('returns GENERAL_URL for general web URLs', () => {
        expect(getTipoURL('https://www.example.com')).toBe(TipoUrlEnum.GENERAL_URL)
        expect(getTipoURL('http://example.com')).toBe(TipoUrlEnum.GENERAL_URL)
    })

    it('returns INVALID for invalid URLs', () => {
        expect(getTipoURL('invalid-url')).toBe(TipoUrlEnum.INVALID)
        expect(getTipoURL('ftp://example.com')).toBe(TipoUrlEnum.INVALID)
    })
})

describe('getPrefixoUrl', () => {
    it('returns YouTube for YouTube URLs', () => {
        expect(getPrefixoUrl('https://www.youtube.com/watch?v=dQw4w9WgXcQ')).toBe('YouTube')
    })

    it('returns Instagram for Instagram URLs', () => {
        expect(getPrefixoUrl('https://www.instagram.com/p/xyz')).toBe('Instagram')
    })

    it('returns URL for general web URLs', () => {
        expect(getPrefixoUrl('https://www.example.com')).toBe('URL')
    })

    it('returns Link inválido for invalid URLs', () => {
        expect(getPrefixoUrl('invalid-url')).toBe('Link inválido')
    })
})
