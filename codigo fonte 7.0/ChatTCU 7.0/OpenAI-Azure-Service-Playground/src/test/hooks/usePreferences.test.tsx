/* eslint-disable @typescript-eslint/no-extra-semi */
import { renderHook, act, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'

import * as api from '../../infrastructure/api'
import { UserPreferences } from '../../infrastructure/utils/types'
import { usePreferences } from '../../hooks/usePreferences'

jest.mock('../../infrastructure/api')

const mockGetUserPreferences = api.getUserPreferences as jest.MockedFunction<typeof api.getUserPreferences>
const mockUpdateUserPreferences = api.updateUserPreferences as jest.MockedFunction<typeof api.updateUserPreferences>

const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

const mockPreferences: UserPreferences = {
    user_id: 'test-user',
    theme: 'light',
    language: 'pt-BR',
    notifications: true,
    llm_padrao: 'gpt-4o',
    prompt_sistema: null,
    temperature: 0.0,
    trechos_contextualizacao: 15,
    created_at: '2023-01-01T00:00:00.000Z',
    updated_at: '2023-01-01T00:00:00.000Z'
}

const createWrapper = () => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: {
                retry: false,
                cacheTime: 0,
                staleTime: 0,
                refetchOnMount: true,
                refetchOnWindowFocus: false,
                refetchOnReconnect: false
            },
            mutations: {
                retry: false,
                cacheTime: 0
            }
        },
        logger: {
            log: () => {},
            warn: () => {},
            error: () => {}
        }
    })

    return ({ children }: { children: React.ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )
}

describe('usePreferences com React Query', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        consoleErrorSpy.mockClear()
    })

    it('deve inicializar e carregar preferências com sucesso', async () => {
        mockGetUserPreferences.mockResolvedValue(mockPreferences)

        const { result } = renderHook(() => usePreferences(), {
            wrapper: createWrapper()
        })

        expect(result.current.preferences).toEqual({
            user_id: 'unknown',
            theme: 'light',
            language: 'pt-BR',
            notifications: true,
            prompt_sistema: null,
            temperature: 0.0,
            trechos_contextualizacao: 15,
            llm_padrao: 'GPT-4o'
        })
        expect(result.current.isLoading).toBe(true)
        expect(result.current.language).toBe('pt-BR') // Fallback
        expect(result.current.notifications).toBe(true) // Fallback

        await waitFor(() => {
            expect(result.current.isLoading).toBe(false)
            expect(result.current.preferences).toEqual(mockPreferences)
        })

        expect(mockGetUserPreferences).toHaveBeenCalledTimes(1)
    })

    it('deve usar preferências padrão em caso de erro na API', async () => {
        const apiError = new Error('Erro na API')
        mockGetUserPreferences.mockRejectedValue(apiError)

        const { result } = renderHook(() => usePreferences(), {
            wrapper: createWrapper()
        })

        await waitFor(
            () => {
                expect(result.current.isLoading).toBe(false)
            },
            { timeout: 5000 }
        )

        expect(result.current.preferences).toBeDefined()
        expect(result.current.language).toBe('pt-BR')
        expect(result.current.notifications).toBe(true)

        if (result.current.preferences) {
            expect(result.current.preferences.user_id).toBe('unknown')
            expect(result.current.preferences.theme).toBe('light')
        }
    })

    it('deve fazer optimistic update e propagar erro em falha', async () => {
        const apiError = new Error('Erro ao salvar')

        mockGetUserPreferences.mockResolvedValue(mockPreferences)
        mockUpdateUserPreferences.mockRejectedValue(apiError)

        const { result } = renderHook(() => usePreferences(), {
            wrapper: createWrapper()
        })

        await waitFor(() => expect(result.current.isLoading).toBe(false))

        const prefsAntes = result.current.preferences

        await act(async () => {
            try {
                await result.current.updatePreferences({
                    llm_padrao: 'GPT-4o',
                    notifications: undefined,
                    prompt_sistema: undefined,
                    temperature: undefined,
                    trechos_contextualizacao: undefined,
                    language: 'en-US'
                })
            } catch (error) {
                expect(error).toEqual(
                    expect.objectContaining({
                        message: expect.stringContaining('Erro ao salvar')
                    })
                )
            }
        })

        expect(result.current.preferences).toEqual(prefsAntes)
    })

    it('deve invalidar cache quando solicitado', async () => {
        mockGetUserPreferences.mockResolvedValue(mockPreferences)

        const { result } = renderHook(() => usePreferences(), {
            wrapper: createWrapper()
        })

        await waitFor(() => expect(result.current.isLoading).toBe(false))

        act(() => {
            result.current.invalidateCache()
        })

        await waitFor(() => {
            expect(mockGetUserPreferences).toHaveBeenCalledTimes(2)
        })
    })

    it('deve retornar helpers language e notifications corretamente', async () => {
        mockGetUserPreferences.mockResolvedValue(mockPreferences)

        const { result } = renderHook(() => usePreferences(), {
            wrapper: createWrapper()
        })

        await waitFor(() => {
            expect(result.current.isLoading).toBe(false)
            expect(result.current.language).toBe('pt-BR')
            expect(result.current.notifications).toBe(true)
        })
    })

    it('deve usar fallbacks quando preferences é null', () => {
        mockGetUserPreferences.mockImplementation(() => new Promise(() => {}))

        const { result } = renderHook(() => usePreferences(), {
            wrapper: createWrapper()
        })

        expect(result.current.language).toBe('pt-BR')
        expect(result.current.notifications).toBe(true)
        expect(result.current.preferences).toEqual({
            user_id: 'unknown',
            theme: 'light',
            language: 'pt-BR',
            notifications: true,
            prompt_sistema: null,
            temperature: 0.0,
            trechos_contextualizacao: 15,
            llm_padrao: 'GPT-4o'
        })
    })
})
