import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, useEffect } from 'react'
import { useAlert } from 'src/context/AlertContext'
import { IPromptData, IPrompt, IPromptFilters, IUpdatePromptData } from 'src/infrastructure/utils/types'
import {
    listarMeusPrompts,
    listarPromptsPublicos,
    criarPrompt,
    excluirPrompt,
    atualizarPrompt,
    favoritarDesfavoritarPrompt,
    clonarPrompt
} from 'src/infrastructure/api'
import { usePromptUIContext } from 'src/context/PromptUIContext'

const mapApiToPrompt = (apiPrompt: any): IPrompt => ({
    id: apiPrompt.id,
    title: apiPrompt.titulo,
    description: apiPrompt.descricao,
    content: apiPrompt.conteudo,
    category: apiPrompt.categoria,
    isPublic: apiPrompt.publico,
    author: apiPrompt.autor_nome,
    authorId: apiPrompt.autor_id,
    createdAt: apiPrompt.data_criacao,
    timesUsed: apiPrompt.contador_uso,
    tags: apiPrompt.tags ?? [],
    isFavorito: apiPrompt.isFavorito ?? false
})

export const usePromptsLibraryFunctions = (searchText: string) => {
    const [openModalEditPrompt, setOpenModalEditPrompt] = useState<boolean>(false)
    const [openModalVisualizarPrompt, setOpenModalVisualizarPrompt] = useState<boolean>(false)
    const queryClient = useQueryClient()
    const { handleAlert } = useAlert()

    const { setOpenCreatePromptModal, setPromptModalText } = usePromptUIContext()

    const [filters, setFilters] = useState<IPromptFilters & { pagina?: number; por_pagina?: number }>({
        query: '',
        pagina: 1,
        por_pagina: 20
    })

    useEffect(() => {
        setFilters(prevFilters => ({ ...prevFilters, query: searchText }))
    }, [searchText])

    const invalidateAndRefetchPrompts = () => {
        queryClient.invalidateQueries({ queryKey: ['myPrompts'] })
        queryClient.invalidateQueries({ queryKey: ['publicPrompts'] })
    }

    const reorderPromptsWithFavorites = (prompts: IPrompt[]): IPrompt[] => {
        return [...prompts].sort((a, b) => {
            if (a.isFavorito && !b.isFavorito) return -1
            if (!a.isFavorito && b.isFavorito) return 1
            return 0
        })
    }

    const updatePromptsInPage = (prompts: IPrompt[], promptId: string, isFavoritar: boolean): IPrompt[] => {
        return prompts.map((prompt: IPrompt) =>
            prompt.id === promptId ? { ...prompt, isFavorito: isFavoritar } : prompt
        )
    }

    const updatePageWithReorder = (page: any, promptId: string, isFavoritar: boolean) => {
        const updatedPrompts = updatePromptsInPage(page.prompts, promptId, isFavoritar)
        const reorderedPrompts = reorderPromptsWithFavorites(updatedPrompts)

        return {
            ...page,
            prompts: reorderedPrompts
        }
    }

    const favoriteMutation = useMutation({
        mutationFn: ({ promptId, isFavoritar }: { promptId: string; isFavoritar: boolean }) =>
            favoritarDesfavoritarPrompt(promptId, isFavoritar),
        onMutate: async ({ promptId, isFavoritar }) => {
            await queryClient.cancelQueries({ queryKey: ['myPrompts'] })
            await queryClient.cancelQueries({ queryKey: ['publicPrompts'] })

            const previousMyPrompts = queryClient.getQueryData(['myPrompts', filters])
            const previousPublicPrompts = queryClient.getQueryData(['publicPrompts', filters])

            const updateAndReorderPrompts = (old: any) => {
                if (!old) return old

                return {
                    ...old,
                    pages: old.pages.map((page: any) => updatePageWithReorder(page, promptId, isFavoritar))
                }
            }

            queryClient.setQueryData(['myPrompts', filters], updateAndReorderPrompts)
            queryClient.setQueryData(['publicPrompts', filters], updateAndReorderPrompts)

            return { previousMyPrompts, previousPublicPrompts }
        },
        onError: (err, variables, context) => {
            if (context?.previousMyPrompts) {
                queryClient.setQueryData(['myPrompts', filters], context.previousMyPrompts)
            }
            if (context?.previousPublicPrompts) {
                queryClient.setQueryData(['publicPrompts', filters], context.previousPublicPrompts)
            }
            handleAlert('error', 'Erro ao alterar favorito. Tente novamente.')
        },
        onSuccess: (_, { isFavoritar }) => {
            handleAlert('success', isFavoritar ? 'Prompt favoritado' : 'Prompt removido dos favoritos!')
        },
        onSettled: () => {
            queryClient.invalidateQueries({ queryKey: ['myPrompts'] })
            queryClient.invalidateQueries({ queryKey: ['publicPrompts'] })
        }
    })

    const toggleFavorite = (promptId: string, currentFavoriteState: boolean) => {
        favoriteMutation.mutate({
            promptId,
            isFavoritar: !currentFavoriteState
        })
    }

    const createPromptMutation = useMutation({
        mutationFn: (promptData: IPromptData) => criarPrompt(promptData),
        onSuccess: () => {
            handleAlert('success', 'Prompt salvo')
            invalidateAndRefetchPrompts()
            setOpenCreatePromptModal(false)
        },
        onError: () => handleAlert('error', 'Erro ao criar prompt')
    })

    const createPromptFromCloneMutation = useMutation({
        mutationFn: (promptData: IPromptData) => criarPrompt(promptData),
        onSuccess: () => {
            handleAlert('success', 'Prompt clonado com sucesso')
            invalidateAndRefetchPrompts()
            setOpenCreatePromptModal(false)
        },
        onError: () => handleAlert('error', 'Erro ao clonar prompt')
    })

    const editPromptMutation = useMutation({
        mutationFn: (promptData: IUpdatePromptData) => atualizarPrompt(promptData),
        onSuccess: () => {
            handleAlert('success', 'Prompt atualizado')
            invalidateAndRefetchPrompts()
            setOpenModalEditPrompt(false)
        },
        onError: () => handleAlert('error', 'Erro ao atualizado prompt')
    })

    const deletePromptMutation = useMutation({
        mutationFn: (promptId: string) => excluirPrompt(promptId),
        onSuccess: () => {
            handleAlert('success', 'Prompt excluído ')
            invalidateAndRefetchPrompts()
        },
        onError: () => handleAlert('error', 'Erro ao excluir prompt')
    })

    const deleteMultiplePromptsMutation = useMutation({
        mutationFn: async (promptIds: string[]) => {
            const deletePromises = promptIds.map(id => excluirPrompt(id))
            return await Promise.all(deletePromises)
        },
        onSuccess: (_, promptIds) => {
            const count = promptIds.length
            handleAlert('success', `${count} prompt${count > 1 ? 's' : ''} excluído${count > 1 ? 's' : ''}`)
            invalidateAndRefetchPrompts()
        },
        onError: error => {
            console.error('deleteMultiplePromptsMutation erro:', error)
            handleAlert('error', 'Erro ao excluir prompts selecionados')
        }
    })

    const clonarPromptMutation = useMutation({
        mutationFn: (promptId: string) => clonarPrompt(promptId),
        onSuccess: () => {
            handleAlert('success', 'Prompt clonado ')
            invalidateAndRefetchPrompts()
            setOpenModalVisualizarPrompt(false)
        },
        onError: () => handleAlert('error', 'Erro ao clonar prompt')
    })

    const fetchPrompts =
        (meusPrompts: boolean) =>
        async ({ pageParam = 1 }) => {
            const apiParams = { ...filters, pagina: pageParam }
            if (meusPrompts) {
                return await listarMeusPrompts(apiParams)
            }
            return await listarPromptsPublicos(apiParams)
        }

    const {
        data: myPromptsData,
        fetchNextPage: fetchNextMyPromptsPage,
        hasNextPage: hasNextMyPromptsPage,
        isFetchingNextPage: isFetchingNextMyPromptsPage,
        isLoading: isLoadingMyPrompts
    } = useInfiniteQuery({
        queryKey: ['myPrompts', filters],
        queryFn: fetchPrompts(true),
        getNextPageParam: (lastPage, allPages) => {
            const loadedCount = allPages.flatMap(page => page.prompts).length
            return loadedCount < lastPage.total ? allPages.length + 1 : undefined
        },
        select: data => ({
            pages: data.pages.map(page => ({
                ...page,
                prompts: reorderPromptsWithFavorites(page.prompts.map(mapApiToPrompt))
            })),
            pageParams: data.pageParams
        })
    })

    const {
        data: publicPromptsData,
        fetchNextPage: fetchNextPublicPromptsPage,
        hasNextPage: hasNextPublicPromptsPage,
        isFetchingNextPage: isFetchingNextPublicPromptsPage,
        isLoading: isLoadingPublicPrompts
    } = useInfiniteQuery({
        queryKey: ['publicPrompts', filters],
        queryFn: fetchPrompts(false),
        getNextPageParam: (lastPage, allPages) => {
            const loadedCount = allPages.flatMap(page => page.prompts).length
            return loadedCount < lastPage.total ? allPages.length + 1 : undefined
        },
        select: data => ({
            pages: data.pages.map(page => ({
                ...page,
                prompts: reorderPromptsWithFavorites(page.prompts.map(mapApiToPrompt))
            })),
            pageParams: data.pageParams
        })
    })

    const handleOpenCreateModal = () => {
        setOpenCreatePromptModal(true)
        setPromptModalText('')
    }
    const handleOpenEditModal = () => setOpenModalEditPrompt(true)
    const handleOpenVisualizartModal = () => setOpenModalVisualizarPrompt(true)

    return {
        isLoading: isLoadingMyPrompts || isLoadingPublicPrompts,
        myPrompts: myPromptsData?.pages.flatMap(page => page.prompts) ?? [],
        publicPrompts: publicPromptsData?.pages.flatMap(page => page.prompts) ?? [],
        myPromptsCount: myPromptsData?.pages[0]?.total ?? 0,
        publicPromptsCount: publicPromptsData?.pages[0]?.total ?? 0,
        openModalEditPrompt,
        setOpenModalEditPrompt,
        openModalVisualizarPrompt,
        setOpenModalVisualizarPrompt,
        createPrompt: createPromptMutation.mutate,
        editPrompt: editPromptMutation.mutate,
        isCreatingPrompt: createPromptMutation.isLoading,
        isUpdatetingPrompt: editPromptMutation.isLoading,
        deletePrompt: deletePromptMutation.mutate,
        deleteMultiplePrompts: deleteMultiplePromptsMutation.mutate,
        clonarPrompt: clonarPromptMutation.mutate,
        handleOpenCreateModal,
        handleOpenEditModal,
        handleOpenVisualizartModal,
        fetchNextMyPromptsPage,
        hasNextMyPromptsPage,
        isFetchingNextMyPromptsPage,
        fetchNextPublicPromptsPage,
        hasNextPublicPromptsPage,
        isFetchingNextPublicPromptsPage,
        toggleFavorite,
        createPromptFromClone: createPromptFromCloneMutation.mutate,
        isFavoriting: favoriteMutation.isLoading
    }
}
