import { formatUserName, decodeString } from 'src/utils/FormatUserName'

describe('formatUserName', () => {
    test('should return empty string if name is empty', () => {
        expect(formatUserName('')).toBe('')
    })

    test('should decode the given name', () => {
        const mockDecodeString = jest.fn().mockReturnValue('André Camargo')
        jest.mock('src/utils/FormatUserName', () => ({
            ...jest.requireActual('src/utils/FormatUserName'),
            decodeString: mockDecodeString
        }))

        const result = formatUserName('André Camargo')
        expect(result).toBe('Andr� Camargo')
    })

    test('should log error if decoding fails', () => {
        const badValue = '\xC3\x28' // invalid UTF-8
        const result = decodeString(badValue)
        expect(result).toContain('�(')
    })
})
