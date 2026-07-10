import React from 'react'
import { renderHook, act } from '@testing-library/react'
import { CitationProvider, useCitation } from 'src/context/CitationContext'

describe('CitationContext', () => {
    const wrapper = ({ children }: { children: React.ReactNode }) => <CitationProvider>{children}</CitationProvider>

    test('throws error if useCitation is used outside provider', () => {
        expect(() => renderHook(() => useCitation())).toThrowError('useCitation must be used within a CitationProvider')
    })

    test('should start with empty openMap', () => {
        const { result } = renderHook(() => useCitation(), { wrapper })
        expect(result.current.openMap).toEqual({})
    })

    test('should open an index for a message', () => {
        const { result } = renderHook(() => useCitation(), { wrapper })

        act(() => {
            result.current.open('msg-1', 0, 'occ-0')
        })

        expect(result.current.isOpen('msg-1', 0, 'occ-0')).toBe(true)
        expect(result.current.openMap['msg-1']).toEqual(['0-occ-0'])
    })

    test('should toggle an index (open and close)', () => {
        const { result } = renderHook(() => useCitation(), { wrapper })

        act(() => {
            result.current.toggle('msg-1', 1, 'occ-1')
        })
        expect(result.current.isOpen('msg-1', 1, 'occ-1')).toBe(true)

        act(() => {
            result.current.toggle('msg-1', 1, 'occ-1')
        })
        expect(result.current.isOpen('msg-1', 1, 'occ-1')).toBe(false)
    })

    test('should close a specific index', () => {
        const { result } = renderHook(() => useCitation(), { wrapper })

        act(() => {
            result.current.open('msg-1', 0, 'occ-0')
            result.current.open('msg-1', 1, 'occ-1')
        })

        expect(result.current.openMap['msg-1']).toEqual(['0-occ-0', '1-occ-1'])

        act(() => {
            result.current.close('msg-1', 0, 'occ-0')
        })

        expect(result.current.openMap['msg-1']).toEqual(['1-occ-1'])
        expect(result.current.isOpen('msg-1', 0, 'occ-0')).toBe(false)
    })

    test('should close all indexes for a message when no index is provided', () => {
        const { result } = renderHook(() => useCitation(), { wrapper })

        act(() => {
            result.current.open('msg-1', 0, 'occ-0')
            result.current.open('msg-1', 1, 'occ-1')
            result.current.close('msg-1') // fecha todos
        })

        expect(result.current.openMap['msg-1']).toBeUndefined()
    })

    test('should reset all indexes for a specific message', () => {
        const { result } = renderHook(() => useCitation(), { wrapper })

        act(() => {
            result.current.open('msg-1', 2, 'occ-2')
            result.current.resetForMessage('msg-1')
        })

        expect(result.current.openMap['msg-1']).toBeUndefined()
    })
})
