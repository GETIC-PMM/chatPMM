import React, { createContext, useContext, useMemo, useState, useCallback } from 'react'

type OpenMap = Record<string, string[]>

interface CitationContextValue {
    openMap: OpenMap
    isOpen: (messageId: string, index: number, occurrenceId: string) => boolean
    toggle: (messageId: string, index: number, occurrenceId: string) => void
    open: (messageId: string, index: number, occurrenceId: string) => void
    close: (messageId: string, index?: number, occurrenceId?: string) => void
    resetForMessage: (messageId: string) => void
}

const CitationContext = createContext<CitationContextValue | undefined>(undefined)

export const CitationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const [openMap, setOpenMap] = useState<OpenMap>({})

    const createCompositeId = useCallback((index: number, occurrenceId: string) => {
        return `${index}-${occurrenceId}`
    }, [])

    const isOpen = useCallback(
        (messageId: string, index: number, occurrenceId: string) => {
            const arr = openMap[messageId]
            const compositeId = createCompositeId(index, occurrenceId)
            return !!arr && arr.includes(compositeId)
        },
        [openMap, createCompositeId]
    )

    const toggle = useCallback((messageId: string, index: number, occurrenceId: string) => {
        setOpenMap(prev => {
            const prevArr = prev[messageId] ?? []
            const set = new Set(prevArr)
            const compositeId = `${index}-${occurrenceId}`

            if (set.has(compositeId)) {
                set.delete(compositeId)
            } else {
                set.add(compositeId)
            }

            return { ...prev, [messageId]: Array.from(set) }
        })
    }, [])

    const open = useCallback((messageId: string, index: number, occurrenceId: string) => {
        setOpenMap(prev => {
            const set = new Set(prev[messageId] ?? [])
            const compositeId = `${index}-${occurrenceId}`
            set.add(compositeId)
            return { ...prev, [messageId]: Array.from(set) }
        })
    }, [])

    const close = useCallback((messageId: string, index?: number, occurrenceId?: string) => {
        setOpenMap(prev => {
            const existing = prev[messageId]
            if (!existing) return prev

            if (index === undefined) {
                const copy = { ...prev }
                delete copy[messageId]
                return copy
            }

            if (occurrenceId === undefined) {
                const filtered = existing.filter(id => !id.startsWith(`${index}-`))
                if (filtered.length === 0) {
                    const copy = { ...prev }
                    delete copy[messageId]
                    return copy
                }
                return { ...prev, [messageId]: filtered }
            }

            const compositeId = `${index}-${occurrenceId}`
            const set = new Set(existing)
            set.delete(compositeId)
            return { ...prev, [messageId]: Array.from(set) }
        })
    }, [])

    const resetForMessage = useCallback((messageId: string) => {
        setOpenMap(prev => {
            const copy = { ...prev }
            delete copy[messageId]
            return copy
        })
    }, [])

    const value = useMemo(
        () => ({ openMap, isOpen, toggle, open, close, resetForMessage }),
        [openMap, isOpen, toggle, open, close, resetForMessage]
    )

    return <CitationContext.Provider value={value}>{children}</CitationContext.Provider>
}

export const useCitation = () => {
    const ctx = useContext(CitationContext)
    if (!ctx) throw new Error('useCitation must be used within a CitationProvider')
    return ctx
}
