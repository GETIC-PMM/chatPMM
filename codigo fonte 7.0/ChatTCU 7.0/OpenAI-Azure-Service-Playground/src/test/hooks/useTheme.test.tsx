/* eslint-disable @typescript-eslint/no-extra-semi */
import { renderHook, act, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactNode } from 'react'

import * as api from '../../infrastructure/api'
import { useTheme } from '../../hooks/useTheme'

jest.mock('../../infrastructure/api')

const mockGetUserPreferences = api.getUserPreferences as jest.MockedFunction<typeof api.getUserPreferences>
const mockUpdateUserPreferences = api.updateUserPreferences as jest.MockedFunction<typeof api.updateUserPreferences>

const consoleLogSpy = jest.spyOn(console, 'log').mockImplementation(() => {})
const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {})

const localStorageMock = {
    getItem: jest.fn(),
    setItem: jest.fn(),
    removeItem: jest.fn(),
    clear: jest.fn()
}
Object.defineProperty(window, 'localStorage', {
    value: localStorageMock
})

const createWrapper = () => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: {
                retry: false,
                cacheTime: 0
            },
            mutations: {
                retry: false
            }
        }
    })

    return ({ children }: { children: ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )
}

describe('useTheme', () => {
    beforeEach(() => {
        jest.clearAllMocks()
        consoleLogSpy.mockClear()
        consoleErrorSpy.mockClear()
        localStorageMock.getItem.mockReturnValue(null)
    })

    describe('Estado inicial', () => {
        it('deve inicializar com valores padrão baseados no localStorage', () => {
            localStorageMock.getItem.mockReturnValue('dark')
            mockGetUserPreferences.mockImplementation(() => new Promise(() => {}))

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            expect(result.current.darkMode).toBe(true) // Baseado no localStorage
            expect(result.current.isLoading).toBe(true)
            expect(typeof result.current.setTheme).toBe('function')
            expect(typeof result.current.toggleTheme).toBe('function')
        })

        it('deve carregar tema claro da API e sincronizar', async () => {
            localStorageMock.getItem.mockReturnValue(null)
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
                expect(result.current.darkMode).toBe(false)
            })

            expect(mockGetUserPreferences).toHaveBeenCalledTimes(1)
            expect(localStorageMock.setItem).toHaveBeenCalledWith('app-theme', 'light')
        })

        it('deve carregar tema escuro da API e sincronizar', async () => {
            localStorageMock.getItem.mockReturnValue(null)
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'dark',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
                expect(result.current.darkMode).toBe(true)
            })

            expect(localStorageMock.setItem).toHaveBeenCalledWith('app-theme', 'dark')
        })

        it('deve usar localStorage como fallback em caso de erro na API', async () => {
            localStorageMock.getItem.mockReturnValue('dark')
            const apiError = new Error('Erro na API')
            mockGetUserPreferences.mockRejectedValue(apiError)

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(
                () => {
                    expect(result.current.darkMode).toBe(true)
                },
                { timeout: 2000 }
            )

            await waitFor(
                () => {
                    expect(result.current.isLoading).toBe(false)
                },
                { timeout: 10000 }
            )
        })
    })

    describe('setTheme', () => {
        it('deve alterar para tema escuro e salvar na API', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            mockUpdateUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'dark',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await act(async () => {
                await result.current.setTheme(true)
            })

            expect(result.current.darkMode).toBe(true)
            expect(mockUpdateUserPreferences).toHaveBeenCalledWith({ theme: 'dark' })
            expect(localStorageMock.setItem).toHaveBeenCalledWith('app-theme', 'dark')
        })

        it('deve alterar para tema claro e salvar na API', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'dark',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            mockUpdateUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await waitFor(() => {
                expect(result.current.darkMode).toBe(true)
            })

            await act(async () => {
                await result.current.setTheme(false)
            })

            expect(result.current.darkMode).toBe(false)
            expect(mockUpdateUserPreferences).toHaveBeenCalledWith({ theme: 'light' })
            expect(localStorageMock.setItem).toHaveBeenCalledWith('app-theme', 'light')
        })

        it('deve reverter estado local em caso de erro na API', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const apiError = new Error('Erro ao salvar')
            mockUpdateUserPreferences.mockRejectedValue(apiError)

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await waitFor(() => {
                expect(result.current.darkMode).toBe(false)
            })

            await act(async () => {
                await result.current.setTheme(true)
            })

            expect(result.current.darkMode).toBe(false) // Revertido
            expect(consoleErrorSpy).toHaveBeenCalledWith('Erro ao salvar tema:', apiError)
            expect(localStorageMock.setItem).toHaveBeenLastCalledWith('app-theme', 'light') // Revertido
        })

        it('deve manter estabilidade da função setTheme entre renders', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result, rerender } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            const setThemeRef1 = result.current.setTheme

            rerender()

            const setThemeRef2 = result.current.setTheme

            expect(setThemeRef1).toBe(setThemeRef2)
        })
    })

    describe('toggleTheme', () => {
        it('deve alternar de claro para escuro', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            mockUpdateUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'dark',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await waitFor(() => {
                expect(result.current.darkMode).toBe(false)
            })

            await act(async () => {
                result.current.toggleTheme()
            })

            expect(result.current.darkMode).toBe(true)
            expect(mockUpdateUserPreferences).toHaveBeenCalledWith({ theme: 'dark' })
        })

        it('deve alternar de escuro para claro', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'dark',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            mockUpdateUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await waitFor(() => {
                expect(result.current.darkMode).toBe(true)
            })

            await act(async () => {
                result.current.toggleTheme()
            })

            expect(result.current.darkMode).toBe(false)
            expect(mockUpdateUserPreferences).toHaveBeenCalledWith({ theme: 'light' })
        })

        it('deve manter estabilidade da função toggleTheme', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result, rerender } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            const toggleThemeRef1 = result.current.toggleTheme

            rerender()

            const toggleThemeRef2 = result.current.toggleTheme

            expect(toggleThemeRef1).toBe(toggleThemeRef2)
        })
    })

    describe('Cleanup e Memory Leaks', () => {
        it('deve cancelar operações quando componente é desmontado', async () => {
            let resolvePromise: (value: any) => void = () => {}

            mockGetUserPreferences.mockImplementation(() => {
                return new Promise(resolve => {
                    resolvePromise = resolve
                })
            })

            const { result, unmount } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            expect(result.current.isLoading).toBe(true)

            unmount()

            act(() => {
                resolvePromise({
                    user_id: 'test-user',
                    theme: 'dark',
                    language: 'pt-BR',
                    notifications: true,
                    prompt_sistema: null,
                    temperature: 0.0,
                    trechos_contextualizacao: 15
                })
            })
        })

        it('deve cancelar operações de erro quando componente é desmontado', async () => {
            let rejectPromise: (error: any) => void = () => {}

            mockGetUserPreferences.mockImplementation(() => {
                return new Promise((_, reject) => {
                    rejectPromise = reject
                })
            })

            const { result, unmount } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            expect(result.current.isLoading).toBe(true)

            unmount()

            act(() => {
                rejectPromise(new Error('Erro simulado'))
            })
        })
    })

    describe('Múltiplas operações', () => {
        it('deve lidar com múltiplas chamadas setTheme em sequência', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            mockUpdateUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'dark',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            await act(async () => {
                await Promise.all([
                    result.current.setTheme(true),
                    result.current.setTheme(false),
                    result.current.setTheme(true)
                ])
            })

            expect(result.current.darkMode).toBe(true)
        })

        it('deve lidar com mix de setTheme e toggleTheme', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            mockUpdateUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'dark',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
                expect(result.current.darkMode).toBe(false)
            })

            await act(async () => {
                result.current.toggleTheme()
            })

            await act(async () => {
                await result.current.setTheme(false)
            })

            expect(result.current.darkMode).toBe(false)
        })
    })

    describe('Edge Cases', () => {
        it('deve lidar com tema inválido da API', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'invalid-theme' as any,
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
                expect(result.current.darkMode).toBe(false)
            })
        })

        it('deve lidar com preferências null da API usando defaults', async () => {
            mockGetUserPreferences.mockRejectedValue(new Error('Not found'))
            localStorageMock.getItem.mockReturnValue('light')

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(
                () => {
                    expect(result.current.darkMode).toBe(false)
                },
                { timeout: 2000 }
            )

            await waitFor(
                () => {
                    expect(result.current.isLoading).toBe(false)
                },
                { timeout: 10000 }
            )
        })
    })

    describe('Integração completa', () => {
        it('deve realizar fluxo completo: carregar -> alterar -> toggle', async () => {
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'light',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            mockUpdateUserPreferences
                .mockResolvedValueOnce({
                    user_id: 'test-user',
                    theme: 'dark',
                    language: 'pt-BR',
                    notifications: true,
                    prompt_sistema: null,
                    temperature: 0.0,
                    trechos_contextualizacao: 15
                })
                .mockResolvedValueOnce({
                    user_id: 'test-user',
                    theme: 'light',
                    language: 'pt-BR',
                    notifications: true,
                    prompt_sistema: null,
                    temperature: 0.0,
                    trechos_contextualizacao: 15
                })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
                expect(result.current.darkMode).toBe(false)
            })

            await act(async () => {
                await result.current.setTheme(true)
            })

            expect(result.current.darkMode).toBe(true)

            await act(async () => {
                result.current.toggleTheme()
            })

            expect(result.current.darkMode).toBe(false)

            expect(mockGetUserPreferences).toHaveBeenCalledTimes(1)
            expect(mockUpdateUserPreferences).toHaveBeenCalledTimes(2)
            expect(mockUpdateUserPreferences).toHaveBeenNthCalledWith(1, { theme: 'dark' })
            expect(mockUpdateUserPreferences).toHaveBeenNthCalledWith(2, { theme: 'light' })
        })
    })

    describe('LocalStorage integration', () => {
        it('deve usar localStorage como estado inicial quando disponível', () => {
            localStorageMock.getItem.mockReturnValue('dark')
            mockGetUserPreferences.mockImplementation(() => new Promise(() => {})) // Never resolves

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            expect(result.current.darkMode).toBe(true)
            expect(localStorageMock.getItem).toHaveBeenCalledWith('app-theme')
        })

        it('deve sincronizar localStorage com preferências da API', async () => {
            localStorageMock.getItem.mockReturnValue('light')
            mockGetUserPreferences.mockResolvedValue({
                user_id: 'test-user',
                theme: 'dark',
                language: 'pt-BR',
                notifications: true,
                prompt_sistema: null,
                temperature: 0.0,
                trechos_contextualizacao: 15
            })

            const { result } = renderHook(() => useTheme(), {
                wrapper: createWrapper()
            })

            expect(result.current.darkMode).toBe(false)

            await waitFor(() => {
                expect(result.current.darkMode).toBe(true)
            })

            expect(localStorageMock.setItem).toHaveBeenCalledWith('app-theme', 'dark')
        })
    })
})
