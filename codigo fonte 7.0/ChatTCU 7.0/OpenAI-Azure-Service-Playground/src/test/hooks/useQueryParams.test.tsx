import { renderHook } from '@testing-library/react'
import useQueryParams from 'src/hooks/useQueryParams'

describe('useQueryParams', () => {
    const originalLocation = globalThis.location

    beforeEach(() => {
        delete (globalThis as any).location
        globalThis.location = { ...originalLocation }
    })

    afterEach(() => {
        globalThis.location = originalLocation
    })

    it('should parse query parameters from URL', () => {
        globalThis.location.href = 'http://localhost:3000?name=John&age=30'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.get('name')).toBe('John')
        expect(result.current.get('age')).toBe('30')
    })

    it('should return undefined for non-existent query parameter', () => {
        globalThis.location.href = 'http://localhost:3000?name=John'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.get('nonExistent')).toBeUndefined()
    })

    it('should handle URL with no query parameters', () => {
        globalThis.location.href = 'http://localhost:3000'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.get('anyKey')).toBeUndefined()
    })

    it('should extract tkn token when key is "tkn"', () => {
        globalThis.location.href = 'http://localhost:3000?tkn=abc123'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.getTknPortal()).toBe('abc123')
        expect(result.current.get('tkn')).toBe('abc123')
    })

    it('should extract tkn token when key is "/ServletTcuLoginIntegrado?tkn"', () => {
        globalThis.location.href = 'http://localhost:3000?/ServletTcuLoginIntegrado?tkn=xyz789'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.getTknPortal()).toBe('xyz789')
    })

    it('should return undefined for getTknPortal when no token present', () => {
        globalThis.location.href = 'http://localhost:3000?name=John'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.getTknPortal()).toBeUndefined()
    })

    it('should handle multiple query parameters including tkn', () => {
        globalThis.location.href = 'http://localhost:3000?name=John&tkn=token123&age=25'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.get('name')).toBe('John')
        expect(result.current.get('age')).toBe('25')
        expect(result.current.get('tkn')).toBe('token123')
        expect(result.current.getTknPortal()).toBe('token123')
    })

    it('should handle encoded query parameters', () => {
        globalThis.location.href = 'http://localhost:3000?email=test%40example.com&message=hello%20world'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.get('email')).toBe('test@example.com')
        expect(result.current.get('message')).toBe('hello world')
    })

    it('should handle empty query parameter values', () => {
        globalThis.location.href = 'http://localhost:3000?key1=&key2=value'

        const { result } = renderHook(() => useQueryParams())

        expect(result.current.get('key1')).toBe('')
        expect(result.current.get('key2')).toBe('value')
    })
})
