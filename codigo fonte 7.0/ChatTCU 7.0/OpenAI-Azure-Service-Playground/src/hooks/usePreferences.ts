import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getUserPreferences, updateUserPreferences } from '../infrastructure/api'
import { PreferencesUpdate, UserPreferences } from '../infrastructure/utils/types'

const PREFERENCES_QUERY_KEY = ['user-preferences'] as const

const DEFAULT_PREFERENCES: UserPreferences = {
    user_id: 'unknown',
    theme: 'light',
    language: 'pt-BR',
    notifications: true,
    prompt_sistema: null,
    temperature: 0.0,
    trechos_contextualizacao: 15,
    llm_padrao: 'GPT-4o'
}

export const usePreferences = () => {
    const queryClient = useQueryClient()

    const {
        data: preferences,
        isLoading,
        error: queryError,
        refetch,
        isSuccess,
        isError
    } = useQuery({
        queryKey: PREFERENCES_QUERY_KEY,
        queryFn: getUserPreferences,
        staleTime: Infinity,
        cacheTime: Infinity,
        refetchOnWindowFocus: false,
        refetchOnMount: true,
        refetchOnReconnect: true,
        retry: 2
    })

    const updateMutation = useMutation({
        mutationFn: updateUserPreferences,
        onMutate: async updates => {
            await queryClient.cancelQueries({ queryKey: PREFERENCES_QUERY_KEY })
            const previousPrefs = queryClient.getQueryData<UserPreferences>(PREFERENCES_QUERY_KEY)
            if (previousPrefs) {
                queryClient.setQueryData(PREFERENCES_QUERY_KEY, { ...previousPrefs, ...updates })
            }
            return { previousPrefs }
        },
        onError: (err, variables, context) => {
            if (context?.previousPrefs) {
                queryClient.setQueryData(PREFERENCES_QUERY_KEY, context.previousPrefs)
            }
        },
        onSuccess: data => {
            queryClient.setQueryData(PREFERENCES_QUERY_KEY, data)
        }
    })

    const updatePreferences = async (updates: Omit<PreferencesUpdate, 'theme'>): Promise<void> => {
        await updateMutation.mutateAsync(updates)
    }

    const reloadPreferences = async (): Promise<UserPreferences | undefined> => {
        const result = await refetch()
        return result.data
    }

    const invalidateCache = (): void => {
        queryClient.invalidateQueries({ queryKey: PREFERENCES_QUERY_KEY })
    }

    let error: string | null = null
    if (queryError) {
        error = queryError instanceof Error ? queryError.message : 'Erro desconhecido'
    } else if (updateMutation.error instanceof Error) {
        error = updateMutation.error.message
    }

    let finalPreferences: UserPreferences | null = null
    if (preferences) {
        finalPreferences = preferences
    } else {
        finalPreferences = DEFAULT_PREFERENCES
    }

    return {
        preferences: finalPreferences,
        isLoading,
        isSuccess,
        isError,
        error,
        updatePreferences,
        reloadPreferences,
        invalidateCache,
        isUpdating: updateMutation.isLoading ?? false,
        language: finalPreferences?.language ?? 'pt-BR',
        notifications: finalPreferences?.notifications ?? true
    }
}
