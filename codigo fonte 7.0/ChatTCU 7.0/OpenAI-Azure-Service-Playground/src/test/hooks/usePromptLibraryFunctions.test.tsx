import { renderHook, waitFor, act } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { usePromptsLibraryFunctions } from 'src/hooks/usePromptLibraryFunctions'
import * as api from 'src/infrastructure/api'
import { useAlert } from 'src/context/AlertContext'
import { usePromptUIContext } from 'src/context/PromptUIContext'

jest.mock('src/infrastructure/api')
jest.mock('src/context/AlertContext')
jest.mock('src/context/PromptUIContext')

const mockApi = api as jest.Mocked<typeof api>
const mockUseAlert = useAlert as jest.MockedFunction<typeof useAlert>
const mockUsePromptUIContext = usePromptUIContext as jest.MockedFunction<typeof usePromptUIContext>

const createWrapper = () => {
    const queryClient = new QueryClient({
        defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false }
        }
    })
    return ({ children }: { children: React.ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )
}

const mockPromptApiData = {
    id: '1',
    titulo: 'Test Prompt',
    descricao: 'Test Description',
    conteudo: 'Test Content',
    categoria: 'Test Category',
    publico: true,
    autor_nome: 'Test Author',
    autor_id: 'author-1',
    data_criacao: '2023-01-01',
    contador_uso: 5,
    tags: ['tag1', 'tag2'],
    isFavorito: false
}

const mockPromptResponse = {
    prompts: [mockPromptApiData],
    total: 1
}

describe('usePromptsLibraryFunctions', () => {
    const mockHandleAlert = jest.fn()
    const mockSetOpenCreatePromptModal = jest.fn()
    const mockSetPromptModalText = jest.fn()

    beforeEach(() => {
        jest.clearAllMocks()
        mockUseAlert.mockReturnValue({ handleAlert: mockHandleAlert } as any)
        mockUsePromptUIContext.mockReturnValue({
            setOpenCreatePromptModal: mockSetOpenCreatePromptModal,
            setPromptModalText: mockSetPromptModalText
        } as any)
    })

    describe('fetching prompts', () => {
        it('should fetch my prompts successfully', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue(mockPromptResponse)
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.myPrompts).toHaveLength(1)
            expect(result.current.myPrompts[0].title).toBe('Test Prompt')
            expect(result.current.myPromptsCount).toBe(1)
        })

        it('should fetch public prompts successfully', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue(mockPromptResponse)

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.publicPrompts).toHaveLength(1)
            expect(result.current.publicPromptsCount).toBe(1)
        })

        it('should update filters when searchText changes', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })

            const { rerender } = renderHook(({ searchText }) => usePromptsLibraryFunctions(searchText), {
                wrapper: createWrapper(),
                initialProps: { searchText: '' }
            })

            rerender({ searchText: 'new search' })

            await waitFor(() => {
                expect(mockApi.listarMeusPrompts).toHaveBeenCalledWith(expect.objectContaining({ query: 'new search' }))
            })
        })
    })

    describe('reordering prompts with favorites', () => {
        it('should reorder prompts with favorites first', async () => {
            const promptsWithFavorites = {
                prompts: [
                    { ...mockPromptApiData, id: '1', isFavorito: false },
                    { ...mockPromptApiData, id: '2', isFavorito: true },
                    { ...mockPromptApiData, id: '3', isFavorito: false }
                ],
                total: 3
            }

            mockApi.listarMeusPrompts.mockResolvedValue(promptsWithFavorites)
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(
                () => {
                    expect(result.current.isLoading).toBe(false)
                },
                { timeout: 10000 }
            )

            expect(result.current.myPrompts[0].id).toBe('2')
            expect(result.current.myPrompts[0].isFavorito).toBe(true)
        }, 15000)
    })

    describe('createPrompt', () => {
        it('should create a prompt successfully', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.criarPrompt.mockResolvedValue({} as any)

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            const promptData = {
                title: 'New Prompt',
                description: 'Description',
                content: 'Content',
                category: 'Category',
                isPublic: true,
                tags: []
            }

            act(() => {
                result.current.createPrompt(promptData)
            })

            await waitFor(() => {
                expect(mockApi.criarPrompt).toHaveBeenCalledWith(promptData)
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Prompt salvo')
                expect(mockSetOpenCreatePromptModal).toHaveBeenCalledWith(false)
            })
        })

        it('should handle create prompt error', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.criarPrompt.mockRejectedValue(new Error('API Error'))

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.createPrompt({} as any)
            })

            await waitFor(() => {
                expect(mockHandleAlert).toHaveBeenCalledWith('error', 'Erro ao criar prompt')
            })
        })
    })

    describe('editPrompt', () => {
        it('should edit a prompt successfully', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.atualizarPrompt.mockResolvedValue({} as any)

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            const updateData = { id: '1', titulo: 'Updated' }

            act(() => {
                result.current.editPrompt(updateData as any)
            })

            await waitFor(() => {
                expect(mockApi.atualizarPrompt).toHaveBeenCalledWith(updateData)
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Prompt atualizado')
            })
        })
    })

    describe('deletePrompt', () => {
        it('should delete a single prompt successfully', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.excluirPrompt.mockResolvedValue({} as any)

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.deletePrompt('1')
            })

            await waitFor(() => {
                expect(mockApi.excluirPrompt).toHaveBeenCalledWith('1')
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Prompt excluído ')
            })
        })

        it('should delete multiple prompts successfully', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.excluirPrompt.mockResolvedValue({} as any)

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.deleteMultiplePrompts(['1', '2', '3'])
            })

            await waitFor(() => {
                expect(mockApi.excluirPrompt).toHaveBeenCalledTimes(3)
                expect(mockHandleAlert).toHaveBeenCalledWith('success', '3 prompts excluídos')
            })
        })
    })

    describe('toggleFavorite', () => {
        it('should favorite a prompt', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue(mockPromptResponse)
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.favoritarDesfavoritarPrompt.mockResolvedValue({} as any)

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.toggleFavorite('1', false)
            })

            await waitFor(() => {
                expect(mockApi.favoritarDesfavoritarPrompt).toHaveBeenCalledWith('1', true)
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Prompt favoritado')
            })
        })

        it('should unfavorite a prompt', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue(mockPromptResponse)
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.favoritarDesfavoritarPrompt.mockResolvedValue({} as any)

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.toggleFavorite('1', true)
            })

            await waitFor(() => {
                expect(mockApi.favoritarDesfavoritarPrompt).toHaveBeenCalledWith('1', false)
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Prompt removido dos favoritos!')
            })
        })
    })

    describe('clonarPrompt', () => {
        it('should clone a prompt successfully', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.clonarPrompt.mockResolvedValue({} as any)

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.clonarPrompt('1')
            })

            await waitFor(() => {
                expect(mockApi.clonarPrompt).toHaveBeenCalledWith('1')
                expect(mockHandleAlert).toHaveBeenCalledWith('success', 'Prompt clonado ')
            })
        })
    })

    describe('modal handlers', () => {
        it('should open create modal', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.handleOpenCreateModal()
            })

            expect(mockSetOpenCreatePromptModal).toHaveBeenCalledWith(true)
            expect(mockSetPromptModalText).toHaveBeenCalledWith('')
        })

        it('should open edit modal', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.handleOpenEditModal()
            })

            expect(result.current.openModalEditPrompt).toBe(true)
        })

        it('should open visualizar modal', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({ prompts: [], total: 0 })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            act(() => {
                result.current.handleOpenVisualizartModal()
            })

            expect(result.current.openModalVisualizarPrompt).toBe(true)
        })
    })

    describe('infinite scrolling', () => {
        it('should fetch next page of my prompts', async () => {
            mockApi.listarMeusPrompts.mockResolvedValue({
                prompts: [mockPromptApiData],
                total: 25
            })
            mockApi.listarPromptsPublicos.mockResolvedValue({ prompts: [], total: 0 })

            const { result } = renderHook(() => usePromptsLibraryFunctions(''), {
                wrapper: createWrapper()
            })

            await waitFor(() => {
                expect(result.current.isLoading).toBe(false)
            })

            expect(result.current.hasNextMyPromptsPage).toBe(true)

            await act(async () => {
                await result.current.fetchNextMyPromptsPage()
            })

            expect(mockApi.listarMeusPrompts).toHaveBeenCalledWith(expect.objectContaining({ pagina: 2 }))
        })
    })
})
